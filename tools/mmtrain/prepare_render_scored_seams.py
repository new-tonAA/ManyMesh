#!/usr/bin/env python3
"""Reconstruct BC-12/13 patches and export single-edit training meshes."""

import argparse
import json
from pathlib import Path

import numpy as np

from preflight_base_cut_seams import ROOT, digest
from preflight_appearance_meshes import export_appearance_objs
from prepare_certified_seams import archived_batch, wire_entry
from prepare_repartitioned_meshoptimizer import compact, verify_block_states
from score_endpoint_quota_control import read

BASE = "certified_partition"
ALTS = ("facing_seam", "visible_seam")
ARM = "render_scored_seam"


def worker(directory, record):
    request, response = (directory / name for name in ("request.json", "response.json"))
    if digest(request) != record["request_sha256"] or digest(response) != record["response_sha256"]:
        raise ValueError("Archived worker artifacts changed")
    return read(request), read(response)


def patches_from_move(points, pair, originals, quotas, moves, ask, answer, start):
    original = [originals[i] for i in pair]
    mesh = np.concatenate(original)
    labels = np.repeat((0, 1), tuple(len(f) for f in original))
    labels[moves] = 1 - labels[moves]
    parts, cuts = [], []
    for side, node in enumerate(pair):
        part = mesh[labels == side]
        used, entry = wire_entry(points, part, quotas[node])
        if len(part) != len(original[side]) or ask[start + side] != entry:
            raise ValueError("Wrong patch owner or worker input")
        indices = np.asarray(answer[start + side]["indices"], dtype=np.int64)
        if indices.size % 3 or np.any(indices < 0) or np.any(indices >= len(used)):
            raise ValueError("Archive contains out-of-range indices")
        parts.append(part)
        cuts.append(used[indices.reshape(-1, 3)])
    return parts, cuts


def prepare(slug, args, row11, row12, row13, assignment):
    owner, seams = args.ownership.parent / f"{slug}.npz", args.seams.parent / f"{slug}.npz"
    if digest(owner) != assignment["ownership_sha256"] or digest(seams) != assignment["seams_sha256"]:
        raise ValueError("Frozen source assets changed")
    with np.load(owner, allow_pickle=False) as data:
        owners, quotas, nodes = (data[k] for k in ("owners", "quotas", "nodes"))
    with np.load(seams, allow_pickle=False) as data:
        points, faces = data["points"], data["faces"]
    total = int(quotas.sum())
    if total != row13["target_faces"] or quotas.tolist() != row12["node_quotas"]:
        raise ValueError("Archived face quotas changed")
    ids = {int(n): i for i, n in enumerate(nodes)}
    originals = [faces[owners == i] for i in range(len(nodes))]
    _, response11, base = archived_batch(points, originals, quotas, nodes, row11, args.bc11_run / slug)
    req12, res12 = worker(args.bc12_run / slug, row12)
    req13, res13 = worker(args.bc13_run / slug, row13)
    if req13[:len(req12)] != req12 or res13[:len(res12)] != res12:
        raise ValueError("BC-13 worker prefix does not match BC-12")
    base_source = originals.copy()
    offset = len(response11)
    all_pairs = []
    for prior, record in zip(row11["pairs"], row12["pairs"], strict=True):
        if prior["nodes"] != record["nodes"]:
            raise ValueError("BC-12 pair ordering changed")
        pair = tuple(ids[n] for n in record["nodes"])
        all_pairs.append(pair)
        if prior["status"] == "admitted":
            a, b = [originals[i] for i in pair]
            block = np.concatenate((a, b))
            labels = np.repeat((0, 1), (len(a), len(b)))
            edit = prior["objectives"]["compact_partition"]["moved_face_indices"]
            labels[edit] = 1 - labels[edit]
            for side, node in enumerate(pair):
                base_source[node] = block[labels == side]
        if record["status"] in ("accepted", "simplification_ineligible"):
            src, cut = patches_from_move(points, pair, originals, quotas, record["changed_face_indices"],
                                         req12, res12, offset)
            offset += 2
            if record["status"] == "accepted":
                for node, patch, out in zip(pair, src, cut, strict=True):
                    base_source[node], base[node] = patch, out
    if offset != len(res12):
        raise ValueError("Incomplete BC-12 replay")

    used = {i for p in all_pairs for i in p}
    all_pairs.extend((i,) for i in range(len(nodes)) if i not in used)
    alts, alt_sources = [base.copy() for _ in ALTS], [base_source.copy() for _ in ALTS]
    candidates = {}
    for record in row13["pairs"]:
        if record["status"] not in ("accepted", "simplifier_ineligible"):
            continue
        pair = tuple(ids[n] for n in record["nodes"])
        for k, name in enumerate(ALTS):
            src, cut = patches_from_move(points, pair, originals, quotas, record[name]["changed_face_indices"],
                                         req13, res13, offset)
            offset += 2
            if record["status"] == "accepted":
                for node, patch, mesh in zip(pair, src, cut, strict=True):
                    alt_sources[k][node], alts[k][node] = patch, mesh
        if record["status"] == "accepted":
            candidates[pair] = record
    if offset != len(res13):
        raise ValueError("Incomplete BC-13 replay")
    for branch in (base, *alts):
        if [len(p) for p in branch] != quotas.tolist():
            raise ValueError("At least one reconstructed node misses its quota")
    atomic = [{k: np.concatenate([v[i] for i in pair]) for k, v in (
        ("source", originals), ("locked", base), ("synchronized", alts[0]), ("union", alts[1]))}
              for pair in all_pairs]
    verify_block_states(points, atomic, total, faces)
    folder = args.out / slug
    replay = export_appearance_objs(folder / "replay", {
        name: compact(points, np.concatenate(cut)) for name, cut in zip((BASE, *ALTS), (base, *alts), strict=True)})
    for name, receipt in ((BASE, row12), *((arm, row13) for arm in ALTS)):
        for key in (f"{name}.obj", "neutral.mtl"):
            if replay[key] != receipt["obj_sha256"][key]:
                raise ValueError(f"Frozen {name} OBJ did not replay for {slug}")

    stored = {"points": points, "faces": faces, "quotas": quotas}
    for i in range(len(nodes)):
        for k, (source, reduced) in enumerate(zip((base_source, *alt_sources), (base, *alts), strict=True)):
            stored[f"source_{i}_{k}"] = source[i]
            stored[f"cut_{i}_{k}"] = reduced[i]
    npz = folder / "states.npz"
    np.savez_compressed(npz, **stored)
    variants, jobs = {}, []
    for pair, record in candidates.items():
        label = "pair_" + "_".join(str(n) for n in record["nodes"])
        jobs.append({"pair": list(pair), "nodes": record["nodes"], "source_faces": record["source_faces"], "label": label})
        for k, name in enumerate(ALTS):
            copy = base.copy()
            for i in pair:
                copy[i] = alts[k][i]
            variants[f"{label}_{name}"] = compact(points, np.concatenate(copy))
    hashes = export_appearance_objs(folder, variants)
    return {"asset": slug, "group": row13["group"], "faces": total, "source_faces": len(faces),
            "candidates": jobs, "obj_sha256": hashes, "replay_sha256": replay, "npz_sha256": digest(npz)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ownership", "seams", "bc11-run", "bc12-run", "bc13-run", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    base = ROOT / "tools/mmtrain"
    paths = [base / f"base_cut_bc{rev}_geometry_20261203.json" for rev in (11, 12, 13)]
    old, mid, last, ownership = map(read, (*paths, args.ownership))
    if (last["bc12_geometry_sha256"] != digest(paths[1]) or mid["bc11_geometry_sha256"] != digest(paths[0])
            or ownership["seam_receipt_sha256"] != digest(args.seams)):
        raise ValueError("Geometry lineage changed")
    sources = [{r["asset"]: r for r in doc["assets"]} for doc in (old, mid, ownership)]
    args.out.mkdir(parents=True, exist_ok=False)
    assets = []
    for row in last["assets"]:
        slug = row["asset"]
        p11, p12, owner = (table[slug] for table in sources)
        result = prepare(slug, args, p11, p12, row, owner)
        assets.append(result)
        print(slug, len(result["candidates"]), flush=True)
    receipt = {"status": "complete", "bc12_geometry_sha256": digest(paths[1]), "bc13_geometry_sha256": digest(paths[2]),
               "script_sha256": digest(Path(__file__)), "assets": assets}
    (args.out / "geometry_receipt.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                                                    encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

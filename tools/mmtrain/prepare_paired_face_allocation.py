#!/usr/bin/env python3
"""Add pair-local face allocation controls to BC-8's fixed cuts."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import time

import numpy as np

from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest
from prepare_base_cut_quotas import audit_patch
from prepare_endpoint_quota_control import EndpointQEM
from prepare_synchronized_seams import (
    compact, pair_blocks, patch_qem, read, split_input,
    synchronized_patches, verify_block_states,
)

ARMS = ("locked_reallocated", "synchronized_reallocated")


def ladder(points, faces, pins, total, other_size):
    """Snapshot each legal count that can participate in the exact pair total."""
    used, local = split_input(faces)
    locks = np.flatnonzero(np.isin(used, pins))
    solver = EndpointQEM(points[used], local, locks, np.zeros(len(faces), dtype=np.int64),
                         np.zeros(1, dtype=np.int64), False)
    cost = 0.0
    previous_actions = 0
    states = {}
    for count in range(len(faces), max(1, total - other_size) - 1, -2):
        if solver.advance(count) != count:
            break
        cost += sum(step["qem"] for step in solver.actions[previous_actions:])
        previous_actions = len(solver.actions)
        if count < total:
            states[count] = cost, used[solver.f[solver.alive]]
    return states


def allocate(points, sides, exterior, quota):
    total = sum(quota)
    pins = np.union1d(exterior, np.intersect1d(*sides))
    left, right = sides
    first = ladder(points, left, pins, total, len(right))
    second = ladder(points, right, pins, total, len(left))
    if quota[0] not in first or quota[1] not in second:
        raise ValueError("Archived face split missing from the reachable ladder")
    choices = [(a, first[a][0] + second[total - a][0])
               for a in sorted(first) if total - a in second]
    chosen, loss = min(choices, key=lambda row: (row[1], abs(row[0] - quota[0]), row[0]))
    counts = [chosen, total - chosen]
    selected = [first[counts[0]][1], second[counts[1]][1]]
    for original, output, count in zip(sides, selected, counts, strict=True):
        if len(output) != count or audit_patch(points, output) != audit_patch(points, original):
            raise ValueError("Reallocation changed side count, seam or cut-open topology")
        if not np.array_equal(np.intersect1d(original, pins), np.intersect1d(output, pins)):
            raise ValueError("A protected slot changed side membership")
    fixed = np.concatenate((first[quota[0]][1], second[quota[1]][1]))
    return fixed, np.concatenate(selected), {
        "faces": counts, "objective": loss, "faces_transferred": abs(chosen - quota[0]),
        "fixed_objective": first[quota[0]][0] + second[quota[1]][0],
        "first_side_counts_and_objectives": choices,
    }


def assemble(points, faces, owners, quotas, nodes, fallback, prior):
    patches = [faces[owners == i] for i in range(len(nodes))]
    incidence = np.bincount(faces.ravel(), minlength=len(points))
    old_pairs = {tuple(r["nodes"]): r for r in prior["pair_results"]}
    seen = set()
    blocks, records = [], []
    for indices in pair_blocks(faces, owners, patches, quotas):
        source_sides = [patches[i] for i in indices]
        source = np.concatenate(source_sides)
        default = np.concatenate([fallback[i] for i in indices])
        states = {"source": source, "locked": default, "synchronized": default, "union": default,
                  "locked_fixed": default, "synchronized_fixed": default}
        blocks.append(states)
        if len(indices) == 1:
            continue
        key = tuple(int(nodes[i]) for i in indices)
        seen.add(key)
        old = old_pairs[key]
        quota = [int(quotas[i]) for i in indices]
        if old["source_faces"] != len(source) or old["target_faces"] != sum(quota):
            raise ValueError("BC-8 pair partition or total changed")
        record = {"nodes": key, "source_faces": len(source), "fixed_faces": quota, "status": old["status"]}
        records.append(record)
        if old["status"] != "edited":
            record["reason"] = old["reason"]
            continue
        counts = np.bincount(source.ravel(), minlength=len(points))
        exterior = np.flatnonzero((counts > 0) & (counts < incidence))
        limit = min(8, (min(len(p) - q for p, q in zip(source_sides, quota, strict=True)) // 4) * 2)
        edited, replacements = synchronized_patches(points, *source_sides, exterior, limit)
        if replacements != old["source_slot_replacements"]:
            raise ValueError("Synchronized seam replacements changed")
        for arm, sides in zip(("locked", "synchronized"), (source_sides, edited), strict=True):
            states[f"{arm}_fixed"], states[arm], record[f"{arm}_reallocated"] = allocate(
                points, sides, exterior, quota)
        states["union"] = patch_qem(points, source, exterior, sum(quota))
    if seen != old_pairs.keys():
        raise ValueError("Reconstruction did not replay all BC-8 pairs")
    outputs = verify_block_states(points, blocks, int(quotas.sum()), faces)
    replay = {arm: compact(points, np.concatenate([b[f"{arm}_fixed"] for b in blocks]))
              for arm in ("locked", "synchronized")}
    replay["union"] = outputs["union"]
    meshes = {name: outputs[name.removesuffix("_reallocated")] for name in ARMS}
    return replay, meshes, records


def prepare(job):
    row, assignment, prior, bc6_root, owner_root, seam_root, out = job
    started = time.perf_counter()
    slug = row["asset"]
    owner = owner_root / f"{slug}.npz"
    seam = seam_root / f"{slug}.npz"
    response = bc6_root / slug / "response.json"
    if (digest(owner) != assignment["ownership_sha256"] or digest(seam) != assignment["seams_sha256"]
            or digest(response) != row["response_sha256"]):
        raise ValueError(f"Frozen source inputs changed: {slug}")
    with np.load(owner, allow_pickle=False) as data:
        owners, quotas, nodes = (data[k] for k in ("owners", "quotas", "nodes"))
    with np.load(seam, allow_pickle=False) as data:
        points, faces = data["points"], data["faces"]
    fallback = [np.unique(faces[owners == i])[np.asarray(r["indices"], dtype=np.int64)].reshape(-1, 3)
                for i, r in enumerate(read(response))]
    if len(fallback) != len(nodes) or any(len(p) != q for p, q in zip(fallback, quotas, strict=True)):
        raise ValueError("Common stock fallback does not match the archived quotas")
    record = {"asset": slug, "group": row["group"], "source_faces": len(faces), "target_faces": int(quotas.sum())}
    try:
        replay, outputs, pairs = assemble(points, faces, owners, quotas, nodes, fallback, prior)
    except ValueError as error:
        return {**record, "status": "ineligible", "reason": str(error)}
    replay_hashes = export_appearance_objs(out / slug / "replay", replay)
    if replay_hashes != prior["obj_sha256"]:
        missing = [name for name, sha in replay_hashes.items() if prior["obj_sha256"].get(name) != sha]
        return {**record, "status": "ineligible", "reason": f"BC-8 geometry replay differs: {missing}"}
    hashes = export_appearance_objs(out / slug, outputs)
    changed = {arm: sum(p["source_faces"] for p in pairs if arm in p and p[arm]["faces_transferred"])
               for arm in ARMS}
    transferred = {arm: sum(p[arm]["faces_transferred"] for p in pairs if arm in p) for arm in ARMS}
    return {**record, "status": "eligible", "seconds": time.perf_counter() - started,
            "changed_source_faces": changed, "faces_transferred": transferred,
            "replay_obj_sha256": replay_hashes, "obj_sha256": hashes, "pairs": pairs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("ownership", "seams", "bc6", "out"):
        parser.add_argument(f"--{field}", type=Path, required=True)
    args = parser.parse_args()
    records = ROOT / "tools/mmtrain"
    prior_path = records / "base_cut_bc8_geometry_20261203.json"
    bc3 = records / "base_cut_bc3_geometry_20261202.json"
    prior, stock, ownership = map(read, (prior_path, args.bc6, args.ownership))
    if (prior["status"] != "complete" or len(prior["assets"]) != 12
            or prior["bc6_sha256"] != digest(args.bc6) or stock["bc3_geometry_sha256"] != digest(bc3)
            or read(bc3)["bc2_ownership_sha256"] != digest(args.ownership)
            or ownership["seam_receipt_sha256"] != digest(args.seams)):
        raise ValueError("BC-8 source and ownership receipts do not match")
    inputs = {r["asset"]: r for r in stock["assets"]}
    assignments = {r["asset"]: r for r in ownership["assets"]}
    args.out.mkdir(parents=True, exist_ok=False)
    jobs = [(inputs[r["asset"]], assignments[r["asset"]], r, args.bc6.parent, args.ownership.parent,
             args.seams.parent, args.out) for r in prior["assets"]]
    results = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        for row in pool.map(prepare, jobs):
            print(row["asset"], row["status"], row.get("faces_transferred", row.get("reason")), flush=True)
            results.append(row)
    report = {"status": "complete", "bc8_geometry_sha256": digest(prior_path),
              "script_sha256": digest(Path(__file__)), "assets": results}
    (args.out / "geometry_receipt.json").write_text(json.dumps(report, indent=2) + "\n",
                                                    encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

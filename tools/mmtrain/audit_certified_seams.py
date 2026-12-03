#!/usr/bin/env python3
"""Verify BC-12 moves against the source and recompute raw-image PSNR."""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, psnr, read
from audit_base_cut_scores import ROOT, digest, load
from audit_repartitioned_meshoptimizer import edges

BASE = "compact_partition"
ARM = "certified_partition"


def verify_moves(row, assignment, ownership_dir, seams_dir, prior):
    slug = row["asset"]
    owner, seam = ownership_dir / f"{slug}.npz", seams_dir / f"{slug}.npz"
    if digest(owner) != assignment["ownership_sha256"] or digest(seam) != assignment["seams_sha256"]:
        raise ValueError("Source NPZ changed")
    with np.load(owner, allow_pickle=False) as data:
        owners, nodes, quotas = (data[k] for k in ("owners", "nodes", "quotas"))
    with np.load(seam, allow_pickle=False) as data:
        faces = data["faces"]
    if len(faces) != row["source_faces"] or quotas.tolist() != row["node_quotas"]:
        raise ValueError("Source count or exact quota vector changed")
    if row["replay_obj_sha256"] != {k: prior["obj_sha256"][k] for k in (BASE + ".obj", "neutral.mtl")}:
        raise ValueError("Compact mesh replay changed")
    old_pairs = {tuple(p["nodes"]): p for p in prior["pairs"]}
    if set(old_pairs) != {tuple(p["nodes"]) for p in row["pairs"]}:
        raise ValueError("Pair cohort changed")
    by_node = {int(n): i for i, n in enumerate(nodes)}
    coverage, removed = 0, 0
    for pair in row["pairs"]:
        if pair["status"] != "accepted":
            continue
        nodes_in_pair = tuple(pair["nodes"])
        pp = old_pairs[nodes_in_pair]
        a, b = map(by_node.__getitem__, nodes_in_pair)
        la, lb = faces[owners == a], faces[owners == b]
        source = np.concatenate((la, lb))
        labels = np.repeat((0, 1), (len(la), len(lb)))
        incidence = Counter(edges(source))
        frozen = set(faces[(owners != a) & (owners != b)].ravel())
        frozen.update(v for edge, n in incidence.items() if n == 1 for v in edge)
        change = pair["changed_face_indices"]
        if (change != sorted(set(change)) or any(i < 0 or i >= len(source) for i in change)
                or set(source[change].ravel()) & frozen):
            raise ValueError("Accepted layout moved an exterior face")
        chosen = labels.copy()
        chosen[change] = 1 - chosen[change]
        if int(chosen.sum()) != len(lb):
            raise ValueError("Layout changed the source quota")
        measured = len(set(edges(source[chosen == 0])) & set(edges(source[chosen == 1])))
        prior_layout = BASE if pp["status"] == "admitted" else "compatible_meshoptimizer"
        prior_count = pp["objectives"][prior_layout]["cut_edges"]
        if (not pair["optimality_proven"] or abs(measured - pair["lower_bound"]) >= 1e-7
                or measured != pair["optimized_edges"] or prior_count != pair["greedy_edges"] or measured >= prior_count):
            raise ValueError("Accepted seam does not match a strictly improved certificate")
        coverage += len(source)
        removed += prior_count - measured
    if coverage != row["accepted_source_faces"]:
        raise ValueError("Coverage does not match the accepted source label changes")
    return removed


def recompute(row, source):
    runs = {r["distance"]: r for r in row["runs"]}
    raw = {(r["distance"], r["view"]): r["metrics"]["psnr_db"] for r in row["views"]}
    if len(raw) != 24 or len(row["runs"]) != 2 or len(runs) != 2:
        raise ValueError("Capture shape mismatch")
    values = []
    error = 0.0
    for reference in (r for r in source["runs"] if r["arm"] == "reference_full"):
        distance = reference["distance"]
        run = runs[distance]
        check_log(run, reference)
        for k, (ref, img) in enumerate(zip(reference["images"], run["images"], strict=True)):
            if Path(img["path"]).name != f"frame_v{k:02d}.png":
                raise ValueError("Unexpected camera frame order")
            value = psnr(load(ref), img)
            error = max(error, abs(value - raw[distance, k]))
            values.append(value)
    if len(values) != 24:
        raise ValueError("Incomplete camera pairing")
    mean = math.fsum(values) / len(values)
    return mean, max(error, abs(mean - row["means"][ARM]["psnr_db"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path)
    for name in ("geometry", "ownership", "seams", "out"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    atlas, old_geometry, old_scores = (tools / n for n in ("operator_floor_decomposition_20261201.json",
                                                             "base_cut_bc11_geometry_20261203.json",
                                                             "base_cut_bc11_scores_20261203.json"))
    scores, geometry, ownership = map(read, (args.scores, args.geometry, args.ownership))
    if (scores["status"] != "complete" or scores["geometry_sha256"] != digest(args.geometry)
            or scores["atlas_sha256"] != digest(atlas) or scores["bc11_scores_sha256"] != digest(old_scores)
            or geometry["bc11_geometry_sha256"] != digest(old_geometry)
            or ownership["seam_receipt_sha256"] != digest(args.seams)):
        raise ValueError("Expected hash-bound archived inputs")
    refs, prior, baseline, records, inputs = (
        {r["asset"]: r for r in receipt["assets"]}
        for receipt in (read(atlas), read(old_geometry), read(old_scores), geometry, ownership))
    if len(scores["assets"]) != 12 or {r["asset"] for r in scores["assets"]} != records.keys():
        raise ValueError("Receipts omit frozen assets")
    groups = defaultdict(list)
    frames = covered = reduction = excluded_reduction = 0
    error = 0.0
    for row in scores["assets"]:
        slug = row["asset"]
        geo = records[slug]
        removed = verify_moves(geo, inputs[slug], args.ownership.parent, args.seams.parent, prior[slug])
        if row["status"] != "scored":
            if geo["status"] == "eligible" or geo["status"] != row["status"]:
                raise ValueError("Admitted model missing from images")
            excluded_reduction += removed
            continue
        if (geo["status"] != "eligible" or row["faces"] != geo["target_faces"]
                or row["faces"] != baseline[slug]["faces"] or row["group"] != baseline[slug]["group"]
                or row["accepted_source_faces"] != geo["accepted_source_faces"]):
            raise ValueError("Image and geometry pairing differs")
        mean, delta = recompute(row, refs[slug])
        reduction += removed
        error = max(error, delta)
        frames += 24
        covered += 4 * geo["accepted_source_faces"] >= geo["source_faces"]
        groups[row["group"]].append(mean - baseline[slug]["means"][BASE]["psnr_db"])
    if frames != scores["scored_assets"] * 24 or covered != scores["covered_assets"] or error > 1e-9:
        raise ValueError("Image or coverage audit failed")
    paired = np.asarray([math.fsum(v) / len(v) for v in groups.values()])
    draws = np.random.default_rng(20261212).integers(len(paired), size=(20_000, len(paired)))
    interval = np.quantile(paired[draws].mean(axis=1), [0.025, 0.975])
    prior_value = scores["effects"][BASE]["psnr_db"]
    if abs(paired.mean() - prior_value["mean"]) > 1e-9 or not np.allclose(interval, prior_value["ci95_percentile"], rtol=0, atol=1e-9):
        raise ValueError("Independent bootstrap does not match")
    result = {"status": "pass", "frames": frames, "covered_assets": covered, "max_psnr_error_db": error,
              "removed_seam_edges": reduction, "excluded_local_edge_reduction": excluded_reduction,
              "paired_psnr_mean": float(paired.mean()),
              "paired_psnr_ci95_db": interval.tolist(), "score_sha256": digest(args.scores),
              "script_sha256": digest(Path(__file__))}
    with args.out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(f"Verified {frames} raw frames, {covered} covered models, {reduction} removed seam edges", flush=True)


if __name__ == "__main__":
    main()

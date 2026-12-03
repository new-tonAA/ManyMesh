#!/usr/bin/env python3
"""Recompute BC-13 label constraints, image PSNR, and the primary interval."""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, psnr, read
from audit_base_cut_scores import ROOT, digest, load
from audit_repartitioned_meshoptimizer import edges

ARMS = ("facing_seam", "visible_seam")


def check_moves(row, archived, owner, seam):
    with np.load(owner, allow_pickle=False) as data:
        nodes, owners = data["nodes"], data["owners"]
    with np.load(seam, allow_pickle=False) as data:
        faces = data["faces"]
    ids = {int(n): i for i, n in enumerate(nodes)}
    old = {tuple(p["nodes"]): p for p in archived["pairs"]}
    count = 0
    for pair in row["pairs"]:
        if pair["status"] != "accepted":
            continue
        entry = old[tuple(pair["nodes"])]
        if entry["status"] not in ("accepted", "no_shorter_cut") or entry["optimized_edges"] != pair["seam_edges"]:
            raise ValueError("Pair does not use its certified seam budget")
        a, b = (ids[n] for n in pair["nodes"])
        left, right = faces[owners == a], faces[owners == b]
        block = np.concatenate((left, right))
        exterior = set(faces[(owners != a) & (owners != b)].ravel())
        exterior.update(v for e, k in Counter(edges(block)).items() if k == 1 for v in e)
        for arm in ARMS:
            edit = pair[arm]["changed_face_indices"]
            if (edit != sorted(set(edit)) or any(i < 0 or i >= len(block) for i in edit)
                    or exterior.intersection(block[edit].ravel())):
                raise ValueError("Accepted seam moved an exterior face")
            labels = np.repeat((0, 1), (len(left), len(right)))
            labels[edit] = 1 - labels[edit]
            cut = set(edges(block[labels == 0])) & set(edges(block[labels == 1]))
            if labels.sum() != len(right) or len(cut) != pair["seam_edges"]:
                raise ValueError("Accepted seam did not preserve counts")
        if pair[ARMS[0]]["changed_face_indices"] == pair[ARMS[1]]["changed_face_indices"]:
            raise ValueError("Counted identical pair layouts as distinct")
        count += len(block)
    if count != row["covered_faces"] or len(faces) != row["source_faces"]:
        raise ValueError("Geometry coverage mismatch")
    return 4 * count >= len(faces)


def check_frames(row, source):
    runs = {(r["distance"], r["arm"]): r for r in row["runs"]}
    views = {(r["distance"], r["view"]): r["scores"] for r in row["views"]}
    if len(runs) != 4 or len(row["runs"]) != 4 or len(views) != 24:
        raise ValueError("Incomplete paired image capture")
    values = defaultdict(list)
    error = 0.0
    for ref in (r for r in source["runs"] if r["arm"] == "reference_full"):
        d = ref["distance"]
        images = [load(r) for r in ref["images"]]
        for arm in ARMS:
            run = runs[d, arm]
            check_log(run, ref)
            for i, (image, candidate) in enumerate(zip(images, run["images"], strict=True)):
                if Path(candidate["path"]).name != f"frame_v{i:02d}.png":
                    raise ValueError("Frame and camera order differ")
                value = psnr(image, candidate)
                values[arm].append(value)
                error = max(error, abs(value - views[d, i][arm]["psnr_db"]))
    if any(len(values[a]) != 24 for a in ARMS):
        raise ValueError("Incorrect raw frame count")
    means = [math.fsum(values[a]) / 24 for a in ARMS]
    return means[1] - means[0], error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path)
    for flag in ("geometry", "ownership", "seams", "out"):
        parser.add_argument(f"--{flag}", required=True, type=Path)
    args = parser.parse_args()
    base = ROOT / "tools/mmtrain"
    atlas = base / "operator_floor_decomposition_20261201.json"
    old = base / "base_cut_bc12_geometry_20261203.json"
    score, geo, owner = map(read, (args.scores, args.geometry, args.ownership))
    if (score["status"] != "complete" or score["geometry_sha256"] != digest(args.geometry)
            or score["atlas_sha256"] != digest(atlas) or geo["bc12_geometry_sha256"] != digest(old)
            or owner["seam_receipt_sha256"] != digest(args.seams)):
        raise ValueError("Receipts do not match the input hashes")
    geom, refs, previous, assignments = ({r["asset"]: r for r in read(p)["assets"]}
                                         for p in (args.geometry, atlas, old, args.ownership))
    if len(score["assets"]) != 11 or {r["asset"] for r in score["assets"]} != geom.keys():
        raise ValueError("Unexpected development cohort")
    groups = defaultdict(list)
    count = covered = 0
    error = 0.0
    for row in score["assets"]:
        slug = row["asset"]
        g = geom[slug]
        o, s = args.ownership.parent / f"{slug}.npz", args.seams.parent / f"{slug}.npz"
        a = assignments[slug]
        if digest(o) != a["ownership_sha256"] or digest(s) != a["seams_sha256"]:
            raise ValueError("Frozen source archive changed")
        sufficient = check_moves(g, previous[slug], o, s)
        if row["status"] != "scored":
            if g["status"] == "eligible" or row["status"] != g["status"]:
                raise ValueError("An admitted model lacks a score")
            continue
        if (g["status"] != "eligible" or row["faces"] != g["target_faces"]
                or row["faces"] != previous[slug]["target_faces"] or row["covered_faces"] != g["covered_faces"]):
            raise ValueError("An image group no longer matches its geometry")
        covered += sufficient
        paired, residual = check_frames(row, refs[slug])
        groups[row["group"]].append(paired)
        error = max(error, residual)
        count += 48
    if not count or count != 48 * score["scored_assets"] or covered != score["covered_assets"] or error > 1e-9:
        raise ValueError("Coverage or independent PSNR check failed")
    values = np.asarray([math.fsum(v) / len(v) for v in groups.values()])
    draws = np.random.default_rng(20261213).integers(len(values), size=(20_000, len(values)))
    interval = np.quantile(values[draws].mean(axis=1), [0.025, 0.975])
    primary = score["effects"][ARMS[0]]["psnr_db"]
    if abs(values.mean() - primary["mean"]) > 1e-9 or not np.allclose(interval, primary["ci95_percentile"], rtol=0, atol=1e-9):
        raise ValueError("Independent primary interval does not match")
    result = {"status": "pass", "frames": count, "covered_assets": covered, "max_psnr_error_db": error,
              "paired_psnr_mean": float(values.mean()), "paired_psnr_ci95_db": interval.tolist(),
              "score_sha256": digest(args.scores), "script_sha256": digest(Path(__file__))}
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"Audited {count} frames and {covered} covered assets", flush=True)


if __name__ == "__main__":
    main()

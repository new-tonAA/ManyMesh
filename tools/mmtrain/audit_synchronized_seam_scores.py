#!/usr/bin/env python3
"""Rehash BC-8 camera data and independently recover the paired PSNR result."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, psnr, read
from audit_base_cut_scores import ROOT, digest, load

ARMS = ("locked", "synchronized", "union")


def audit_asset(row, geometry, source):
    if row["status"] != "scored":
        if row["status"] != geometry["status"] or row["status"] == "eligible":
            raise ValueError("An eligible asset was omitted")
        return {}, 0, 0.0
    if geometry["status"] != "eligible" or row["faces"] != geometry["target_faces"]:
        raise ValueError("Scored asset did not qualify at the original budget")

    cameras = {r["distance"]: r for r in source["runs"] if r["arm"] == "reference_full"}
    reference = {(d, i): load(r) for d, run in cameras.items() for i, r in enumerate(run["images"])}
    scores = {(r["distance"], r["view"]): r["scores"] for r in row["views"]}
    if len(scores) != 24 or scores.keys() != reference.keys() or len(row["runs"]) != 6:
        raise ValueError("Expected six capture runs at 24 unique camera poses per arm")

    by_arm = defaultdict(list)
    max_error = 0.0
    seen = set()
    for run in row["runs"]:
        arm, distance = run["arm"], run["distance"]
        if arm not in ARMS or (arm, distance) in seen or len(run["images"]) != 12:
            raise ValueError("Duplicated capture or incorrect view count")
        seen.add((arm, distance))
        check_log(run, cameras[distance])
        for view, image in enumerate(run["images"]):
            if Path(image["path"]).name != f"frame_v{view:02d}.png":
                raise ValueError("Frame index disagrees with capture order")
            value = psnr(reference[distance, view], image)
            max_error = max(max_error, abs(value - scores[distance, view][arm]["psnr_db"]))
            by_arm[arm].append(value)
    means = {arm: math.fsum(values) / len(values) for arm, values in by_arm.items()}
    max_error = max(max_error, *(abs(value - row["means"][arm]["psnr_db"])
                                 for arm, value in means.items()))
    return means, sum(map(len, by_arm.values())), max_error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    archive_path = ROOT / "tools/mmtrain/operator_floor_decomposition_20261201.json"
    scores, geometry, atlas = map(read, (args.score, args.geometry, archive_path))
    if (scores["status"] != "complete" or scores["geometry_sha256"] != digest(args.geometry)
            or scores["reference_sha256"] != digest(archive_path)):
        raise ValueError("BC-8 receipts are incomplete or do not bind to the raw inputs")
    records = {r["asset"]: r for r in geometry["assets"]}
    sources = {r["asset"]: r for r in atlas["assets"]}
    if len(scores["assets"]) != 12 or {r["asset"] for r in scores["assets"]} != records.keys():
        raise ValueError("Expected exactly the twelve frozen assets")

    groups = defaultdict(list)
    checked = coverage = 0
    max_error = 0.0
    deltas = {}
    for row in scores["assets"]:
        slug = row["asset"]
        geo = records[slug]
        if (row["group"] != geo["group"] or geo["group"] != sources[slug]["group"]
                or row["edited_source_faces"] != geo["edited_source_faces"]
                or row["source_faces"] != geo["source_faces"]):
            raise ValueError("Unexpected protocol group or edited coverage")
        means, count, error = audit_asset(row, geo, sources[slug])
        checked += count
        max_error = max(max_error, error)
        if means:
            deltas[slug] = means["synchronized"] - means["locked"]
            groups[row["group"]].append(deltas[slug])
            coverage += 2 * geo["edited_source_faces"] >= geo["source_faces"]

    if (checked == 0 or max_error > 1e-9 or coverage != scores["models_with_half_faces_edited"]
            or len(deltas) != scores["scored_assets"]):
        raise ValueError("Raw PSNR, coverage or asset count audit failed")
    group_means = [math.fsum(group) / len(group) for group in groups.values()]
    draws = np.random.default_rng(20261208).integers(len(group_means), size=(20_000, len(group_means)))
    bootstrap = np.asarray(group_means)[draws].mean(axis=1)
    interval = np.quantile(bootstrap, [0.025, 0.975])
    mean = math.fsum(group_means) / len(group_means)
    summary = scores["synchronized_minus"]["locked"]["psnr_db"]
    if (summary["group_count"] != len(groups) or abs(mean - summary["mean"]) > 1e-9
            or not np.allclose(interval, summary["ci95_percentile"], rtol=0, atol=1e-9)):
        raise ValueError("Independent group bootstrap failed")
    result = {"status": "pass", "score_sha256": digest(args.score), "script_sha256": digest(Path(__file__)),
              "checked_frames": checked, "max_abs_psnr_error_db": max_error,
              "synchronized_minus_locked_db": mean, "ci95_db": interval.tolist(),
              "per_asset_delta_db": deltas}
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"Verified {checked} frames, maximum PSNR error {max_error:.3g} dB", flush=True)


if __name__ == "__main__":
    main()

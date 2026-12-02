#!/usr/bin/env python3
"""Audit the BC-9 split choices and independently reproduce paired PSNR."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, psnr, read
from audit_base_cut_scores import ROOT, digest, load

ARMS = ("locked_reallocated", "synchronized_reallocated")


def audit_splits(geometry):
    moved = dict.fromkeys(ARMS, 0)
    covered = dict.fromkeys(ARMS, 0)
    for pair in geometry["pairs"]:
        if pair["status"] != "edited":
            continue
        a, b = pair["fixed_faces"]
        for arm in ARMS:
            record = pair[arm]
            choices = record["first_side_counts_and_objectives"]
            first, cost = min(choices, key=lambda item: (item[1], abs(item[0] - a), item[0]))
            count_moved = abs(first - a)
            if (dict(choices)[a] != record["fixed_objective"] or cost != record["objective"]
                    or record["faces"] != [first, a + b - first]
                    or count_moved != record["faces_transferred"] or (first - a) % 2):
                raise ValueError("Chosen count disagrees with its exact-sum trajectory minimum")
            if count_moved:
                covered[arm] += pair["source_faces"]
                moved[arm] += count_moved
    if covered != geometry["changed_source_faces"] or moved != geometry["faces_transferred"]:
        raise ValueError("Transfer coverage or redistributed face count is inconsistent")


def audit_asset(row, geometry, source):
    audit_splits(geometry)
    if (row["faces"] != geometry["target_faces"] or row["group"] != source["group"]
            or row["changed_source_faces"] != geometry["changed_source_faces"]):
        raise ValueError("Scored mesh identity or budget differs from audited input")
    cameras = {r["distance"]: r for r in source["runs"] if r["arm"] == "reference_full"}
    reference = {(d, i): load(r) for d, run in cameras.items() for i, r in enumerate(run["images"])}
    runs = {(r["arm"], r["distance"]): r for r in row["runs"]}
    scores = {(r["distance"], r["view"]): r["scores"] for r in row["views"]}
    if (len(scores) != 24 or scores.keys() != reference.keys() or len(row["runs"]) != 4
            or set(runs) != {(arm, d) for arm in ARMS for d in cameras}):
        raise ValueError("Expected 24 views per scored arm")
    means = {}
    error = 0.0
    for arm in ARMS:
        psnr_frames = []
        for distance, camera in cameras.items():
            run = runs[arm, distance]
            check_log(run, camera)
            if len(run["images"]) != 12:
                raise ValueError("Expected 12 images for each distance")
            for i, image in enumerate(run["images"]):
                if Path(image["path"]).name != f"frame_v{i:02d}.png":
                    raise ValueError("Invalid camera frame sequence")
                value = psnr(reference[distance, i], image)
                error = max(error, abs(value - scores[distance, i][arm]["psnr_db"]))
                psnr_frames.append(value)
        means[arm] = math.fsum(psnr_frames) / len(psnr_frames)
        error = max(error, abs(means[arm] - row["means"][arm]["psnr_db"]))
    return means, error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    atlas_path = tools / "operator_floor_decomposition_20261201.json"
    bc8_path = tools / "base_cut_bc8_scores_20261203.json"
    scores, geometry, atlas, bc8 = map(read, (args.scores, args.geometry, atlas_path, bc8_path))
    if (scores["status"] != "complete" or scores["geometry_sha256"] != digest(args.geometry)
            or scores["reference_sha256"] != digest(atlas_path) or scores["bc8_scores_sha256"] != digest(bc8_path)):
        raise ValueError("Audit receipts are incomplete or from different runs")
    records = {r["asset"]: r for r in geometry["assets"]}
    sources = {r["asset"]: r for r in atlas["assets"]}
    previous = {r["asset"]: r for r in bc8["assets"]}
    if len(scores["assets"]) != 12 or {r["asset"] for r in scores["assets"]} != records.keys():
        raise ValueError("Scores do not cover the frozen asset set")

    groups = defaultdict(lambda: defaultdict(list))
    error = 0.0
    coverage = dict.fromkeys(ARMS, 0)
    count = 0
    for row in scores["assets"]:
        slug = row["asset"]
        geo = records[slug]
        if row["status"] != "scored":
            if geo["status"] == "eligible" or row["status"] != geo["status"]:
                raise ValueError("An eligible asset was excluded from scoring")
            continue
        if geo["status"] != "eligible" or previous[slug]["faces"] != row["faces"]:
            raise ValueError("Scored asset does not match an admitted face budget")
        image_means, image_error = audit_asset(row, geo, sources[slug])
        error = max(error, image_error)
        count += 48
        old = previous[slug]["means"]
        values = {
            "locked_allocation": image_means[ARMS[0]] - old["locked"]["psnr_db"],
            "synchronized_allocation": image_means[ARMS[1]] - old["synchronized"]["psnr_db"],
            "seam_with_reallocation": image_means[ARMS[1]] - image_means[ARMS[0]],
            "union_minus_locked_reallocated": old["union"]["psnr_db"] - image_means[ARMS[0]],
        }
        values["allocation_interaction"] = values["synchronized_allocation"] - values["locked_allocation"]
        for name, value in values.items():
            groups[name][row["group"]].append(value)
        for arm in ARMS:
            coverage[arm] += 2 * geo["changed_source_faces"][arm] >= geo["source_faces"]
    if not count or error > 1e-9 or coverage != scores["models_with_changed_splits"]:
        raise ValueError("Independent capture or coverage check failed")

    results = {}
    for name, memberships in groups.items():
        means = [math.fsum(xs) / len(xs) for xs in memberships.values()]
        draws = np.random.default_rng(20261209).integers(len(means), size=(20_000, len(means)))
        interval = np.quantile(np.asarray(means)[draws].mean(axis=1), [0.025, 0.975])
        mean = math.fsum(means) / len(means)
        stored = scores["contrasts"][name]["psnr_db"]
        if (abs(mean - stored["mean"]) > 1e-9 or not np.allclose(interval, stored["ci95_percentile"],
                                                                rtol=0, atol=1e-9)):
            raise ValueError(f"Independent contrast disagrees: {name}")
        results[name] = {"mean": mean, "ci95_db": interval.tolist()}
    receipt = {"status": "pass", "score_sha256": digest(args.scores), "script_sha256": digest(Path(__file__)),
               "frames": count, "max_abs_psnr_error_db": error, "contrast_psnr_db": results}
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"Verified choices and {count} raw frames, PSNR max error {error:.3g} dB", flush=True)


if __name__ == "__main__":
    main()

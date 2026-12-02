#!/usr/bin/env python3
"""Independently rehash and reconstruct BC-10's raw-image PSNR effects."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, psnr, read
from audit_base_cut_scores import ROOT, digest, load

ARMS = ("other_patch_subtracted", "marginal_error")
CONTROLS = ("endpoint_qem", "compatible_meshoptimizer", "global_meshoptimizer")


def recalculate(score, source, geometry):
    if score["faces"] != geometry["target_faces"] or score["group"] != source["group"]:
        raise ValueError("Score is paired to different geometry or source group")
    refs = {r["distance"]: r for r in source["runs"] if r["arm"] == "reference_full"}
    candidates = {(r["arm"], r["distance"]): r for r in score["runs"]}
    views = {(v["distance"], v["view"]): v["scores"] for v in score["views"]}
    if (len(score["runs"]) != 4 or len(views) != 24
            or candidates.keys() != {(arm, d) for arm in ARMS for d in refs}):
        raise ValueError("Expected four runs and 24 unique view pairs")
    values = defaultdict(list)
    worst = 0.0
    for distance, reference in refs.items():
        sources = [load(r) for r in reference["images"]]
        for arm in ARMS:
            run = candidates[arm, distance]
            check_log(run, reference)
            for i, (raw, rendered) in enumerate(zip(sources, run["images"], strict=True)):
                if Path(rendered["path"]).name != f"frame_v{i:02d}.png":
                    raise ValueError("Capture frame and camera index disagree")
                value = psnr(raw, rendered)
                worst = max(worst, abs(value - views[distance, i][arm]["psnr_db"]))
                values[arm].append(value)
    if any(len(frames) != 24 for frames in values.values()):
        raise ValueError("Missing captured images")
    means = {arm: math.fsum(frames) / len(frames) for arm, frames in values.items()}
    worst = max(worst, *(abs(value - score["means"][arm]["psnr_db"]) for arm, value in means.items()))
    return means, worst


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    reference = tools / "operator_floor_decomposition_20261201.json"
    bc7 = tools / "base_cut_bc7_scores_20261203.json"
    score, geometry, atlas, stock = map(read, (args.scores, args.geometry, reference, bc7))
    if (score["status"] != "complete" or score["geometry_sha256"] != digest(args.geometry)
            or score["reference_sha256"] != digest(reference) or score["bc7_scores_sha256"] != digest(bc7)):
        raise ValueError("Receipts do not bind completed scores to the archived inputs")
    records = {r["asset"]: r for r in geometry["assets"]}
    sources = {r["asset"]: r for r in atlas["assets"]}
    baselines = {r["asset"]: r for r in stock["assets"] if r["status"] == "scored"}
    if len(score["assets"]) != 12 or {r["asset"] for r in score["assets"]} != records.keys():
        raise ValueError("Candidate scores do not enumerate the exact frozen cohort")
    groups = defaultdict(lambda: defaultdict(list))
    frames = 0
    worst = 0.0
    for row in score["assets"]:
        slug = row["asset"]
        geo = records[slug]
        if row["status"] != "scored":
            if geo["status"] == "eligible" or geo["status"] != row["status"]:
                raise ValueError("A geometry-admitted model lacks a score")
            continue
        if geo["status"] != "eligible" or row["faces"] != baselines[slug]["faces"]:
            raise ValueError("A scored model lacks eligible or equal-face geometry")
        means, error = recalculate(row, sources[slug], geo)
        frames += 48
        worst = max(worst, error)
        prior = baselines[slug]
        archival = prior["means"] | {"global_meshoptimizer": prior["archive_means"]["meshoptimizer"]}
        for arm in ARMS:
            for base in CONTROLS:
                groups[arm, base][row["group"]].append(means[arm] - archival[base]["psnr_db"])
    if worst > 1e-9 or frames != score["scored_assets"] * 48 or not frames:
        raise ValueError("Independent PSNR audit failed")

    effects = defaultdict(dict)
    for (arm, base), grouped in groups.items():
        values = [math.fsum(xs) / len(xs) for xs in grouped.values()]
        draws = np.random.default_rng(20261210).integers(len(values), size=(20_000, len(values)))
        interval = np.quantile(np.asarray(values)[draws].mean(axis=1), [0.025, 0.975])
        mean = math.fsum(values) / len(values)
        stored = score["effects"][arm][base]["psnr_db"]
        if (abs(mean - stored["mean"]) > 1e-9
                or not np.allclose(interval, stored["ci95_percentile"], rtol=0, atol=1e-9)):
            raise ValueError(f"Independent source-group statistic disagrees: {arm} versus {base}")
        effects[arm][base] = {"mean": mean, "ci95_db": interval.tolist()}
    report = {"status": "pass", "score_sha256": digest(args.scores), "script_sha256": digest(Path(__file__)),
              "frames": frames, "max_psnr_error_db": worst, "effects_psnr_db": effects}
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"Recalculated {frames} raw candidate frames; max PSNR difference {worst:.3g} dB", flush=True)


if __name__ == "__main__":
    main()

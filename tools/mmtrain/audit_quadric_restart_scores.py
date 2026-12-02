#!/usr/bin/env python3
"""Independently verify BC-4 camera pairs and PSNR from raw images."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

import numpy as np

from audit_base_cut_scores import ROOT, digest, load
from audit_base_cut_quota_scores import check_log, psnr, read


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("--geometry", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    atlas = ROOT / "tools/mmtrain/operator_floor_decomposition_20261201.json"
    prior = ROOT / "tools/mmtrain/base_cut_bc3_scores_20261202.json"
    score, geometry = read(args.score), read(args.geometry)
    if (score["status"] != "complete" or score["archive_sha256"] != digest(atlas)
            or score["bc3_scores_sha256"] != digest(prior)
            or score["geometry_sha256"] != digest(args.geometry)):
        raise ValueError("Expected a completed, hash-bound BC-4 run")
    refs, baselines, admissibility = (
        {a["asset"]: a for a in doc["assets"]} for doc in (read(atlas), read(prior), geometry))
    if len(score["assets"]) != 16 or {r["asset"] for r in score["assets"]} != set(admissibility):
        raise ValueError("Expected all 16 frozen BC-4 rows")
    groups = defaultdict(list)
    frames = 0
    error = 0.0
    for row in score["assets"]:
        slug = row["asset"]
        geometry_row = admissibility[slug]
        if row["status"] != "scored":
            if row["status"] != geometry_row["status"]:
                raise ValueError(f"Eligibility mismatch: {slug}")
            continue
        if (geometry_row["status"] != "eligible" or row["face_count"] != geometry_row["target_faces"]
                or any(a["node_faces"] != geometry_row["node_quotas"]
                       for a in geometry_row["arms"].values())):
            raise ValueError(f"Unmatched geometry: {slug}")
        reference = {r["distance"]: r for r in refs[slug]["runs"] if r["arm"] == "reference_full"}
        retained = {r["distance"]: r for r in baselines[slug]["capture_runs"]}
        reset = {r["distance"]: r for r in row["capture_runs"]}
        metrics = {(r["distance"], r["view"]): r["scores"] for r in row["views"]}
        if len(reference) != 2 or set(reference) != set(retained) or set(reference) != set(reset):
            raise ValueError("Camera runs are unmatched")
        deltas = []
        for distance, ref in reference.items():
            old, new = retained[distance], reset[distance]
            check_log(old, ref)
            check_log(new, ref)
            for view, (a, b, c) in enumerate(zip(ref["images"], old["images"], new["images"],
                                                  strict=True)):
                pixels = load(a)
                x, y = psnr(pixels, b), psnr(pixels, c)
                saved = metrics[distance, view]
                error = max(error, abs(x - saved["retained_qem"]["psnr_db"]),
                            abs(y - saved["restarted_qem"]["psnr_db"]))
                deltas.append(x - y)
                frames += 1
        if len(deltas) != 24 or len(metrics) != 24:
            raise ValueError("Expected 24 paired images per model")
        groups[row["group"]].append(math.fsum(deltas) / 24)
    if frames != 24 * score["scored_assets"] or error > 1e-9 or not groups:
        raise ValueError("PSNR or image count mismatch")
    means = np.asarray([math.fsum(vals) / len(vals) for vals in groups.values()])
    indices = np.random.default_rng(20261204).integers(0, len(means), size=(20_000, len(means)))
    limits = np.quantile(means[indices].mean(axis=1), (0.025, 0.975))
    saved = score["bootstrap"]["psnr_db"]
    if not np.allclose([means.mean(), *limits], [saved["mean"], *saved["ci95_percentile"]],
                       rtol=0, atol=1e-9):
        raise ValueError("Bootstrapped PSNR interval mismatch")
    result = {"status": "pass", "score_sha256": digest(args.score),
              "script_sha256": digest(Path(__file__)), "checked_image_pairs": frames,
              "max_abs_psnr_error_db": error, "source_groups": len(means),
              "retained_minus_reset_db": float(means.mean()), "ci95_db": limits.tolist()}
    with args.out.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
        handle.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()

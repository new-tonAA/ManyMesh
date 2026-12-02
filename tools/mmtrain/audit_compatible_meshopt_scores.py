#!/usr/bin/env python3
"""Reproduce BC-7 paired PSNR and group uncertainty from the original PNGs."""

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
    archive = ROOT / "tools/mmtrain/operator_floor_decomposition_20261201.json"
    prior = ROOT / "tools/mmtrain/base_cut_bc3_scores_20261202.json"
    receipt, geometry = read(args.score), read(args.geometry)
    if (receipt["status"] != "complete" or receipt["geometry_sha256"] != digest(args.geometry)
            or receipt["reference_sha256"] != digest(archive)
            or receipt["bc3_score_sha256"] != digest(prior)):
        raise ValueError("Incomplete or unbound BC-7 capture")
    ref, base, eligible = ({r["asset"]: r for r in x["assets"]}
                           for x in (read(archive), read(prior), geometry))
    groups = defaultdict(list)
    max_error, frames = 0.0, 0
    for row in receipt["assets"]:
        slug = row["asset"]
        qualification = eligible[slug]
        if row["status"] != "scored":
            if qualification["status"] == "eligible":
                raise ValueError("Eligible model was not scored")
            continue
        if qualification["status"] != "eligible" or row["faces"] != qualification["target_faces"]:
            raise ValueError("Scored model does not meet the frozen geometry check")
        distances = {v["distance"]: v for v in row["capture_runs"]}
        original = {v["distance"]: v for v in base[slug]["capture_runs"]}
        saved = {(v["distance"], v["view"]): v["scores"] for v in row["views"]}
        diffs = []
        for r in ref[slug]["runs"]:
            if r["arm"] != "reference_full":
                continue
            d = r["distance"]
            a, b = original[d], distances[d]
            check_log(a, r)
            check_log(b, r)
            for view, imgs in enumerate(zip(r["images"], a["images"], b["images"], strict=True)):
                source = load(imgs[0])
                x, y = psnr(source, imgs[1]), psnr(source, imgs[2])
                v = saved[d, view]
                max_error = max(max_error, abs(x - v["endpoint_qem"]["psnr_db"]),
                                abs(y - v["compatible_meshoptimizer"]["psnr_db"]))
                diffs.append(y - x)
                frames += 1
        if len(diffs) != 24:
            raise ValueError("Unexpected paired image count")
        groups[row["group"]].append(math.fsum(diffs) / len(diffs))
    if not groups or max_error > 1e-9 or frames != receipt["scored_assets"] * 24:
        raise ValueError("Independent audit does not reproduce the paired images")
    means = np.asarray([math.fsum(s) / len(s) for s in groups.values()])
    draws = np.random.default_rng(20261206).integers(0, len(means), size=(20_000, len(means)))
    ci = np.quantile(means[draws].mean(axis=1), (0.025, 0.975))
    s = receipt["descriptive_bootstrap"]["psnr_db"]
    if not np.allclose([means.mean(), *ci], [s["mean"], *s["ci95_percentile"]], atol=1e-9, rtol=0):
        raise ValueError("Image-derived bootstrap disagrees with the score")
    result = {"status": "pass", "score_sha256": digest(args.score),
              "script_sha256": digest(Path(__file__)), "checked_pairs": frames,
              "max_abs_psnr_error_db": max_error, "source_groups": len(means),
              "stock_minus_endpoint_db": float(means.mean()), "ci95_db": ci.tolist()}
    with args.out.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
        handle.write("\n")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()

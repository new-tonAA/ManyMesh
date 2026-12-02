#!/usr/bin/env python3
"""Reproduce the BC-3 bootstrap from independently decoded RGB images."""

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
    parser.add_argument("--geometry-receipt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    archived = ROOT / "tools/mmtrain"
    archive_path = archived / "operator_floor_decomposition_20261201.json"
    bc2_path = archived / "base_cut_bc2_scores_20261202.json"
    score, geometry = read(args.score), read(args.geometry_receipt)
    if (score["status"] != "complete" or score["archive_sha256"] != digest(archive_path)
            or score["bc2_scores_sha256"] != digest(bc2_path)
            or score["geometry_receipt_sha256"] != digest(args.geometry_receipt)):
        raise ValueError("Expected the complete hash-bound BC-3 run")
    archive = {r["asset"]: r for r in read(archive_path)["assets"]}
    base = {r["asset"]: r for r in read(bc2_path)["assets"]}
    inputs = {r["asset"]: r for r in geometry["assets"]}
    if len(score["assets"]) != 16 or {r["asset"] for r in score["assets"]} != set(inputs):
        raise ValueError("Unexpected endpoint comparison population")
    grouped = defaultdict(list)
    checked = 0
    maximum_error = 0.0
    for row in score["assets"]:
        slug = row["asset"]
        arm = inputs[slug]
        if row["status"] != "scored":
            if arm["status"] != "ineligible":
                raise ValueError("Eligible asset is missing from the score")
            continue
        if arm["status"] != "eligible" or arm["node_faces"] != arm["node_quotas"]:
            raise ValueError("Scored endpoint output misses the exact quotas")
        references = [r for r in archive[slug]["runs"] if r["arm"] == "reference_full"]
        frees = {r["distance"]: r for r in base[slug]["capture_runs"]}
        endpoints = {r["distance"]: r for r in row["capture_runs"]}
        views = {(r["distance"], r["view"]): r["scores"] for r in row["views"]}
        if len(references) != len(frees) or len(references) != len(endpoints) or len(views) != 24:
            raise ValueError("Camera sweep count mismatch")
        diffs = []
        for ref in references:
            distance = ref["distance"]
            free, endpoint = frees[distance], endpoints[distance]
            check_log(free, ref)
            check_log(endpoint, ref)
            for i, triplet in enumerate(zip(ref["images"], free["images"], endpoint["images"],
                                            strict=True)):
                pixels = load(triplet[0])
                a, b = psnr(pixels, triplet[1]), psnr(pixels, triplet[2])
                stored = views[distance, i]
                maximum_error = max(maximum_error, abs(a - stored["quota_qem"]["psnr_db"]),
                                    abs(b - stored["endpoint_qem"]["psnr_db"]))
                diffs.append(a - b)
                checked += 1
        grouped[row["group"]].append(math.fsum(diffs) / 24)
    if not grouped or checked != 24 * score["scored_assets"] or maximum_error > 1e-9:
        raise ValueError("Paired PSNR output disagrees with the independent audit")
    values = np.asarray([(math.fsum(g) / len(g)) for g in grouped.values()])
    samples = np.random.default_rng(20261203).integers(0, len(values), (20_000, len(values)))
    interval = np.quantile(values[samples].mean(axis=1), [0.025, 0.975])
    aggregate = score["bootstrap"]["psnr_db"]
    if not np.allclose([values.mean(), *interval],
                       [aggregate["mean"], *aggregate["ci95_percentile"]], atol=1e-9, rtol=0):
        raise ValueError("Reported bootstrap disagrees with the independent audit")
    result = {"status": "pass", "score_sha256": digest(args.score),
              "script_sha256": digest(Path(__file__)), "raw_checked_pairs": checked,
              "max_abs_psnr_error_db": maximum_error, "source_groups": len(values),
              "free_minus_endpoints_db": float(values.mean()), "interval_95_db": interval.tolist()}
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()

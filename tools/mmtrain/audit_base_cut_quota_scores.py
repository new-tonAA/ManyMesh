#!/usr/bin/env python3
"""Independently verify the BC-2 raw captures and primary quota statistic."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

import numpy as np

from audit_base_cut_scores import ROOT, digest, load


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_log(run, reference):
    frame = run["images"][0]["path"].removeprefix("/mnt/e/ManyMesh/")
    log = (ROOT / frame).parent / "run.log"
    camera = log.parent / "cameras.txt"
    device = "D3D12 (Intel(R) Iris(R) Xe Graphics)"
    if (digest(log) != run["log_sha256"] or device not in log.read_text(encoding="utf-8")
            or digest(camera) != reference["camera_sha256"]
            or run["camera_sha256"] != reference["camera_sha256"]):
        raise ValueError(f"Raw camera, device or log binding failed: {log}")


def psnr(reference, row):
    residual = load(row) - reference
    sse = int(np.square(residual).sum(dtype=np.int64))
    return 120.0 if sse == 0 else 10.0 * math.log10(reference.size * 65025 / sse)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("--geometry-receipt", required=True, type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    archive = ROOT / "tools/mmtrain/operator_floor_decomposition_20261201.json"
    bc1 = ROOT / "tools/mmtrain/base_cut_bc1_scores_20261202.json"
    score, geometry, reference, old = [read(path) for path in
                                       (args.score, args.geometry_receipt, archive, bc1)]
    if (score["status"] != "complete" or score["archive_sha256"] != digest(archive)
            or score["bc1_score_sha256"] != digest(bc1)
            or score["geometry_receipt_sha256"] != digest(args.geometry_receipt)):
        raise ValueError("Expected a complete, hash-bound score")
    references = {r["asset"]: r for r in reference["assets"]}
    base = {r["asset"]: r for r in old["assets"]}
    inputs = {r["asset"]: r for r in geometry["assets"]}
    if len(score["assets"]) != 21 or {r["asset"] for r in score["assets"]} != set(inputs):
        raise ValueError("Expected exactly the 21 archived models")
    by_family = defaultdict(list)
    max_error = 0.0
    frames = 0
    for asset in score["assets"]:
        slug = asset["asset"]
        original = inputs[slug]
        if original["status"] != "eligible":
            if asset["status"] != original["status"]:
                raise ValueError("Score disagrees with geometry eligibility")
            continue
        if (asset["status"] != "scored" or asset["face_count"] != original["target_faces"]
                or original["arms"]["quota_qem"]["node_faces"] != original["node_quotas"]):
            raise ValueError("Score disagrees with frozen face quotas")
        refs = {r["distance"]: r for r in references[slug]["runs"] if r["arm"] == "reference_full"}
        locked = {r["distance"]: r for r in base[slug]["capture_runs"] if r["arm"] == "locked_qem"}
        quota = {r["distance"]: r for r in asset["capture_runs"]}
        views = {(r["distance"], r["view"]): r["scores"] for r in asset["views"]}
        if set(refs) != set(locked) or set(refs) != set(quota) or len(refs) != 2 or len(views) != 24:
            raise ValueError("Expected two complete paired camera sweeps")
        deltas = []
        for distance in sorted(refs):
            ref, existing, new = refs[distance], locked[distance], quota[distance]
            check_log(new, ref)
            check_log(existing, ref)
            for v, (a, b, c) in enumerate(zip(ref["images"], existing["images"], new["images"],
                                               strict=True)):
                pixels = load(a)
                b_psnr, c_psnr = psnr(pixels, b), psnr(pixels, c)
                row = views[distance, v]
                max_error = max(max_error, abs(row["locked_qem"]["psnr_db"] - b_psnr),
                                abs(row["quota_qem"]["psnr_db"] - c_psnr))
                deltas.append(b_psnr - c_psnr)
                frames += 1
        by_family[asset["group"]].append(math.fsum(deltas) / 24)
    if not by_family or frames != 24 * score["scored_assets"] or max_error > 1e-9:
        raise ValueError("Raw pair count or PSNR mismatch")
    means = np.asarray([math.fsum(values) / len(values) for values in by_family.values()])
    rng = np.random.default_rng(20261202)
    draws = rng.integers(0, len(means), (20_000, len(means)))
    interval = np.quantile(means[draws].mean(axis=1), [0.025, 0.975])
    stored = score["bootstrap"]["psnr_db"]
    if not np.allclose([means.mean(), *interval],
                       [stored["mean"], *stored["ci95_percentile"]], atol=1e-9, rtol=0):
        raise ValueError("Independent bootstrap disagrees with score")
    result = {"status": "pass", "score_sha256": digest(args.score),
              "audit_script_sha256": digest(Path(__file__)), "rehash_checked_pairs": frames,
              "max_absolute_psnr_delta_db": max_error, "source_groups": len(means),
              "quota_penalty_psnr_db": float(means.mean()), "interval_95_db": interval.tolist()}
    with args.out.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()

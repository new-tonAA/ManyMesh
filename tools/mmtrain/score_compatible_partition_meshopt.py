#!/usr/bin/env python3
"""Compare the BC-7 mixed-cut-compatible stock outputs with BC-3 endpoint QEM."""

import argparse
import os
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, read
from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, capture, hash_checked_views, verify_obj
from score_base_cut_quotas import audit_view, old_control_views


def evaluate(asset, prior, source, atlas, candidate_root, out):
    slug = asset["asset"]
    item = {"asset": slug, "group": asset["group"], "status": asset["status"]}
    if asset["status"] != "eligible":
        return {**item, "reason": asset["reason"]}
    if (prior["status"] != "scored" or prior["face_count"] != asset["target_faces"]
            or prior["group"] != asset["group"]):
        raise ValueError("Endpoint baseline identity or face count mismatch")
    ref = source["geometry_inputs"]["reference_full"]
    ref_path = Path(ref["path"])
    if digest(ref_path) != ref["sha256"]:
        raise ValueError("Original source hash mismatch")
    mesh = load_obj(ref_path)
    candidate = candidate_root / slug / "compatible_meshoptimizer.obj"
    hashes = asset["obj_sha256"]
    verify_obj(candidate, hashes[candidate.name], asset["target_faces"], audit(*mesh))
    if digest(candidate.parent / "neutral.mtl") != hashes["neutral.mtl"]:
        raise ValueError("Material hash mismatch")
    baseline = {(r["distance"], r["view"]): r["scores"]["endpoint_qem"] for r in prior["views"]}
    old_runs = {r["distance"]: r for r in prior["capture_runs"]}
    new_runs, views = [], []
    max_error = 0.0
    for distance in DISTANCES:
        frozen = next(r for r in source["runs"]
                      if r["arm"] == "reference_full" and r["distance"] == distance)
        reference = hash_checked_views(frozen)
        endpoint = old_control_views(old_runs[distance], frozen)
        paths, record = capture(atlas, frozen, candidate, out / slug / str(distance),
                                os.environ | atlas["environment"])
        check_log(record, frozen)
        new_runs.append({"distance": distance, **record})
        for view in range(VIEWS):
            before = baseline[distance, view]
            after = pair_metrics(reference[view], paths[view])
            max_error = max(max_error, audit_view(reference[view], endpoint[view], before),
                            audit_view(reference[view], paths[view], after))
            views.append({"distance": distance, "view": view,
                          "scores": {"endpoint_qem": before, "compatible_meshoptimizer": after}})
    means = {arm: {m: float(np.mean([v["scores"][arm][m] for v in views])) for m in METRICS}
             for arm in ("endpoint_qem", "compatible_meshoptimizer")}
    return {**item, "status": "scored", "faces": asset["target_faces"], "views": views,
            "capture_runs": new_runs, "means": means, "archive_means": prior["archive_means"],
            "stock_minus_endpoint": {m: means["compatible_meshoptimizer"][m] - means["endpoint_qem"][m]
                                     for m in METRICS},
            "surface": {"endpoint_qem": prior["surface"]["endpoint_qem"],
                        "compatible_meshoptimizer": surface_metrics(mesh, load_obj(candidate),
                                                                   100_000, 20261202)},
            "recomputed_psnr_max_error_db": max_error}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    q, out = args.geometry.resolve(), args.out.resolve()
    geometry = read(q)
    records = ROOT / "tools/mmtrain"
    bc6 = records / "base_cut_bc6_geometry_20261203.json"
    reference = records / "operator_floor_decomposition_20261201.json"
    bc3 = records / "base_cut_bc3_scores_20261202.json"
    prior_audit = records / "base_cut_bc3_scores_AUDIT_20261202.json"
    prior, audited, atlas = map(read, (bc3, prior_audit, reference))
    if (any(r["status"] != "complete" for r in (geometry, prior, atlas))
            or geometry["bc6_geometry_sha256"] != digest(bc6)
            or audited["status"] != "pass" or audited["score_sha256"] != digest(bc3)
            or prior["archive_sha256"] != digest(reference)):
        raise ValueError("Expected closed, hash-bound geometry and BC-3 scores")
    if (digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Pinned renderer or renderer source mismatch")
    baselines = {r["asset"]: r for r in prior["assets"]}
    originals = {r["asset"]: r for r in atlas["assets"]}
    if len(geometry["assets"]) != 16 or {r["asset"] for r in geometry["assets"]} != set(baselines):
        raise ValueError("Expected the full frozen cohort")
    out.mkdir(parents=True, exist_ok=False)
    report = {"status": "running", "geometry_sha256": digest(q), "bc3_score_sha256": digest(bc3),
              "bc3_audit_sha256": digest(prior_audit), "reference_sha256": digest(reference),
              "script_sha256": digest(Path(__file__)), "bench_sha256": EXPECTED_BENCH_SHA256,
              "device": EXPECTED_DEVICE, "assets": []}
    path = out / "score_receipt.json"
    for row in geometry["assets"]:
        slug = row["asset"]
        result = evaluate(row, baselines[slug], originals[slug], atlas, q.parent, out)
        report["assets"].append(result)
        write_json(path, report)
        print(slug, result["status"], flush=True)
    scored = [r for r in report["assets"] if r["status"] == "scored"]
    if scored:
        report["descriptive_bootstrap"] = {
            m: group_bootstrap([{"group": r["group"], "value": r["stock_minus_endpoint"][m]}
                                for r in scored], "value", seed=20261206) for m in METRICS
        }
    report.update(status="complete", scored_assets=len(scored),
                  decision="eligible_subset_only" if scored else "no_eligible_models")
    write_json(path, report)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Compare the frozen endpoint-only arm with free-placement quota QEM."""

import argparse
import importlib.metadata
import json
import os
from pathlib import Path

import numpy as np

from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, capture, hash_checked_views, verify_obj
from score_base_cut_quotas import audit_view, old_control_views


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate(row, archived, baseline, source, geometry_root, output):
    slug = row["asset"]
    item = {"asset": slug, "group": row["group"], "status": row["status"]}
    if row["status"] != "eligible":
        return item
    if (baseline["status"] != "scored" or baseline["face_count"] != row["face_count"]
            or baseline["group"] != row["group"] or row["node_faces"] != row["node_quotas"]):
        raise ValueError(f"Unmatched BC-3 face counts or source group: {slug}")
    source_item = archived["geometry_inputs"]["reference_full"]
    source_path = Path(source_item["path"])
    if digest(source_path) != source_item["sha256"]:
        raise ValueError(f"Reference geometry hash changed: {slug}")
    source_geometry = load_obj(source_path)
    folder = geometry_root / slug
    mesh = folder / "endpoint_qem.obj"
    verify_obj(mesh, row["obj_sha256"]["endpoint_qem.obj"], row["face_count"], audit(*source_geometry))
    if digest(folder / "neutral.mtl") != row["obj_sha256"]["neutral.mtl"]:
        raise ValueError(f"Neutral material hash changed: {slug}")

    refs = {r["distance"]: r for r in archived["runs"] if r["arm"] == "reference_full"}
    prior_runs = {r["distance"]: r for r in baseline["capture_runs"]}
    prior_scores = {(r["distance"], r["view"]): r["scores"]["quota_qem"] for r in baseline["views"]}
    captures, views = [], []
    max_error = 0.0
    for distance in DISTANCES:
        reference = refs[distance]
        ref = hash_checked_views(reference)
        old = old_control_views(prior_runs[distance], reference)
        current, captured = capture(source, reference, mesh,
                                    output / slug / str(distance) / "endpoint_qem",
                                    os.environ | source["environment"])
        captures.append({"distance": distance, "arm": "endpoint_qem", **captured})
        for view in range(VIEWS):
            before = prior_scores[distance, view]
            after = pair_metrics(ref[view], current[view])
            max_error = max(max_error, audit_view(ref[view], old[view], before),
                            audit_view(ref[view], current[view], after))
            views.append({"distance": distance, "view": view,
                          "scores": {"quota_qem": before, "endpoint_qem": after}})
    means = {arm: {metric: float(np.mean([r["scores"][arm][metric] for r in views])) for metric in METRICS}
             for arm in ("quota_qem", "endpoint_qem")}
    return {
        **item, "status": "scored", "face_count": row["face_count"],
        "capture_runs": captures, "views": views, "means": means,
        "archive_means": baseline["archive_means"],
        "free_minus_endpoints": {m: means["quota_qem"][m] - means["endpoint_qem"][m] for m in METRICS},
        "surface": {"quota_qem": baseline["surface"]["quota_qem"],
                    "endpoint_qem": surface_metrics(source_geometry, load_obj(mesh), 100_000, 20261202)},
        "max_psnr_audit_error_db": max_error,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry-receipt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    p, out = args.geometry_receipt.resolve(), args.out.resolve()
    basedir = ROOT / "tools/mmtrain"
    archive = basedir / "operator_floor_decomposition_20261201.json"
    bc2_scores = basedir / "base_cut_bc2_scores_20261202.json"
    bc2_audit = basedir / "base_cut_bc2_scores_AUDIT_20261202.json"
    bc2_geometry = basedir / "base_cut_bc2_geometry_20261202.json"
    source, baseline, checked, geometry = [read(file) for file in (archive, bc2_scores, bc2_audit, p)]
    if (geometry["status"] != "complete" or source["status"] != "complete"
            or baseline["status"] != "complete" or checked["status"] != "pass"
            or checked["score_sha256"] != digest(bc2_scores)
            or geometry["bc2_geometry_sha256"] != digest(bc2_geometry)
            or baseline["geometry_receipt_sha256"] != digest(bc2_geometry)
            or baseline["archive_sha256"] != digest(archive)):
        raise ValueError("Expected completed and hash-bound BC-2 and BC-3 receipts")
    if (digest(Path(source["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(source["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Pinned renderer or source hash changed")
    base = {r["asset"]: r for r in baseline["assets"] if r["status"] == "scored"}
    refs = {r["asset"]: r for r in source["assets"]}
    if len(geometry["assets"]) != 16 or {r["asset"] for r in geometry["assets"]} != set(base):
        raise ValueError("Expected the 16 paired BC-2 development models")
    out.mkdir(parents=True, exist_ok=False)
    report = {"status": "running", "geometry_receipt_sha256": digest(p),
              "bc2_scores_sha256": digest(bc2_scores), "bc2_audit_sha256": digest(bc2_audit),
              "archive_sha256": digest(archive), "bench_sha256": EXPECTED_BENCH_SHA256,
              "script_sha256": digest(Path(__file__)), "device": EXPECTED_DEVICE,
              "packages": {n: importlib.metadata.version(n) for n in source["packages"]}, "assets": []}
    path = out / "endpoint_score_receipt.json"
    for row in geometry["assets"]:
        slug = row["asset"]
        result = evaluate(row, refs[slug], base[slug], source, p.parent, out)
        report["assets"].append(result)
        write_json(path, report)
        print(slug, result["status"], flush=True)
    rows = [r for r in report["assets"] if r["status"] == "scored"]
    decision = "unresolved_eligibility"
    if rows:
        report["bootstrap"] = {
            metric: group_bootstrap([{"group": r["group"], "value": r["free_minus_endpoints"][metric]}
                                     for r in rows], "value", seed=20261203)
            for metric in METRICS}
        low, high = report["bootstrap"]["psnr_db"]["ci95_percentile"]
        if len(rows) == 16:
            decision = "intermediate_interval"
            if low >= 2.75:
                decision = "substantial_endpoint_penalty"
            elif -0.5 <= low <= high <= 0.5:
                decision = "small_endpoint_penalty"
            elif high < -0.5:
                decision = "endpoint_benefit"
    report.update(status="complete", decision=decision, scored_assets=len(rows))
    write_json(path, report)


if __name__ == "__main__":
    main()

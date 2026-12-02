#!/usr/bin/env python3
"""Pair Iris Xe images for BC-4 against the byte-identical BC-3 replay."""

import argparse
import importlib.metadata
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
from score_endpoint_quota_control import read


def evaluate(row, atlas, prior, environment, geometry_dir, out):
    slug = row["asset"]
    result = {"asset": slug, "group": row["group"], "status": row["status"]}
    if row["status"] != "eligible":
        return result
    baseline_mesh = geometry_dir / slug / "endpoint_qem.obj"
    mesh = geometry_dir / slug / "restarted_qem.obj"
    retained, restarted = (row["arms"][arm] for arm in ("retained_qem", "restarted_qem"))
    if (row["group"] != prior["group"] or row["target_faces"] != prior["face_count"]
            or any(a["node_faces"] != row["node_quotas"] for a in (retained, restarted))):
        raise ValueError(f"Missing matched per-node face counts: {slug}")
    ref = atlas["geometry_inputs"]["reference_full"]
    ref_path = Path(ref["path"])
    if digest(ref_path) != ref["sha256"]:
        raise ValueError("Frozen reference OBJ hash mismatch")
    ref_mesh = load_obj(ref_path)
    expected = audit(*ref_mesh)
    for arm, p in ((retained, baseline_mesh), (restarted, mesh)):
        verify_obj(p, arm["obj_sha256"][p.name], row["target_faces"], expected)
        if digest(p.parent / "neutral.mtl") != arm["obj_sha256"]["neutral.mtl"]:
            raise ValueError("Neutral material hash mismatch")
    refs = {r["distance"]: r for r in atlas["runs"] if r["arm"] == "reference_full"}
    prior_runs = {r["distance"]: r for r in prior["capture_runs"]}
    prior_scores = {(r["distance"], r["view"]): r["scores"]["endpoint_qem"] for r in prior["views"]}
    views, passes = [], []
    max_psnr_error = 0.0
    for distance in DISTANCES:
        ref_run = refs[distance]
        references = hash_checked_views(ref_run)
        before = old_control_views(prior_runs[distance], ref_run)
        after, run = capture(environment, ref_run, mesh,
                             out / slug / str(distance) / "restarted_qem",
                             os.environ | environment["environment"])
        passes.append({"distance": distance, "arm": "restarted_qem", **run})
        for view in range(VIEWS):
            old = prior_scores[distance, view]
            new = pair_metrics(references[view], after[view])
            max_psnr_error = max(max_psnr_error, audit_view(references[view], before[view], old),
                                 audit_view(references[view], after[view], new))
            views.append({"view": view, "distance": distance,
                          "scores": {"retained_qem": old, "restarted_qem": new}})
    means = {arm: {m: float(np.mean([v["scores"][arm][m] for v in views])) for m in METRICS}
             for arm in ("retained_qem", "restarted_qem")}
    return {**result, "status": "scored", "face_count": row["target_faces"], "means": means,
            "retained_minus_restarted": {m: means["retained_qem"][m] - means["restarted_qem"][m]
                                         for m in METRICS},
            "archive_means": prior["archive_means"], "capture_runs": passes, "views": views,
            "surface": {"retained_qem": prior["surface"]["endpoint_qem"],
                        "restarted_qem": surface_metrics(ref_mesh, load_obj(mesh), 100_000, 20261202)},
            "max_psnr_audit_error_db": max_psnr_error}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    path, out = args.geometry.resolve(), args.out.resolve()
    artifacts = ROOT / "tools/mmtrain"
    atlas = artifacts / "operator_floor_decomposition_20261201.json"
    prior_geometry = artifacts / "base_cut_bc3_geometry_20261202.json"
    prior_scores = artifacts / "base_cut_bc3_scores_20261202.json"
    prior_audit = artifacts / "base_cut_bc3_scores_AUDIT_20261202.json"
    geo, source, old, audited = [read(p) for p in (path, atlas, prior_scores, prior_audit)]
    if (any(r["status"] != "complete" for r in (geo, source, old))
            or audited["status"] != "pass" or audited["score_sha256"] != digest(prior_scores)
            or old["archive_sha256"] != digest(atlas)
            or geo["bc3_geometry_sha256"] != digest(prior_geometry)
            or old["geometry_receipt_sha256"] != digest(prior_geometry)):
        raise ValueError("BC-4 depends on a complete, hash-bound endpoint study")
    if (digest(Path(source["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(source["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Pinned renderer or source hash changed")
    baselines = {r["asset"]: r for r in old["assets"]}
    original = {r["asset"]: r for r in source["assets"]}
    prior_obj = {r["asset"]: r["obj_sha256"] for r in read(prior_geometry)["assets"]}
    if len(geo["assets"]) != 16 or {r["asset"] for r in geo["assets"]} != set(baselines):
        raise ValueError("Expected all 16 BC-3 models")
    report = {"status": "running", "geometry_sha256": digest(path),
              "bc3_scores_sha256": digest(prior_scores), "bc3_audit_sha256": digest(prior_audit),
              "archive_sha256": digest(atlas), "bench_sha256": EXPECTED_BENCH_SHA256,
              "script_sha256": digest(Path(__file__)), "device": EXPECTED_DEVICE,
              "packages": {n: importlib.metadata.version(n) for n in source["packages"]}, "assets": []}
    out.mkdir(parents=True, exist_ok=False)
    output = out / "score_receipt.json"
    for row in geo["assets"]:
        slug = row["asset"]
        if row["status"] == "eligible" and row["arms"]["retained_qem"]["obj_sha256"] != prior_obj[slug]:
            raise ValueError(f"Retained arm does not match BC-3: {slug}")
        r = evaluate(row, original[slug], baselines[slug], source, path.parent, out)
        report["assets"].append(r)
        write_json(output, report)
        print(slug, r["status"], flush=True)
    scored = [r for r in report["assets"] if r["status"] == "scored"]
    decision = "unresolved_eligibility"
    if scored:
        report["bootstrap"] = {
            m: group_bootstrap([{"group": r["group"], "value": r["retained_minus_restarted"][m]}
                                for r in scored], "value", seed=20261204) for m in METRICS
        }
        low, high = report["bootstrap"]["psnr_db"]["ci95_percentile"]
        if len(scored) == 16:
            decision = "intermediate_interval"
            if low >= 2.32:
                decision = "substantial_restart_penalty"
            elif -0.5 <= low <= high <= 0.5:
                decision = "small_restart_penalty"
            elif high < -0.5:
                decision = "restart_benefit"
    report.update(status="complete", decision=decision, scored_assets=len(scored))
    write_json(output, report)


if __name__ == "__main__":
    main()

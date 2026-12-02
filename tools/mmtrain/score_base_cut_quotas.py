#!/usr/bin/env python3
"""Measure the BC-2 quota penalty with the archived BC-1 cameras and controls."""

import argparse
import importlib.metadata
import json
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image

from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, capture, hash_checked_views, verify_obj


def old_control_views(run, reference):
    if (run["device"] != EXPECTED_DEVICE or run["camera_sha256"] != reference["camera_sha256"]
            or len(run["images"]) != VIEWS):
        raise ValueError("Archived BC-1 locked control differs from its reference")
    paths = []
    for view, row in enumerate(run["images"]):
        path = Path(row["path"])
        if path.name != f"frame_v{view:02d}.png" or digest(path) != row["sha256"]:
            raise ValueError(f"Archived BC-1 image hash mismatch: {path}")
        paths.append(path)
    return paths


def integer_rgb(path):
    with Image.open(path) as image:
        if image.size != (640, 360):
            raise ValueError(f"Unexpected image dimensions: {path}")
        return np.asarray(image.convert("RGB"), dtype=np.int32)


def audit_view(ref, candidate, stored):
    pixels = integer_rgb(ref)
    sse = int(np.square(integer_rgb(candidate) - pixels).sum(dtype=np.int64))
    psnr = 120.0 if sse == 0 else 10 * math.log10(pixels.size * 255**2 / sse)
    residual = abs(psnr - stored["psnr_db"])
    if not residual <= 1e-9:
        raise ValueError("Integer RGB audit disagrees with the reported PSNR")
    return residual


def evaluate(row, archived, old, source, geometry_root, output, env):
    slug = row["asset"]
    item = {"asset": slug, "group": row["group"], "status": row["status"]}
    if row["status"] != "eligible":
        return item
    if (old["status"] != "scored" or old["group"] != row["group"]
            or old["face_count"] != row["target_faces"]
            or row["arms"]["quota_qem"]["node_faces"] != row["node_quotas"]):
        raise ValueError(f"Wrong archived arm or quota: {slug}")
    src = archived["geometry_inputs"]["reference_full"]
    ref_path = Path(src["path"])
    if digest(ref_path) != src["sha256"]:
        raise ValueError(f"Archived source changed: {slug}")
    source_geom = load_obj(ref_path)
    expected = audit(*source_geom)
    arm_root = geometry_root / slug
    meshes = {arm: arm_root / f"{arm}.obj" for arm in ("locked_qem", "quota_qem")}
    for arm, path in meshes.items():
        verify_obj(path, row["arms"][arm]["obj_sha256"], row["target_faces"], expected)
        if digest(arm_root / "neutral.mtl") != row["arms"][arm]["material_sha256"]:
            raise ValueError(f"Archived material changed: {slug}")
    ref_runs = {r["distance"]: r for r in archived["runs"] if r["arm"] == "reference_full"}
    old_runs = {r["distance"]: r for r in old["capture_runs"] if r["arm"] == "locked_qem"}
    old_scores = {(r["distance"], r["view"]): r["scores"]["locked_qem"] for r in old["views"]}
    records, captures = [], []
    maximum_error = 0.0
    for distance in DISTANCES:
        ref = ref_runs[distance]
        reference = hash_checked_views(ref)
        locked = old_control_views(old_runs[distance], ref)
        quota, capture_record = capture(source, ref, meshes["quota_qem"],
                                        output / slug / str(distance) / "quota_qem", env)
        captures.append({"arm": "quota_qem", "distance": distance, **capture_record})
        for view in range(VIEWS):
            before = old_scores[(distance, view)]
            after = pair_metrics(reference[view], quota[view])
            maximum_error = max(maximum_error, audit_view(reference[view], locked[view], before),
                                audit_view(reference[view], quota[view], after))
            records.append({"distance": distance, "view": view,
                            "scores": {"locked_qem": before, "quota_qem": after}})
    means = {arm: {metric: float(np.mean([v["scores"][arm][metric] for v in records]))
                   for metric in METRICS} for arm in meshes}
    node_delta = np.asarray(row["arms"]["locked_qem"]["node_faces"]) - row["node_quotas"]
    if node_delta.sum() != 0:
        raise ValueError("Quota vectors have different total faces")
    return {
        **item, "status": "scored", "face_count": row["target_faces"],
        "reallocated_faces": int(node_delta[node_delta > 0].sum()),
        "capture_runs": captures, "views": records, "means": means,
        "archive_means": {arm: old["means"][f"archive_{arm}"]
                          for arm in ("manymesh", "qem", "meshoptimizer")},
        "locked_minus_quota": {metric: means["locked_qem"][metric] - means["quota_qem"][metric]
                               for metric in METRICS},
        "surface": {arm: surface_metrics(source_geom, load_obj(path), 100_000, 20261202)
                    for arm, path in meshes.items()},
        "max_psnr_audit_error_db": maximum_error,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry-receipt", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    geometry_path, output = args.geometry_receipt.resolve(), args.out.resolve()
    archive_path = ROOT / "tools/mmtrain/operator_floor_decomposition_20261201.json"
    prior_score = ROOT / "tools/mmtrain/base_cut_bc1_scores_20261202.json"
    prior_audit = ROOT / "tools/mmtrain/base_cut_bc1_scores_AUDIT_20261202.json"
    prior_geometry = ROOT / "tools/mmtrain/base_cut_bc1_geometry_20261202.json"
    source, old, audit_record, geometry = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in (archive_path, prior_score, prior_audit, geometry_path)]
    if (source["status"] != "complete" or old["status"] != "complete"
            or geometry["status"] != "complete" or audit_record["status"] != "pass"
            or audit_record["score_sha256"] != digest(prior_score)
            or old["archive_sha256"] != digest(archive_path)
            or geometry["bc1_geometry_receipt_sha256"] != digest(prior_geometry)
            or old["geometry_receipt_sha256"] != digest(prior_geometry)):
        raise ValueError("BC-1 and BC-2 receipts are not hash bound and complete")
    if (digest(Path(source["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(source["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Pinned renderer or source hash mismatch")
    archived_assets = {row["asset"]: row for row in source["assets"]}
    baseline = {row["asset"]: row for row in old["assets"]}
    if len(geometry["assets"]) != 21 or {r["asset"] for r in geometry["assets"]} != set(baseline):
        raise ValueError("Expected the frozen 21-model cohort")
    output.mkdir(parents=True, exist_ok=False)
    env = os.environ | source["environment"]
    report = {"status": "running", "geometry_receipt_sha256": digest(geometry_path),
              "bc1_score_sha256": digest(prior_score), "bc1_audit_sha256": digest(prior_audit),
              "archive_sha256": digest(archive_path), "script_sha256": digest(Path(__file__)),
              "bench_sha256": EXPECTED_BENCH_SHA256, "device": EXPECTED_DEVICE,
              "packages": {n: importlib.metadata.version(n) for n in source["packages"]},
              "assets": []}
    path = output / "quota_score_receipt.json"
    for row in geometry["assets"]:
        slug = row["asset"]
        result = evaluate(row, archived_assets[slug], baseline[slug], source,
                          geometry_path.parent, output, env)
        report["assets"].append(result)
        write_json(path, report)
        print(slug, result["status"], flush=True)
    scored = [r for r in report["assets"] if r["status"] == "scored"]
    decision = "unresolved_eligibility"
    if scored:
        report["bootstrap"] = {
            metric: group_bootstrap([{"group": r["group"], "value": r["locked_minus_quota"][metric]}
                                     for r in scored], "value", seed=20261202)
            for metric in METRICS}
        low, high = report["bootstrap"]["psnr_db"]["ci95_percentile"]
        if len(scored) == 21:
            decision = "unresolved_interval"
            if low >= 3.08:
                decision = "substantial_quota_penalty"
            elif -0.5 <= low <= high <= 0.5:
                decision = "small_quota_penalty"
            elif high < -0.5:
                decision = "quota_improves_psnr"
    report.update(status="complete", decision=decision, scored_assets=len(scored))
    write_json(path, report)


if __name__ == "__main__":
    main()

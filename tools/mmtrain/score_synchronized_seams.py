#!/usr/bin/env python3
"""Score BC-8's matched-face seam controls using the archived BC-7 cameras."""

import argparse
import os
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, read
from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from prepare_synchronized_seams import ARMS
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, capture, hash_checked_views, verify_obj
from score_base_cut_quotas import audit_view


def evaluate(asset, source, previous, atlas, geometry_root, out):
    slug = asset["asset"]
    item = {"asset": slug, "group": asset["group"], "status": asset["status"],
            "edited_source_faces": asset["edited_source_faces"],
            "source_faces": asset["source_faces"]}
    if asset["status"] != "eligible":
        return item
    quota = asset["target_faces"]
    if (previous["status"] != "scored" or previous["faces"] != quota
            or previous["group"] != asset["group"] or source["source_faces"] != item["source_faces"]):
        raise ValueError(f"Archived stock comparison differs from the frozen inputs: {slug}")
    original = source["geometry_inputs"]["reference_full"]
    reference_path = Path(original["path"])
    if digest(reference_path) != original["sha256"]:
        raise ValueError(f"Source hash changed: {slug}")
    mesh = load_obj(reference_path)
    topology = audit(*mesh)
    paths = {arm: geometry_root / slug / f"{arm}.obj" for arm in ARMS}
    hashes = asset["obj_sha256"]
    if digest(geometry_root / slug / "neutral.mtl") != hashes["neutral.mtl"]:
        raise ValueError(f"Material hash changed: {slug}")
    for path in paths.values():
        verify_obj(path, hashes[path.name], quota, topology)

    runs, views = [], []
    env = os.environ | atlas["environment"]
    for distance in DISTANCES:
        original_run = next(r for r in source["runs"]
                            if r["arm"] == "reference_full" and r["distance"] == distance)
        reference_frames = hash_checked_views(original_run)
        images = {}
        for arm, path in paths.items():
            frames, run = capture(atlas, original_run, path, out / slug / arm / str(distance), env)
            check_log(run, original_run)
            runs.append({"arm": arm, "distance": distance, **run})
            images[arm] = frames
        for view in range(VIEWS):
            reference = reference_frames[view]
            scores = {arm: pair_metrics(reference, frames[view]) for arm, frames in images.items()}
            for arm, frames in images.items():
                audit_view(reference, frames[view], scores[arm])
            views.append({"distance": distance, "view": view, "scores": scores})

    means = {arm: {m: float(np.mean([v["scores"][arm][m] for v in views])) for m in METRICS}
             for arm in ARMS}
    means["compatible_meshoptimizer"] = previous["means"]["compatible_meshoptimizer"]
    means["global_meshoptimizer"] = previous["archive_means"]["meshoptimizer"]
    return {**item, "status": "scored", "faces": quota, "means": means, "runs": runs,
            "views": views, "surface": {arm: surface_metrics(mesh, load_obj(path), 100_000, 20261202)
                                        for arm, path in paths.items()}}


def summarize(report):
    scored = [r for r in report["assets"] if r["status"] == "scored"]
    coverage = sum(2 * r["edited_source_faces"] >= r["source_faces"] for r in scored)
    comparisons = {}
    if scored:
        for arm in scored[0]["means"]:
            if arm == "synchronized":
                continue
            comparisons[arm] = {
                m: group_bootstrap([{"group": r["group"],
                                     "delta": r["means"]["synchronized"][m] - r["means"][arm][m]}
                                    for r in scored], "delta", seed=20261208) for m in METRICS}
    if coverage < 8:
        decision = "incomplete_coverage"
    elif (comparisons["locked"]["psnr_db"]["ci95_percentile"][0] > 0.5
          and comparisons["locked"]["ldr_flip"]["ci95_percentile"][1] < 0):
        decision = "primary_gate_passed"
    else:
        decision = "quality_gate_failed"
    report.update(status="complete", scored_assets=len(scored), models_with_half_faces_edited=coverage,
                  synchronized_minus=comparisons, decision=decision)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    geometry_path, out = args.geometry.resolve(), args.out.resolve()
    records = ROOT / "tools/mmtrain"
    atlas_path = records / "operator_floor_decomposition_20261201.json"
    bc7_path = records / "base_cut_bc7_scores_20261203.json"
    audit_path = records / "base_cut_bc7_scores_AUDIT_20261203.json"
    bc7_geometry_path = records / "base_cut_bc7_geometry_20261203.json"
    geometry, atlas, previous, audited = map(read, (geometry_path, atlas_path, bc7_path, audit_path))
    if (any(r["status"] != "complete" for r in (geometry, atlas, previous))
            or audited["status"] != "pass" or audited["score_sha256"] != digest(bc7_path)
            or previous["reference_sha256"] != digest(atlas_path)
            or previous["geometry_sha256"] != digest(bc7_geometry_path)
            or geometry["bc7_sha256"] != digest(bc7_geometry_path)
            or geometry["script_sha256"] != digest(records / "prepare_synchronized_seams.py")):
        raise ValueError("Geometry, camera archive or BC-7 score hash mismatch")
    if (digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Pinned renderer or renderer source changed")
    candidates = geometry["assets"]
    baselines = {r["asset"]: r for r in previous["assets"] if r["status"] == "scored"}
    originals = {r["asset"]: r for r in atlas["assets"]}
    if len(candidates) != 12 or {r["asset"] for r in candidates} != set(baselines):
        raise ValueError("Expected all 12 BC-7 eligible assets")
    out.mkdir(parents=True, exist_ok=False)
    receipt = out / "score_receipt.json"
    report = {"status": "running", "geometry_sha256": digest(geometry_path),
              "reference_sha256": digest(atlas_path), "bc7_scores_sha256": digest(bc7_path),
              "bc7_audit_sha256": digest(audit_path), "script_sha256": digest(Path(__file__)),
              "bench_sha256": EXPECTED_BENCH_SHA256, "device": EXPECTED_DEVICE, "assets": []}
    for row in candidates:
        slug = row["asset"]
        result = evaluate(row, originals[slug], baselines[slug], atlas, geometry_path.parent, out)
        report["assets"].append(result)
        write_json(receipt, report)
        print(slug, result["status"], flush=True)
    summarize(report)
    write_json(receipt, report)


if __name__ == "__main__":
    main()

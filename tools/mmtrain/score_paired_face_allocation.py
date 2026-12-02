#!/usr/bin/env python3
"""Capture and score BC-9's complementary face splits at exact budgets."""

import argparse
import os
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, read
from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from prepare_paired_face_allocation import ARMS
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, capture, hash_checked_views, verify_obj
from score_base_cut_quotas import audit_view

CONTRASTS = {
    "locked_allocation": {"locked_reallocated": 1, "locked": -1},
    "synchronized_allocation": {"synchronized_reallocated": 1, "synchronized": -1},
    "allocation_interaction": {"synchronized_reallocated": 1, "synchronized": -1,
                               "locked_reallocated": -1, "locked": 1},
    "seam_with_reallocation": {"synchronized_reallocated": 1, "locked_reallocated": -1},
    "union_minus_locked_reallocated": {"union": 1, "locked_reallocated": -1},
    "locked_reallocated_minus_stock": {"locked_reallocated": 1, "compatible_meshoptimizer": -1},
    "synchronized_reallocated_minus_stock": {"synchronized_reallocated": 1,
                                             "compatible_meshoptimizer": -1},
}


def capture_with_retry(atlas, ref, obj, directory):
    env = os.environ | atlas["environment"]
    try:
        return capture(atlas, ref, obj, directory, env)
    except RuntimeError:
        log = directory / "run.log"
        if not log.is_file() or log.stat().st_size:
            raise
        print(f"Empty renderer log, retrying the identical capture: {log}", flush=True)
        return capture(atlas, ref, obj, directory.with_name(directory.name + "-retry"), env)


def evaluate(row, previous, original, atlas, geometry, out):
    slug = row["asset"]
    if row["status"] != "eligible":
        return {k: row[k] for k in ("asset", "group", "status", "reason")}
    quota = row["target_faces"]
    if (previous["status"] != "scored" or quota != previous["faces"]
            or row["group"] != previous["group"] or row["source_faces"] != original["source_faces"]):
        raise ValueError(f"BC-8 capture or reference mismatch: {slug}")
    source = original["geometry_inputs"]["reference_full"]
    ref_path = Path(source["path"])
    if digest(ref_path) != source["sha256"]:
        raise ValueError(f"Full source geometry changed: {slug}")
    mesh = load_obj(ref_path)
    topology = audit(*mesh)
    candidates = {arm: geometry / slug / f"{arm}.obj" for arm in ARMS}
    hashes = row["obj_sha256"]
    if digest(geometry / slug / "neutral.mtl") != hashes["neutral.mtl"]:
        raise ValueError(f"Material changed: {slug}")
    for path in candidates.values():
        verify_obj(path, hashes[path.name], quota, topology)

    runs, views = [], []
    for distance in DISTANCES:
        ref = next(r for r in original["runs"] if r["arm"] == "reference_full" and r["distance"] == distance)
        refs = hash_checked_views(ref)
        images = {}
        for arm, path in candidates.items():
            frames, run = capture_with_retry(atlas, ref, path, out / slug / arm / str(distance))
            check_log(run, ref)
            runs.append({"arm": arm, "distance": distance, **run})
            images[arm] = frames
        for view in range(VIEWS):
            metrics = {}
            for arm, paths in images.items():
                metrics[arm] = pair_metrics(refs[view], paths[view])
                audit_view(refs[view], paths[view], metrics[arm])
            views.append({"distance": distance, "view": view, "scores": metrics})

    means = previous["means"] | {
        arm: {m: float(np.mean([v["scores"][arm][m] for v in views])) for m in METRICS} for arm in ARMS
    }
    return {"asset": slug, "group": row["group"], "status": "scored", "faces": quota,
            "source_faces": row["source_faces"], "changed_source_faces": row["changed_source_faces"],
            "faces_transferred": row["faces_transferred"], "runs": runs, "views": views, "means": means,
            "surface": previous["surface"] | {
                arm: surface_metrics(mesh, load_obj(path), 100_000, 20261202) for arm, path in candidates.items()
            }}


def summarize(report):
    scored = [r for r in report["assets"] if r["status"] == "scored"]
    coverage = {arm: sum(2 * r["changed_source_faces"][arm] >= r["source_faces"] for r in scored)
                for arm in ARMS}
    contrasts = {}
    if scored:
        for name, terms in CONTRASTS.items():
            contrasts[name] = {
                m: group_bootstrap([{"group": r["group"],
                                     "delta": sum(sign * r["means"][arm][m] for arm, sign in terms.items())}
                                    for r in scored], "delta", seed=20261209) for m in METRICS
            }
    decisions = {}
    for arm, name in zip(ARMS, ("locked_allocation", "synchronized_allocation"), strict=True):
        if coverage[arm] < 8:
            decisions[arm] = "incomplete_coverage"
        else:
            summary = contrasts[name]
            passed = (summary["psnr_db"]["ci95_percentile"][0] > 0.5
                      and summary["ldr_flip"]["ci95_percentile"][1] < 0)
            decisions[arm] = "quality_gate_passed" if passed else "quality_gate_failed"
    report.update(status="complete", scored_assets=len(scored), models_with_changed_splits=coverage,
                  contrasts=contrasts, decisions=decisions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume", action="store_true", help="Keep completed rows in a matching partial receipt")
    args = parser.parse_args()
    geometry_path, out = args.geometry.resolve(), args.out.resolve()
    records = ROOT / "tools/mmtrain"
    atlas_path = records / "operator_floor_decomposition_20261201.json"
    previous_path = records / "base_cut_bc8_scores_20261203.json"
    audit_path = records / "base_cut_bc8_scores_AUDIT_20261203.json"
    bc8_geometry_path = records / "base_cut_bc8_geometry_20261203.json"
    geometry, atlas, previous, previous_audit = map(read, (geometry_path, atlas_path, previous_path, audit_path))
    if (any(r["status"] != "complete" for r in (geometry, atlas, previous))
            or previous_audit["status"] != "pass" or previous_audit["score_sha256"] != digest(previous_path)
            or previous["reference_sha256"] != digest(atlas_path)
            or previous["geometry_sha256"] != digest(bc8_geometry_path)
            or geometry["bc8_geometry_sha256"] != digest(bc8_geometry_path)
            or geometry["script_sha256"] != digest(records / "prepare_paired_face_allocation.py")):
        raise ValueError("BC-9 input receipts are not hash-bound to BC-8")
    if (digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Pinned renderer or source changed")
    previous_geo = {r["asset"]: r for r in read(bc8_geometry_path)["assets"]}
    baselines = {r["asset"]: r for r in previous["assets"]}
    originals = {r["asset"]: r for r in atlas["assets"]}
    if len(geometry["assets"]) != 12 or {r["asset"] for r in geometry["assets"]} != baselines.keys():
        raise ValueError("Expected the complete BC-8 development cohort")
    receipt = out / "score_receipt.json"
    binding = {"geometry_sha256": digest(geometry_path), "reference_sha256": digest(atlas_path),
               "bc8_scores_sha256": digest(previous_path), "bc8_audit_sha256": digest(audit_path),
               "bench_sha256": EXPECTED_BENCH_SHA256, "device": EXPECTED_DEVICE}
    if args.resume:
        report = read(receipt)
        if report["status"] != "running" or any(report.get(k) != v for k, v in binding.items()):
            raise ValueError("Partial receipt does not match the frozen inputs")
        finished = report["assets"]
        if ([r["asset"] for r in finished] != [r["asset"] for r in geometry["assets"][:len(finished)]]
                or any(r["status"] == "running" for r in finished)):
            raise ValueError("Partial receipt does not contain a completed prefix")
        report.setdefault("previous_script_sha256", []).append(report["script_sha256"])
    else:
        out.mkdir(parents=True, exist_ok=False)
        report = {"status": "running", **binding, "assets": []}
    report["script_sha256"] = digest(Path(__file__))
    for row in geometry["assets"][len(report["assets"]):]:
        slug = row["asset"]
        incomplete = out / slug
        if args.resume and incomplete.is_dir():
            interrupted = out / "interrupted"
            interrupted.mkdir(exist_ok=True)
            preserved = interrupted / f"{slug}-{len(list(interrupted.glob(slug + '-*')))}"
            incomplete.rename(preserved)
            report.setdefault("preserved_partial_captures", []).append(str(preserved))
        if row["status"] == "eligible" and row["replay_obj_sha256"] != previous_geo[slug]["obj_sha256"]:
            raise ValueError(f"One or more BC-8 arms did not replay: {slug}")
        result = evaluate(row, baselines[slug], originals[slug], atlas, geometry_path.parent, out)
        report["assets"].append(result)
        write_json(receipt, report)
        print(slug, result["status"], flush=True)
    summarize(report)
    write_json(receipt, report)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Compare new source partitions using the pinned Iris Xe image pipeline."""

import argparse
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, read
from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from prepare_repartitioned_meshoptimizer import ARMS, ORIGINAL
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, hash_checked_views, verify_obj
from score_base_cut_quotas import audit_view
from score_paired_face_allocation import capture_with_retry

CONTRASTS = ((ARMS[1], ARMS[0]), (ARMS[1], ORIGINAL), (ARMS[0], ORIGINAL),
             (ARMS[1], "global_meshoptimizer"), (ARMS[0], "global_meshoptimizer"))


def evaluate(row, baseline, source, atlas, mesh_dir, out):
    slug = row["asset"]
    if row["status"] != "eligible":
        return {k: row[k] for k in ("asset", "group", "status", "reason")}
    faces = row["target_faces"]
    if (faces != baseline["faces"] or row["source_faces"] != source["source_faces"]
            or row["group"] != baseline["group"]):
        raise ValueError("Archived face count or source identity differs")
    original = source["geometry_inputs"]["reference_full"]
    path = Path(original["path"])
    if digest(path) != original["sha256"]:
        raise ValueError("Full source mesh changed")
    reference = load_obj(path)
    topology = audit(*reference)
    candidate_paths = {arm: mesh_dir / slug / f"{arm}.obj" for arm in ARMS}
    hashes = row["obj_sha256"]
    for path in candidate_paths.values():
        verify_obj(path, hashes[path.name], faces, topology)
    if digest(mesh_dir / slug / "neutral.mtl") != hashes["neutral.mtl"]:
        raise ValueError("Neutral material changed")

    runs, views = [], []
    frozen = {r["distance"]: r for r in source["runs"] if r["arm"] == "reference_full"}
    for distance in DISTANCES:
        ref = frozen[distance]
        reference_frames = hash_checked_views(ref)
        images = {}
        for arm, path in candidate_paths.items():
            frames, run = capture_with_retry(atlas, ref, path, out / slug / arm / str(distance))
            check_log(run, ref)
            images[arm] = frames
            runs.append({"arm": arm, "distance": distance, **run})
        for view in range(VIEWS):
            ref_image = reference_frames[view]
            metrics = {arm: pair_metrics(ref_image, frames[view]) for arm, frames in images.items()}
            for arm, frames in images.items():
                audit_view(ref_image, frames[view], metrics[arm])
            views.append({"distance": distance, "view": view, "scores": metrics})
    means = {ORIGINAL: baseline["means"][ORIGINAL], "global_meshoptimizer": baseline["archive_means"]["meshoptimizer"]}
    means.update({arm: {m: float(np.mean([v["scores"][arm][m] for v in views])) for m in METRICS} for arm in ARMS})
    return {"asset": slug, "group": row["group"], "status": "scored", "faces": faces,
            "source_faces": row["source_faces"], "distinct_partition_source_faces": row["distinct_partition_source_faces"],
            "runs": runs, "views": views, "means": means,
            "surface": {ORIGINAL: baseline["surface"][ORIGINAL]} | {
                arm: surface_metrics(reference, load_obj(path), 100_000, 20261202)
                for arm, path in candidate_paths.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    geometry_file, out = args.geometry.resolve(), args.out.resolve()
    records = ROOT / "tools/mmtrain"
    atlas_path = records / "operator_floor_decomposition_20261201.json"
    prior_path = records / "base_cut_bc7_scores_20261203.json"
    prior_geometry = records / "base_cut_bc7_geometry_20261203.json"
    audit_path = records / "base_cut_bc7_scores_AUDIT_20261203.json"
    geometry, atlas, prior, checked = map(read, (geometry_file, atlas_path, prior_path, audit_path))
    if (any(r["status"] != "complete" for r in (geometry, atlas, prior))
            or checked["status"] != "pass" or checked["score_sha256"] != digest(prior_path)
            or prior["reference_sha256"] != digest(atlas_path) or prior["geometry_sha256"] != digest(prior_geometry)
            or geometry["bc7_geometry_sha256"] != digest(prior_geometry)
            or geometry["script_sha256"] != digest(records / "prepare_repartitioned_meshoptimizer.py")):
        raise ValueError("Geometry and baseline hashes must match the complete archived receipts")
    if (digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Pinned renderer or source changed")
    actual = {r["asset"]: r for r in prior["assets"] if r["status"] == "scored"}
    originals = {r["asset"]: r for r in atlas["assets"]}
    cohort = geometry["assets"]
    if len(cohort) != 12 or {r["asset"] for r in cohort} != actual.keys():
        raise ValueError("Expected all 12 BC-7 development assets")
    receipt = out / "score_receipt.json"
    binding = {"geometry_sha256": digest(geometry_file), "reference_sha256": digest(atlas_path),
               "bc7_scores_sha256": digest(prior_path), "bc7_audit_sha256": digest(audit_path),
               "script_sha256": digest(Path(__file__)), "bench_sha256": EXPECTED_BENCH_SHA256,
               "device": EXPECTED_DEVICE}
    if args.resume:
        report = read(receipt)
        done = report["assets"]
        if (report["status"] != "running" or any(report.get(k) != v for k, v in binding.items())
                or [r["asset"] for r in done] != [r["asset"] for r in cohort[:len(done)]]):
            raise ValueError("Incomplete receipt does not match this run")
    else:
        out.mkdir(parents=True, exist_ok=False)
        report = {"status": "running", **binding, "assets": []}
        write_json(receipt, report)
    for row in cohort[len(report["assets"]):]:
        slug = row["asset"]
        partial = out / slug
        if args.resume and partial.is_dir():
            interrupted = out / "interrupted"
            interrupted.mkdir(exist_ok=True)
            preserved = interrupted / f"{slug}-{len(list(interrupted.glob(slug + '-*')))}"
            partial.rename(preserved)
            report.setdefault("preserved_partial_captures", []).append(str(preserved))
        result = evaluate(row, actual[slug], originals[slug], atlas, geometry_file.parent, out)
        report["assets"].append(result)
        write_json(receipt, report)
        print(slug, result["status"], flush=True)

    scored = [r for r in report["assets"] if r["status"] == "scored"]
    coverage = sum(4 * r["distinct_partition_source_faces"] >= r["source_faces"] for r in scored)
    effects = {}
    for arm, base in CONTRASTS if scored else ():
        effects.setdefault(arm, {})[base] = {m: group_bootstrap([
            {"group": r["group"], "delta": r["means"][arm][m] - r["means"][base][m]} for r in scored
        ], "delta", seed=20261211) for m in METRICS}
    decision = "incomplete_coverage"
    if coverage >= 8:
        passed = all(effects[ARMS[1]][base]["psnr_db"]["ci95_percentile"][0] > 0.5
                     and effects[ARMS[1]][base]["ldr_flip"]["ci95_percentile"][1] < 0
                     for base in (ARMS[0], ORIGINAL))
        decision = "quality_gate_passed" if passed else "quality_gate_failed"
    report.update(status="complete", scored_assets=len(scored), models_with_distinct_coverage=coverage,
                  effects=effects, decision=decision)
    write_json(receipt, report)


if __name__ == "__main__":
    main()

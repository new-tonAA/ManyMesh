#!/usr/bin/env python3
"""Score BC-12 using the archived BC-11 views and compact control."""

import argparse
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, read
from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from prepare_certified_seams import ARM, BASE
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, hash_checked_views, verify_obj
from score_base_cut_quotas import audit_view
from score_paired_face_allocation import capture_with_retry


def evaluate(row, baseline, original, atlas, mesh_root, out):
    slug = row["asset"]
    if row["status"] != "eligible":
        return {k: row[k] for k in ("asset", "group", "status", "reason")}
    if (row["target_faces"] != baseline["faces"] or row["group"] != baseline["group"]
            or row["source_faces"] != original["source_faces"]):
        raise ValueError("Archived control identity or quota differs")
    source_item = original["geometry_inputs"]["reference_full"]
    path = Path(source_item["path"])
    if digest(path) != source_item["sha256"]:
        raise ValueError("Full source mesh changed")
    source = load_obj(path)
    obj = mesh_root / slug / f"{ARM}.obj"
    verify_obj(obj, row["obj_sha256"][obj.name], row["target_faces"], audit(*source))
    if digest(obj.parent / "neutral.mtl") != row["obj_sha256"]["neutral.mtl"]:
        raise ValueError("Neutral material hash differs")

    runs, views = [], []
    refs = {r["distance"]: r for r in original["runs"] if r["arm"] == "reference_full"}
    for distance in DISTANCES:
        ref = refs[distance]
        reference = hash_checked_views(ref)
        found, run = capture_with_retry(atlas, ref, obj, out / slug / str(distance))
        check_log(run, ref)
        runs.append({"distance": distance, **run})
        for i in range(VIEWS):
            metrics = pair_metrics(reference[i], found[i])
            audit_view(reference[i], found[i], metrics)
            views.append({"distance": distance, "view": i, "metrics": metrics})
    means = {k: float(np.mean([v["metrics"][k] for v in views])) for k in METRICS}
    return {"status": "scored", "asset": slug, "group": row["group"], "faces": row["target_faces"],
            "source_faces": row["source_faces"], "accepted_source_faces": row["accepted_source_faces"],
            "means": baseline["means"] | {ARM: means}, "runs": runs, "views": views,
            "surface": baseline["surface"] | {ARM: surface_metrics(source, load_obj(obj), 100_000, 20261202)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    geometry_path, output = args.geometry.resolve(), args.out.resolve()
    tools = ROOT / "tools/mmtrain"
    atlas_file = tools / "operator_floor_decomposition_20261201.json"
    old_scores = tools / "base_cut_bc11_scores_20261203.json"
    old_geometry = tools / "base_cut_bc11_geometry_20261203.json"
    audit_file = tools / "base_cut_bc11_scores_AUDIT_20261203.json"
    geometry, atlas, baseline, checked = map(read, (geometry_path, atlas_file, old_scores, audit_file))
    if (any(r["status"] != "complete" for r in (geometry, atlas, baseline))
            or checked["status"] != "pass" or checked["score_sha256"] != digest(old_scores)
            or baseline["reference_sha256"] != digest(atlas_file) or baseline["geometry_sha256"] != digest(old_geometry)
            or geometry["bc11_geometry_sha256"] != digest(old_geometry)
            or geometry["script_sha256"] != digest(tools / "prepare_certified_seams.py")):
        raise ValueError("Expected hash-bound BC-11 controls and completed BC-12 geometry")
    if (digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Pinned renderer inputs changed")
    controls = {a["asset"]: a for a in baseline["assets"] if a["status"] == "scored"}
    originals = {a["asset"]: a for a in atlas["assets"]}
    cohort = geometry["assets"]
    if len(cohort) != 12 or {r["asset"] for r in cohort} != controls.keys():
        raise ValueError("Expected the full BC-11 cohort")
    binding = {"geometry_sha256": digest(geometry_path), "atlas_sha256": digest(atlas_file),
               "bc11_scores_sha256": digest(old_scores), "bc11_audit_sha256": digest(audit_file),
               "script_sha256": digest(Path(__file__)), "bench_sha256": EXPECTED_BENCH_SHA256,
               "device": EXPECTED_DEVICE}
    receipt = output / "score_receipt.json"
    if args.resume:
        report = read(receipt)
        if (report["status"] != "running" or any(report.get(k) != v for k, v in binding.items())
                or [r["asset"] for r in report["assets"]] != [r["asset"] for r in cohort[:len(report["assets"])]]):
            raise ValueError("Partial receipt is not a prefix of the frozen run")
    else:
        output.mkdir(parents=True, exist_ok=False)
        report = {"status": "running", "assets": [], **binding}
        write_json(receipt, report)
    for row in cohort[len(report["assets"]):]:
        slug = row["asset"]
        incomplete = output / slug
        if args.resume and incomplete.is_dir():
            interrupted = output / "interrupted"
            interrupted.mkdir(exist_ok=True)
            incomplete.rename(interrupted / f"{slug}-{len(list(interrupted.glob(slug + '-*')))}")
        result = evaluate(row, controls[slug], originals[slug], atlas, geometry_path.parent, output)
        report["assets"].append(result)
        write_json(receipt, report)
        print(slug, result["status"], flush=True)

    scored = [r for r in report["assets"] if r["status"] == "scored"]
    coverage = sum(4 * r["accepted_source_faces"] >= r["source_faces"] for r in scored)
    effects = {base: {m: group_bootstrap([
        {"group": r["group"], "gain": r["means"][ARM][m] - r["means"][base][m]} for r in scored
    ], "gain", seed=20261212) for m in METRICS} for base in scored[0]["means"] if base != ARM} if scored else {}
    decision = "incomplete_coverage"
    if coverage >= 8:
        psnr = effects[BASE]["psnr_db"]["ci95_percentile"]
        flip = effects[BASE]["ldr_flip"]["ci95_percentile"]
        decision = "quality_gate_passed" if psnr[0] > 0.5 and flip[1] < 0 else "quality_gate_failed"
    report.update(status="complete", decision=decision, scored_assets=len(scored), covered_assets=coverage, effects=effects)
    write_json(receipt, report)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Score the BC-10 ranking interventions against verified archived controls."""

import argparse
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, read
from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from prepare_collapse_priority import ARMS, BASELINE
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, hash_checked_views, verify_obj
from score_base_cut_quotas import audit_view
from score_paired_face_allocation import capture_with_retry

CONTROLS = (BASELINE, "compatible_meshoptimizer", "global_meshoptimizer")


def evaluate(row, prior, original, atlas, geometry_root, out):
    slug = row["asset"]
    if row["status"] != "eligible":
        return {k: row[k] for k in ("asset", "group", "status", "reason")}
    quota = row["target_faces"]
    if (prior["status"] != "scored" or prior["faces"] != quota or row["group"] != prior["group"]
            or row["source_faces"] != original["source_faces"]
            or any(arm["node_faces"] != row["node_quotas"] for arm in row["arms"].values())):
        raise ValueError(f"Geometry is not paired to the archived counts: {slug}")
    source = original["geometry_inputs"]["reference_full"]
    ref_path = Path(source["path"])
    if digest(ref_path) != source["sha256"]:
        raise ValueError(f"Full source mesh changed: {slug}")
    mesh = load_obj(ref_path)
    topology = audit(*mesh)
    candidates = {arm: geometry_root / slug / f"{arm}.obj" for arm in ARMS}
    hashes = row["obj_sha256"]
    if digest(geometry_root / slug / "neutral.mtl") != hashes["neutral.mtl"]:
        raise ValueError(f"Neutral material changed: {slug}")
    for path in candidates.values():
        verify_obj(path, hashes[path.name], quota, topology)

    runs, views = [], []
    refs = {r["distance"]: r for r in original["runs"] if r["arm"] == "reference_full"}
    for distance in DISTANCES:
        ref = refs[distance]
        reference = hash_checked_views(ref)
        captured = {}
        for arm, mesh_path in candidates.items():
            frames, run = capture_with_retry(atlas, ref, mesh_path, out / slug / arm / str(distance))
            check_log(run, ref)
            captured[arm] = frames
            runs.append({"arm": arm, "distance": distance, **run})
        for view in range(VIEWS):
            scores = {arm: pair_metrics(reference[view], paths[view]) for arm, paths in captured.items()}
            for arm, paths in captured.items():
                audit_view(reference[view], paths[view], scores[arm])
            views.append({"distance": distance, "view": view, "scores": scores})

    means = prior["means"] | {"global_meshoptimizer": prior["archive_means"]["meshoptimizer"]}
    for arm in ARMS:
        means[arm] = {m: float(np.mean([v["scores"][arm][m] for v in views])) for m in METRICS}
    return {"asset": slug, "group": row["group"], "status": "scored", "faces": quota,
            "runs": runs, "views": views, "means": means,
            "surface": prior["surface"] | {
                arm: surface_metrics(mesh, load_obj(path), 100_000, 20261202) for arm, path in candidates.items()
            }}


def summarize(report):
    scored = [r for r in report["assets"] if r["status"] == "scored"]
    effects = {}
    decisions = dict.fromkeys(ARMS, "incomplete_eligibility")
    if scored:
        for arm in ARMS:
            effects[arm] = {c: {m: group_bootstrap([
                {"group": r["group"], "effect": r["means"][arm][m] - r["means"][c][m]} for r in scored
            ], "effect", seed=20261210) for m in METRICS} for c in CONTROLS}
            if len(scored) < 10:
                continue
            baseline, stock = (effects[arm][c] for c in CONTROLS[:2])
            passes_baseline = (baseline["psnr_db"]["ci95_percentile"][0] > 0.5
                               and baseline["ldr_flip"]["ci95_percentile"][1] < 0)
            passes_stock = (stock["psnr_db"]["ci95_percentile"][0] > 0
                            and stock["ldr_flip"]["ci95_percentile"][1] < 0)
            decisions[arm] = ("baseline_gate_failed" if not passes_baseline else
                              "stock_gate_passed" if passes_stock else "stock_gate_failed")
    report.update(status="complete", scored_assets=len(scored), effects=effects, decisions=decisions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    geometry_path, out = args.geometry.resolve(), args.out.resolve()
    records = ROOT / "tools/mmtrain"
    atlas_path = records / "operator_floor_decomposition_20261201.json"
    prior_path = records / "base_cut_bc7_scores_20261203.json"
    audit_path = records / "base_cut_bc7_scores_AUDIT_20261203.json"
    bc3 = records / "base_cut_bc3_geometry_20261202.json"
    bc7 = records / "base_cut_bc7_geometry_20261203.json"
    geometry, atlas, prior, checked = map(read, (geometry_path, atlas_path, prior_path, audit_path))
    if (any(r["status"] != "complete" for r in (geometry, atlas, prior))
            or checked["status"] != "pass" or checked["score_sha256"] != digest(prior_path)
            or prior["reference_sha256"] != digest(atlas_path) or prior["geometry_sha256"] != digest(bc7)
            or geometry["bc3_geometry_sha256"] != digest(bc3) or geometry["bc7_geometry_sha256"] != digest(bc7)
            or geometry["script_sha256"] != digest(records / "prepare_collapse_priority.py")):
        raise ValueError("Expected hash-bound geometry and verified baseline scores")
    if (digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Pinned rendering inputs changed")
    baselines = {r["asset"]: r for r in prior["assets"] if r["status"] == "scored"}
    originals = {r["asset"]: r for r in atlas["assets"]}
    cohort = geometry["assets"]
    if len(cohort) != 12 or {r["asset"] for r in cohort} != baselines.keys():
        raise ValueError("Expected the complete BC-7 development cohort")

    receipt = out / "score_receipt.json"
    binding = {"geometry_sha256": digest(geometry_path), "reference_sha256": digest(atlas_path),
               "bc7_scores_sha256": digest(prior_path), "bc7_audit_sha256": digest(audit_path),
               "script_sha256": digest(Path(__file__)), "bench_sha256": EXPECTED_BENCH_SHA256,
               "device": EXPECTED_DEVICE}
    if args.resume:
        report = read(receipt)
        done = report["assets"]
        if (report["status"] != "running" or any(report.get(k) != v for k, v in binding.items())
                or [r["asset"] for r in done] != [r["asset"] for r in cohort[:len(done)]]):
            raise ValueError("Partial receipt does not match the frozen experiment")
    else:
        out.mkdir(parents=True, exist_ok=False)
        report = {"status": "running", **binding, "assets": []}
        write_json(receipt, report)
    for row in cohort[len(report["assets"]):]:
        slug = row["asset"]
        incomplete = out / slug
        if args.resume and incomplete.is_dir():
            preserved = out / "interrupted"
            preserved.mkdir(exist_ok=True)
            attempt = preserved / f"{slug}-{len(list(preserved.glob(slug + '-*')))}"
            incomplete.rename(attempt)
            report.setdefault("preserved_partial_captures", []).append(str(attempt))
        result = evaluate(row, baselines[slug], originals[slug], atlas, geometry_path.parent, out)
        report["assets"].append(result)
        write_json(receipt, report)
        print(slug, result["status"], flush=True)
    summarize(report)
    write_json(receipt, report)


if __name__ == "__main__":
    main()

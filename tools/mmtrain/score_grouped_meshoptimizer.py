#!/usr/bin/env python3
"""Render admitted group-size controls and score the frozen paired contrasts."""

import argparse
from pathlib import Path
from statistics import mean

from audit_base_cut_quota_scores import check_log, read
from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from prepare_grouped_meshoptimizer import ARMS, BASE, GLOBAL
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, hash_checked_views, verify_obj
from score_paired_face_allocation import capture_with_retry

SEED = 20261215


def evaluate(row, baseline, atlas_row, atlas, models, out):
    if (row["faces"] != baseline["faces"] or row["faces"] != atlas_row["candidate_faces"]
            or row["group"] != baseline["group"] or row["group"] != atlas_row["group"]):
        raise ValueError("Geometry, stock control, and global stock do not match budgets or source groups")
    source_item = atlas_row["geometry_inputs"]["reference_full"]
    original = Path(source_item["path"])
    if digest(original) != source_item["sha256"] or digest(models / "neutral.mtl") != row["original_obj_sha256"]["neutral.mtl"]:
        raise ValueError("Full source OBJ or neutral material changed")
    full = load_obj(original)
    topology = audit(*full)
    if len(full[1]) != row["source_faces"]:
        raise ValueError("Full source reference face count does not match geometry preflight")
    candidates = {}
    for name, arm in row["arms"].items():
        if arm["status"] == "eligible":
            path = models / f"{name}.obj"
            verify_obj(path, arm["obj_sha256"], row["faces"], topology)
            candidates[name] = path
    prior = {(v["distance"], v["view"]): v["scores"][BASE] for v in baseline["views"]}
    global_stock = {(v["distance"], v["view"]): v["native_meshoptimizer"] for v in atlas_row["per_view"]}
    references = {r["distance"]: r for r in atlas_row["runs"] if r["arm"] == "reference_full"}
    runs, views = [], []
    for distance in DISTANCES:
        ref = references[distance]
        refs = hash_checked_views(ref)
        captured = {}
        for name, mesh in candidates.items():
            frames, run = capture_with_retry(atlas, ref, mesh, out / name / str(distance))
            check_log(run, ref)
            runs.append({"arm": name, "distance": distance, **run})
            captured[name] = frames
        for i in range(VIEWS):
            k = distance, i
            measured = {n: pair_metrics(refs[i], frames[i]) for n, frames in captured.items()}
            views.append({"distance": distance, "view": i, "scores": {BASE: prior[k], GLOBAL: global_stock[k], **measured}})
    means = {name: {m: mean(v["scores"][name][m] for v in views) for m in METRICS} for name in views[0]["scores"]}
    surface = {BASE: baseline["surface"][BASE]}
    surface.update({name: surface_metrics(full, load_obj(obj), 100_000, 20261202) for name, obj in candidates.items()})
    return {"asset": row["asset"], "group": row["group"], "source_faces": row["source_faces"], "faces": row["faces"],
            "successful_coverage": {name: row["arms"][name]["grouped_source_faces"] for name in candidates},
            "runs": runs, "views": views, "means": means, "surface": surface}


def summarize(rows, arm):
    paired = [r for r in rows if arm in r["means"]]
    if not paired:
        return {"scored_models": 0, "coverage_models": 0}
    effects = {control: {m: group_bootstrap([
        {"group": r["group"], "delta": r["means"][arm][m] - r["means"][control][m]} for r in paired
    ], "delta", seed=SEED) for m in METRICS} for control in (BASE, GLOBAL)}
    base_gap = group_bootstrap([
        {"group": r["group"], "delta": r["means"][GLOBAL]["psnr_db"] - r["means"][BASE]["psnr_db"]} for r in paired
    ], "delta", seed=SEED)
    return {"scored_models": len(paired), "coverage_models": sum(2 * r["successful_coverage"][arm] >= r["source_faces"] for r in paired),
            "effects": effects, "original_global_gap_db": base_gap,
            "fraction_original_db_gap_recovered": effects[BASE]["psnr_db"]["mean"] / base_gap["mean"] if base_gap["mean"] > 0 else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    args.geometry, args.out = args.geometry.resolve(), args.out.resolve()
    tools = ROOT / "tools/mmtrain"
    paths = {"atlas": tools / "operator_floor_decomposition_20261201.json",
             "bc7_score": tools / "base_cut_bc7_scores_20261203.json", "geometry": args.geometry,
             "protocol": tools / "BASE_CUT_BC15_PROTOCOL_20261203.md"}
    hashes = {f"{name}_sha256": digest(path) for name, path in paths.items()}
    atlas, baseline, geometry = (read(paths[name]) for name in ("atlas", "bc7_score", "geometry"))
    if (any(doc["status"] != "complete" for doc in (atlas, baseline, geometry))
            or geometry["protocol_sha256"] != hashes["protocol_sha256"]
            or geometry["script_sha256"] != digest(tools / "prepare_grouped_meshoptimizer.py")
            or geometry["bc7_geometry_sha256"] != baseline["geometry_sha256"]
            or baseline["reference_sha256"] != hashes["atlas_sha256"]
            or digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Frozen geometry, protocol, reference, or renderer lineage failed")
    control = {r["asset"]: r for r in baseline["assets"] if r["status"] == "scored"}
    atlas_rows = {r["asset"]: r for r in atlas["assets"]}
    cohort = geometry["assets"]
    if len(cohort) != 12 or {r["asset"] for r in cohort} != control.keys():
        raise ValueError("Geometry set differs from the 12 audited BC-7 assets")
    binding = {**hashes, "script_sha256": digest(Path(__file__)), "bench_sha256": EXPECTED_BENCH_SHA256,
               "device": EXPECTED_DEVICE}
    receipt = args.out / "score_receipt.json"
    if args.resume:
        report = read(receipt)
        if (report["status"] != "running" or any(report[k] != v for k, v in binding.items())
                or [r["asset"] for r in report["assets"]] != [r["asset"] for r in cohort[:len(report["assets"])]]):
            raise ValueError("Partial report does not match this exact scoring run")
    else:
        args.out.mkdir(parents=True, exist_ok=False)
        report = {"status": "running", "assets": [], **binding}
        write_json(receipt, report)
    for row in cohort[len(report["assets"]):]:
        slug = row["asset"]
        out = args.out / slug
        if args.resume and out.exists():
            interrupted = args.out / "interrupted"
            interrupted.mkdir(exist_ok=True)
            out.rename(interrupted / f"{slug}-{len(list(interrupted.glob(slug + '-*')))}")
        report["assets"].append(evaluate(row, control[slug], atlas_rows[slug], atlas, args.geometry.parent / slug, out))
        write_json(receipt, report)
        print(slug, list(report["assets"][-1]["successful_coverage"]), flush=True)
    summary = {arm: summarize(report["assets"], arm) for arm in ARMS}
    primary = summary[ARMS[-1]]
    decision = "insufficient_coverage"
    if primary["coverage_models"] >= 10:
        primary_effects = primary["effects"][BASE]
        passed = (primary_effects["psnr_db"]["ci95_percentile"][0] > 0.5
                  and primary_effects["ldr_flip"]["ci95_percentile"][1] < 0)
        decision = "domain_effect_gate_passed" if passed else "domain_effect_gate_failed"
    report.update(status="complete", summary=summary, decision=decision)
    write_json(receipt, report)


if __name__ == "__main__":
    main()

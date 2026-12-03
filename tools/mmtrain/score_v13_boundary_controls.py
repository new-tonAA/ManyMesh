#!/usr/bin/env python3
"""Render and score the paired v1.3 constraint controls."""

import argparse
from copy import deepcopy
from pathlib import Path
from statistics import mean

from audit_base_cut_quota_scores import check_log, psnr, read
from audit_base_cut_scores import load
from audit_render_scored_seams import flip
from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from prepare_clusterlod_exact_faces import GROUPED as LEGACY, STOCK
from prepare_v13_boundary_controls import ARMS, GROUPS, LOCKED, RELEASED
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, hash_checked_views, verify_obj
from score_paired_face_allocation import capture_with_retry

CONTRASTS = ((GROUPS, LEGACY), (LOCKED, GROUPS), (RELEASED, LOCKED), (GROUPS, STOCK), (RELEASED, STOCK))
SEED = 20261218


def classify(result, count):
    if count < 6:
        return "insufficient_pairs"
    lo, hi = result["psnr_db"]["ci95_percentile"]
    flo, fhi = result["ldr_flip"]["ci95_percentile"]
    if lo > 0.5 and fhi < 0:
        return "material_gain"
    if hi < -0.5 and flo > 0:
        return "material_loss"
    if lo > -0.5 and hi < 0.5:
        return "small_psnr_effect"
    return "unresolved_at_frozen_margin"


def verify_worker(row, models):
    for tag, run in zip(("forward", "reverse"), row["worker"], strict=True):
        if (digest(models / f"{tag}_request.json") != run["request_sha256"]
                or digest(models / f"{tag}_response.json") != run["response_sha256"]):
            raise ValueError("v1.3 requests or responses changed before rendering")
    if read(models / "forward_response.json") != read(models / "reverse_response.json")[::-1]:
        raise ValueError("v1.3 responses depend on request order")


def evaluate(row, original, archived, atlas, models, out):
    verify_worker(row, models)
    source = original["geometry_inputs"]["reference_full"]
    path = Path(source["path"])
    if digest(path) != row["source_sha256"] or row["faces"] != archived["stock_faces"]:
        raise ValueError("Full source geometry or target face count changed")
    full = load_obj(path)
    topology = audit(*full)
    candidates = {a: models / f"{a}.obj" for a, result in row["arms"].items() if result["status"] == "eligible"}
    hashes = row["obj_sha256"]
    for mesh in candidates.values():
        verify_obj(mesh, hashes[mesh.name], row["faces"], topology)
    if candidates and digest(models / "neutral.mtl") != hashes["neutral.mtl"]:
        raise ValueError("Neutral material changed")
    refs = {r["distance"]: r for r in original["runs"] if r["arm"] == "reference_full"}
    views = {(v["distance"], v["view"]): deepcopy(v["metrics"]) for v in archived["views"]}
    runs, errors = [], {"psnr_db": 0.0, "ldr_flip": 0.0}
    for d in DISTANCES:
        ref = refs[d]
        ref_paths = hash_checked_views(ref)
        captures = {}
        for name, mesh in candidates.items():
            frames, run = capture_with_retry(atlas, ref, mesh, out / name / str(d))
            check_log(run, ref)
            runs.append({"arm": name, "distance": d, **run})
            captures[name] = frames, run["images"]
        for i in range(VIEWS):
            ref_item = ref["images"][i]
            rgb = load(ref_item)
            for name, (frames, entries) in captures.items():
                metrics = pair_metrics(ref_paths[i], frames[i])
                for m, actual in (("psnr_db", psnr(rgb, entries[i])), ("ldr_flip", flip(ref_item, entries[i]))):
                    errors[m] = max(errors[m], abs(metrics[m] - actual))
                views[d, i][name] = metrics
    if any(v > 1e-9 for v in errors.values()):
        raise ValueError("Independent PSNR or FLIP differs from recorded value")
    means = {a: {m: mean(v[a][m] for v in views.values()) for m in METRICS} for a in (LEGACY, STOCK, *candidates)}
    surfaces = dict(archived["surface"])
    surfaces.update({a: surface_metrics(full, load_obj(mesh), 100_000, 20261202) for a, mesh in candidates.items()})
    return {"asset": row["asset"], "group": row["group"], "faces": row["faces"], "means": means, "surface": surfaces,
            "runs": runs, "views": [{"distance": d, "view": v, "metrics": m} for (d, v), m in views.items()],
            "new_candidate_frames": len(candidates) * len(views), "independent_metric_errors": errors}


def summarize(rows):
    result = {}
    for a, b in CONTRASTS:
        paired = [r for r in rows if a in r["means"] and b in r["means"]]
        metrics = {m: group_bootstrap([{"group": r["group"], "delta": r["means"][a][m] - r["means"][b][m]}
                                        for r in paired], "delta", seed=SEED) for m in METRICS} if paired else {}
        result[f"{a}_minus_{b}"] = {"paired_models": [r["asset"] for r in paired], "metrics": metrics,
                                    "decision": classify(metrics, len(paired))}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    args.geometry, args.out = args.geometry.resolve(), args.out.resolve()
    tools = ROOT / "tools/mmtrain"
    atlas_path = tools / "operator_floor_decomposition_20261201.json"
    bc16_path = tools / "base_cut_bc16_scores_20261203.json"
    geo, atlas, bc16 = map(read, (args.geometry, atlas_path, bc16_path))
    check = read(tools / "base_cut_bc16_scores_AUDIT_20261203.json")
    if (geo["status"] != "complete" or len(geo["assets"]) != 8
            or geo["bc16_geometry_sha256"] != bc16["geometry_sha256"]
            or geo["script_sha256"] != digest(tools / "prepare_v13_boundary_controls.py")
            or geo["protocol_sha256"] != digest(tools / "BASE_CUT_BC18_PROTOCOL_20261203.md")
            or check["status"] != "pass" or check["score_sha256"] != digest(bc16_path)
            or bc16["atlas_sha256"] != digest(atlas_path)
            or digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Source, candidate, or archived comparator lineage changed")
    binding = {"geometry_sha256": digest(args.geometry), "atlas_sha256": digest(atlas_path),
               "bc16_scores_sha256": digest(bc16_path), "script_sha256": digest(Path(__file__)),
               "bench_sha256": EXPECTED_BENCH_SHA256, "device": EXPECTED_DEVICE}
    receipt = args.out / "score_receipt.json"
    if args.resume:
        report = read(receipt)
        if (report["status"] != "running" or any(report[k] != v for k, v in binding.items())
                or [r["asset"] for r in report["assets"]] != [r["asset"] for r in geo["assets"][:len(report["assets"])]]):
            raise ValueError("Partial run differs from the frozen geometry cohort")
    else:
        args.out.mkdir(parents=True, exist_ok=False)
        report = {"status": "running", "assets": [], **binding}
        write_json(receipt, report)
    archived = {r["asset"]: r for r in bc16["assets"] if r["status"] == "scored"}
    originals = {r["asset"]: r for r in atlas["assets"]}
    if archived.keys() != {r["asset"] for r in geo["assets"]}:
        raise ValueError("The archived board does not cover the frozen cohort")
    for row in geo["assets"][len(report["assets"]):]:
        slug = row["asset"]
        out = args.out / slug
        if args.resume and out.exists():
            interrupted = args.out / "interrupted"
            interrupted.mkdir(exist_ok=True)
            out.rename(interrupted / f"{slug}-{len(list(interrupted.glob(slug + '-*')))}")
        report["assets"].append(evaluate(row, originals[slug], archived[slug], atlas, args.geometry.parent / slug, out))
        write_json(receipt, report)
        print(slug, report["assets"][-1]["new_candidate_frames"], flush=True)
    report.update(status="complete", effects=summarize(report["assets"]))
    write_json(receipt, report)


if __name__ == "__main__":
    main()

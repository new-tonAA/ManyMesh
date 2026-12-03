#!/usr/bin/env python3
"""Measure exact-face BC-16 stock and grouped pairs on the archived cameras."""

import argparse
from pathlib import Path
from statistics import mean

from audit_base_cut_quota_scores import check_log, read
from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from prepare_clusterlod_exact_faces import GROUPED, STOCK
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, hash_checked_views, verify_obj
from score_paired_face_allocation import capture_with_retry

ARMS = (STOCK, GROUPED)
SEED = 20261216


def evaluate(row, original, atlas, folder, out):
    entry = {k: row[k] for k in ("asset", "group", "status", "stock_faces", "bc15_faces")}
    if row["status"] != "eligible":
        return entry
    source = Path(original["geometry_inputs"]["reference_full"]["path"])
    if (digest(source) != row["source_sha256"] or digest(folder / "neutral.mtl") != row["obj_sha256"]["neutral.mtl"]
            or row["stock_faces"] != sum(row["grouped"]["selected_quotas"])):
        raise ValueError("Exact-face pair, source, or evaluation material changed")
    full = load_obj(source)
    topo = audit(*full)
    candidates = {arm: folder / f"{arm}.obj" for arm in ARMS}
    for p in candidates.values():
        verify_obj(p, row["obj_sha256"][p.name], row["stock_faces"], topo)
    references = {r["distance"]: r for r in original["runs"] if r["arm"] == "reference_full"}
    runs, views = [], []
    for d in DISTANCES:
        ref = references[d]
        refs = hash_checked_views(ref)
        captures = {}
        for arm, p in candidates.items():
            frames, run = capture_with_retry(atlas, ref, p, out / arm / str(d))
            check_log(run, ref)
            captures[arm] = frames
            runs.append({"arm": arm, "distance": d, **run})
        for i in range(VIEWS):
            views.append({"distance": d, "view": i,
                          "metrics": {arm: pair_metrics(refs[i], frames[i]) for arm, frames in captures.items()}})
    surface = {arm: surface_metrics(full, load_obj(p), 100_000, 20261202) for arm, p in candidates.items()}
    means = {arm: {m: mean(v["metrics"][arm][m] for v in views) for m in METRICS} for arm in ARMS}
    return {**entry, "status": "scored", "runs": runs, "views": views, "means": means, "surface": surface}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    args.geometry, args.out = args.geometry.resolve(), args.out.resolve()
    tools = ROOT / "tools/mmtrain"
    atlas_path = tools / "operator_floor_decomposition_20261201.json"
    atlas, geometry = read(atlas_path), read(args.geometry)
    if (len(geometry["assets"]) != 12 or geometry["status"] != "complete" or geometry["atlas_sha256"] != digest(atlas_path)
            or geometry["protocol_sha256"] != digest(tools / "BASE_CUT_BC16_PROTOCOL_20261203.md")
            or geometry["script_sha256"] != digest(tools / "prepare_clusterlod_exact_faces.py")
            or digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Geometry protocol, original full references, or renderer changed")
    lineage = {"geometry_sha256": digest(args.geometry), "script_sha256": digest(Path(__file__)),
               "atlas_sha256": digest(atlas_path), "bench_sha256": EXPECTED_BENCH_SHA256, "device": EXPECTED_DEVICE}
    receipt = args.out / "score_receipt.json"
    if args.resume:
        report = read(receipt)
        if (report["status"] != "running" or any(report[k] != v for k, v in lineage.items())
                or [r["asset"] for r in report["assets"]] != [r["asset"] for r in geometry["assets"][:len(report["assets"])]]):
            raise ValueError("Partial report does not match this experiment")
    else:
        args.out.mkdir(parents=True, exist_ok=False)
        report = {"status": "running", "assets": [], **lineage}
        write_json(receipt, report)
    references = {r["asset"]: r for r in atlas["assets"]}
    for row in geometry["assets"][len(report["assets"]):]:
        slug = row["asset"]
        out = args.out / slug
        if args.resume and out.exists():
            interrupted = args.out / "interrupted"
            interrupted.mkdir(exist_ok=True)
            out.rename(interrupted / f"{slug}-{len(list(interrupted.glob(slug + '-*')))}")
        measured = evaluate(row, references[slug], atlas, args.geometry.parent / slug, out)
        report["assets"].append(measured)
        write_json(receipt, report)
        print(slug, measured["status"], flush=True)
    scored = [r for r in report["assets"] if r["status"] == "scored"]
    effects = {m: group_bootstrap([{ "group": r["group"], "delta": r["means"][GROUPED][m] - r["means"][STOCK][m]}
                                   for r in scored], "delta", seed=SEED) for m in METRICS} if scored else {}
    decision = "insufficient_exact_pairs"
    if len(scored) >= 8:
        passed = effects["psnr_db"]["ci95_percentile"][0] > 0.5 and effects["ldr_flip"]["ci95_percentile"][1] < 0
        decision = "static_gate_passed" if passed else "static_gate_failed"
    report.update(status="complete", scored_models=len(scored), effects=effects, decision=decision)
    write_json(receipt, report)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Render and independently verify the corrected per-node and grouped controls."""

import argparse
from pathlib import Path
from statistics import mean

from audit_base_cut_quota_scores import check_log, psnr, read
from audit_base_cut_scores import load
from audit_render_scored_seams import flip
from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, hash_checked_views, verify_obj
from score_paired_face_allocation import capture_with_retry

BASE, GROUPS = ARMS = ("corrected_nodes", "corrected_group_8")


def check_worker(row, folder):
    for tag, run in zip(("forward", "reverse"), row["worker"], strict=True):
        if (digest(folder / f"{tag}_request.json") != run["request_sha256"]
                or digest(folder / f"{tag}_response.json") != run["response_sha256"]):
            raise ValueError("Corrected batch archive changed")
    forward, reverse = (read(folder / f"{name}_response.json") for name in ("forward", "reverse"))
    if forward != reverse[::-1]:
        raise ValueError("Corrected worker changed with batch order")


def evaluate(row, original, atlas, folder, out):
    check_worker(row, folder)
    statuses = {k: v["status"] for k, v in row["arms"].items()}
    result = {"asset": row["asset"], "group": row["group"], "faces": row["faces"], "geometry_status": statuses}
    if any(statuses[arm] != "eligible" for arm in ARMS):
        return {**result, "status": "ineligible"}
    source = original["geometry_inputs"]["reference_full"]
    original_path = Path(source["path"])
    if digest(original_path) != source["sha256"] or row["faces"] != original["candidate_faces"]:
        raise ValueError("Archived full reference or equal-face comparison changed")
    full = load_obj(original_path)
    topology = audit(*full)
    meshes = {arm: folder / f"{arm}.obj" for arm in ARMS}
    for arm, path in meshes.items():
        verify_obj(path, row["arms"][arm]["obj_sha256"], row["faces"], topology)
    refs = {r["distance"]: r for r in original["runs"] if r["arm"] == "reference_full"}
    runs, views = [], []
    errors = {"psnr_db": 0.0, "ldr_flip": 0.0}
    for d in DISTANCES:
        reference = refs[d]
        image_paths = hash_checked_views(reference)
        captured = {}
        for name, mesh in meshes.items():
            frames, run = capture_with_retry(atlas, reference, mesh, out / name / str(d))
            check_log(run, reference)
            runs.append({"arm": name, "distance": d, **run})
            captured[name] = frames, run["images"]
        for i in range(VIEWS):
            ref_frame = reference["images"][i]
            pixels = load(ref_frame)
            scores = {}
            for name, (frames, items) in captured.items():
                values = pair_metrics(image_paths[i], frames[i])
                for m, actual in (("psnr_db", psnr(pixels, items[i])), ("ldr_flip", flip(ref_frame, items[i]))):
                    errors[m] = max(errors[m], abs(actual - values[m]))
                scores[name] = values
            views.append({"distance": d, "view": i, "scores": scores})
    if any(v > 1e-9 for v in errors.values()):
        raise ValueError("Independent PSNR or FLIP disagrees with recorded metrics")
    means = {arm: {m: mean(v["scores"][arm][m] for v in views) for m in METRICS} for arm in ARMS}
    surface = {arm: surface_metrics(full, load_obj(path), 100_000, 20261202) for arm, path in meshes.items()}
    return {**result, "status": "scored", "runs": runs, "views": views, "means": means, "surface": surface,
            "independent_metric_errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    args.geometry, args.out = args.geometry.resolve(), args.out.resolve()
    tools = ROOT / "tools/mmtrain"
    atlas_path = tools / "operator_floor_decomposition_20261201.json"
    protocol = tools / "BASE_CUT_BC17_PROTOCOL_20261203.md"
    geo, atlas = read(args.geometry), read(atlas_path)
    if (geo["status"] != "complete" or len(geo["assets"]) != 12
            or geo["input_sha256"] != digest(tools / "base_cut_bc15_geometry_20261203.json")
            or geo["script_sha256"] != digest(tools / "prepare_corrected_group_budget_recheck.py")
            or digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Corrected geometry cohort or pinned renderer changed")
    binding = {"geometry_sha256": digest(args.geometry), "protocol_sha256": digest(protocol),
               "atlas_sha256": digest(atlas_path), "script_sha256": digest(Path(__file__)),
               "bench_sha256": EXPECTED_BENCH_SHA256, "device": EXPECTED_DEVICE}
    receipt = args.out / "score_receipt.json"
    if args.resume:
        doc = read(receipt)
        if (doc["status"] != "running" or any(doc[k] != v for k, v in binding.items())
                or [r["asset"] for r in doc["assets"]] != [r["asset"] for r in geo["assets"][:len(doc["assets"])]]):
            raise ValueError("Partial result does not match the frozen cohort")
    else:
        args.out.mkdir(parents=True, exist_ok=False)
        doc = {"status": "running", "assets": [], **binding}
        write_json(receipt, doc)
    originals = {r["asset"]: r for r in atlas["assets"]}
    for row in geo["assets"][len(doc["assets"]):]:
        slug = row["asset"]
        out = args.out / slug
        if args.resume and out.exists():
            interrupted = args.out / "interrupted"
            interrupted.mkdir(exist_ok=True)
            out.rename(interrupted / f"{slug}-{len(list(interrupted.glob(slug + '-*')))}")
        result = evaluate(row, originals[slug], atlas, args.geometry.parent / slug, out)
        doc["assets"].append(result)
        write_json(receipt, doc)
        print(slug, result["status"], flush=True)
    rows = [r for r in doc["assets"] if r["status"] == "scored"]
    summary = {m: group_bootstrap([{"group": r["group"], "delta": r["means"][GROUPS][m] - r["means"][BASE][m]}
                                   for r in rows], "delta", seed=20261217) for m in METRICS} if rows else {}
    decision = "insufficient_pairs"
    if len(rows) >= 10:
        passed = summary["psnr_db"]["ci95_percentile"][0] > 0.5 and summary["ldr_flip"]["ci95_percentile"][1] < 0
        decision = "domain_effect_reproduced" if passed else "domain_effect_not_reproduced"
    doc.update(status="complete", scored_models=len(rows), effects=summary, decision=decision)
    write_json(receipt, doc)


if __name__ == "__main__":
    main()

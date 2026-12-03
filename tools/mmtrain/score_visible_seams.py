#!/usr/bin/env python3
"""Compare equal-edge facing and unoccluded seams against frozen controls."""

import argparse
import statistics
from pathlib import Path

from audit_base_cut_quota_scores import check_log, read
from cluster_decoder_surface_quality import surface_metrics
from prepare_base_cut_controls import audit
from prepare_visible_seams import ARMS, ROOT, digest
from preflight_base_cut_seams import load_obj
from run_operator_floor_decomposition_20261201 import (
    EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE, group_bootstrap, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, hash_checked_views, verify_obj
from score_paired_face_allocation import capture_with_retry


def evaluate(row, prior, item, atlas, folder, out):
    slug = row["asset"]
    if row["status"] != "eligible":
        return {k: row[k] for k in ("status", "asset", "group", "reason")}
    model = item["geometry_inputs"]["reference_full"]
    ref = Path(model["path"])
    if digest(ref) != model["sha256"] or row["source_faces"] != item["source_faces"]:
        raise ValueError("Original mesh changed")
    if row["target_faces"] != prior["faces"] or row["group"] != prior["group"]:
        raise ValueError("Archived comparator count or group changed")
    source = load_obj(ref)
    topology = audit(*source)
    paths, hashes = {a: folder / slug / f"{a}.obj" for a in ARMS}, row["obj_sha256"]
    for path in paths.values():
        verify_obj(path, hashes[path.name], row["target_faces"], topology)
    if digest(folder / slug / "neutral.mtl") != hashes["neutral.mtl"]:
        raise ValueError("Archived neutral material differs")
    views, runs = [], []
    for reference in (r for r in item["runs"] if r["arm"] == "reference_full"):
        distance = reference["distance"]
        ref_frames = hash_checked_views(reference)
        captures = {}
        for name, path in paths.items():
            images, run = capture_with_retry(atlas, reference, path, out / slug / name / str(distance))
            check_log(run, reference)
            runs.append({"arm": name, "distance": distance, **run})
            captures[name] = images
        for i, ref_frame in enumerate(ref_frames):
            views.append({"distance": distance, "view": i,
                          "scores": {a: pair_metrics(ref_frame, images[i]) for a, images in captures.items()}})
    if len(views) != 24:
        raise ValueError("Expected 24 reference-matched views")
    means = {a: {m: statistics.mean(v["scores"][a][m] for v in views) for m in METRICS} for a in ARMS}
    surfaces = {a: surface_metrics(source, load_obj(path), 100_000, 20261202) for a, path in paths.items()}
    return {"status": "scored", "asset": slug, "group": row["group"], "faces": row["target_faces"],
            "source_faces": row["source_faces"], "covered_faces": row["covered_faces"], "runs": runs, "views": views,
            "means": prior["means"] | means, "surface": prior["surface"] | surfaces}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    geo_path = args.geometry.resolve()
    original, prior_path, audit_path, prior_geometry = (tools / n for n in (
        "operator_floor_decomposition_20261201.json", "base_cut_bc12_scores_20261203.json",
        "base_cut_bc12_scores_AUDIT_20261203.json", "base_cut_bc12_geometry_20261203.json"))
    geo, atlas, prior, checked = map(read, (geo_path, original, prior_path, audit_path))
    if (geo["status"] != "complete" or geo["bc12_geometry_sha256"] != digest(prior_geometry)
            or geo["script_sha256"] != digest(tools / "prepare_visible_seams.py")
            or prior["geometry_sha256"] != digest(prior_geometry) or prior["atlas_sha256"] != digest(original)
            or checked["status"] != "pass" or checked["score_sha256"] != digest(prior_path)
            or digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Input receipts or renderer changed")
    control = {r["asset"]: r for r in prior["assets"] if r["status"] == "scored"}
    references = {r["asset"]: r for r in atlas["assets"]}
    if {r["asset"] for r in geo["assets"]} != control.keys() or len(geo["assets"]) != 11:
        raise ValueError("Candidate does not enumerate the 11-model cohort")
    output = args.out.resolve()
    receipt = output / "score_receipt.json"
    fields = {"geometry_sha256": digest(geo_path), "atlas_sha256": digest(original), "bc12_scores_sha256": digest(prior_path),
              "script_sha256": digest(Path(__file__)), "bench_sha256": EXPECTED_BENCH_SHA256, "device": EXPECTED_DEVICE}
    if args.resume:
        report = read(receipt)
        if (report["status"] != "running" or any(report[k] != v for k, v in fields.items())
                or [r["asset"] for r in report["assets"]] != [r["asset"] for r in geo["assets"][:len(report["assets"])]]):
            raise ValueError("Partial score report does not match the frozen run")
    else:
        output.mkdir(parents=True, exist_ok=False)
        report = {"status": "running", "assets": [], **fields}
        write_json(receipt, report)
    for row in geo["assets"][len(report["assets"]):]:
        slug = row["asset"]
        partial = output / slug
        if args.resume and partial.is_dir():
            preserved = output / "interrupted"
            preserved.mkdir(exist_ok=True)
            partial.rename(preserved / f"{slug}-{len(list(preserved.glob(slug + '-*')))}")
        result = evaluate(row, control[slug], references[slug], atlas, geo_path.parent, output)
        report["assets"].append(result)
        write_json(receipt, report)
        print(slug, result["status"], flush=True)
    scored = [r for r in report["assets"] if r["status"] == "scored"]
    covered = sum(4 * r["covered_faces"] >= r["source_faces"] for r in scored)
    effects = {base: {m: group_bootstrap([
        {"group": r["group"], "delta": r["means"][ARMS[1]][m] - r["means"][base][m]} for r in scored
    ], "delta", seed=20261213) for m in METRICS} for base in scored[0]["means"] if base != ARMS[1]} if scored else {}
    decision = "incomplete_coverage"
    if covered >= 6:
        passed = all(effects[a]["psnr_db"]["ci95_percentile"][0] > 0.5 and effects[a]["ldr_flip"]["ci95_percentile"][1] < 0
                     for a in (ARMS[0], "compact_partition", "certified_partition"))
        decision = "quality_gate_passed" if passed else "quality_gate_failed"
    report.update(status="complete", scored_assets=len(scored), covered_assets=covered, effects=effects, decision=decision)
    write_json(receipt, report)


if __name__ == "__main__":
    main()

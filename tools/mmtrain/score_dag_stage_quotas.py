#!/usr/bin/env python3
"""Score strict BC-5 matches with the pinned Iris Xe renderer."""

import argparse
import os
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log
from cluster_decoder_surface_quality import surface_metrics
from cluster_decoder_meshopt_baseline import HELPER, simplify_pair
from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, load_obj
from prepare_base_cut_controls import audit
from replay_dag_stage_quotas import boundary_match, read
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, pair_metrics, write_json,
)
from score_base_cut_controls import METRICS, capture, hash_checked_views
from score_base_cut_quotas import audit_view


def add_meshoptimizer(archive, source, mesh_audit, target, directory):
    existing = archive["geometry_inputs"]["meshoptimizer_msaa4"]
    path = Path(existing["path"])
    if digest(path) != existing["sha256"]:
        raise ValueError("Archived meshoptimizer geometry hash mismatch")
    p, f = load_obj(path)
    if len(f) == target and boundary_match(mesh_audit, audit(p, f)):
        return path, {"status": "eligible", "faces": len(f), "obj_sha256": digest(path),
                      "origin": "archived"}
    directory.mkdir()
    try:
        result, meta = simplify_pair({"source_positions": source[0], "source_triangles": source[1]},
                                     target)
        p, f = result["positions"], result["triangles"]
        if len(f) != target or not boundary_match(mesh_audit, audit(p, f)):
            return None, {"status": "ineligible", "faces": len(f),
                          "reason": "Budget, topology or boundary mismatch", "metadata": meta}
    except (OSError, ValueError) as error:
        return None, {"status": "ineligible", "reason": str(error)}
    hashes = export_appearance_objs(directory, {"meshoptimizer": (p, f)})
    return directory / "meshoptimizer.obj", {
        "status": "eligible", "faces": len(f), "origin": "fresh stock border-lock",
        "obj_sha256": hashes["meshoptimizer.obj"], "metadata": meta,
        "helper_sha256": digest(HELPER),
    }


def evaluate(row, archive, atlas, geometry_root, output):
    slug = row["asset"]
    if row["status"] != "eligible":
        return {"asset": slug, "status": row["status"]}
    archive_input = archive["geometry_inputs"]["reference_full"]
    ref_path = Path(archive_input["path"])
    if digest(ref_path) != row["reference_sha256"] or digest(ref_path) != archive_input["sha256"]:
        raise ValueError("Source OBJ hash mismatch")
    source = load_obj(ref_path)
    source_audit = audit(*source)
    folder = geometry_root / slug
    target = row["target_faces"]
    meshes = {arm: folder / f"{arm}.obj" for arm in ("direct", "staged", "linux_native")}
    for path in meshes.values():
        if digest(path) != row["obj_sha256"][path.name]:
            raise ValueError("Candidate OBJ hash mismatch")
    if digest(folder / "neutral.mtl") != row["obj_sha256"]["neutral.mtl"]:
        raise ValueError("Candidate material hash mismatch")
    stock, stock_record = add_meshoptimizer(archive, source, source_audit, target,
                                           output / f"{slug}-meshopt")
    if stock is not None:
        meshes["meshoptimizer"] = stock
    metrics, runs = [], []
    error = 0.0
    surfaces = {}
    geometry = {}
    for arm, path in meshes.items():
        p, f = load_obj(path)
        if len(f) != target or not boundary_match(source_audit, audit(p, f)):
            raise ValueError(f"Arm failed the final geometry gate: {slug}/{arm}")
        geometry[arm] = {"path": str(path), "obj_sha256": digest(path), "faces": len(f)}
        surfaces[arm] = surface_metrics(source, (p, f), 100_000, 20261202)
    for distance in DISTANCES:
        ref = next(r for r in archive["runs"]
                   if r["arm"] == "reference_full" and r["distance"] == distance)
        originals = hash_checked_views(ref)
        images = {}
        for arm, path in meshes.items():
            images[arm], run = capture(atlas, ref, path, output / slug / str(distance) / arm,
                                       os.environ | atlas["environment"])
            check_log(run, ref)
            runs.append({"arm": arm, "distance": distance, **run})
        for view in range(VIEWS):
            record = {}
            for arm, seq in images.items():
                metric = pair_metrics(originals[view], seq[view])
                error = max(error, audit_view(originals[view], seq[view], metric))
                record[arm] = metric
            metrics.append({"distance": distance, "view": view, "scores": record})
    means = {arm: {k: float(np.mean([r["scores"][arm][k] for r in metrics]))
                   for k in METRICS} for arm in meshes}
    return {"asset": slug, "status": "scored", "faces": target, "geometry": geometry,
            "coverage": row["eligible_source_faces"] / row["source_faces"],
            "paired_merges": row["paired_merges"], "meshoptimizer_control": stock_record,
            "runs": runs, "views": metrics, "surface": surfaces, "means": means,
            "direct_minus_staged": {k: means["direct"][k] - means["staged"][k] for k in METRICS},
            "max_abs_psnr_discrepancy": error}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    geometry_path, out = args.geometry.resolve(), args.out.resolve()
    geom = read(geometry_path)
    archived = ROOT / "tools/mmtrain/operator_floor_decomposition_20261201.json"
    atlas = read(archived)
    if geom["status"] != "complete" or geom["image_archive_sha256"] != digest(archived):
        raise ValueError("Incomplete or unbound geometry receipt")
    if (digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Pinned renderer or source hash mismatch")
    refs = {a["asset"]: a for a in atlas["assets"]}
    out.mkdir(parents=True, exist_ok=False)
    report = {"status": "running", "geometry_sha256": digest(geometry_path),
              "image_archive_sha256": digest(archived), "device": EXPECTED_DEVICE,
              "script_sha256": digest(Path(__file__)), "bench_sha256": EXPECTED_BENCH_SHA256,
              "metric_thread_limits": {k: os.environ.get(k) for k in ("OMP_NUM_THREADS",
                                                                      "OPENBLAS_NUM_THREADS")},
              "assets": []}
    for row in geom["assets"]:
        result = evaluate(row, refs[row["asset"]], atlas, geometry_path.parent, out)
        report["assets"].append(result)
        write_json(out / "score_receipt.json", report)
        print(row["asset"], result["status"], result.get("direct_minus_staged"), flush=True)
    scored = [r for r in report["assets"] if r["status"] == "scored"]
    decision = "unresolved_eligibility"
    if (len(scored) == 2 and all(r["coverage"] >= 0.8 for r in scored)
            and any(r["asset"] == "Ottoman_01" and r["paired_merges"] >= 1 for r in scored)):
        delta = [r["direct_minus_staged"] for r in scored]
        decision = "mixed_or_intermediate"
        if all(r["psnr_db"] <= 0.5 for r in delta):
            decision = "no_large_staging_loss"
        elif all(r["psnr_db"] >= 2.0 and r["ldr_flip"] < 0 for r in delta):
            decision = "large_staging_loss"
    report.update(status="complete", decision=decision)
    write_json(out / "score_receipt.json", report)


if __name__ == "__main__":
    main()

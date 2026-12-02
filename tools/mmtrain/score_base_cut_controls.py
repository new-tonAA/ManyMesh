#!/usr/bin/env python3
"""Render and score the audited BC-1 controls on the pinned Iris Xe path."""

import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess

import numpy as np

from prepare_base_cut_controls import audit
from preflight_appearance_meshes import same_boundary
from preflight_base_cut_seams import ROOT, digest, load_obj
from run_operator_floor_decomposition_20261201 import (
    DISTANCES, EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE,
    VIEWS, group_bootstrap, pair_metrics, write_json,
)

CONTROL_ARMS = ("global_qem", "locked_qem")
ARCHIVE_ARMS = ("manymesh_msaa4", "qem_msaa4", "meshoptimizer_msaa4")
METRICS = ("psnr_db", "ssim", "ldr_flip", "silhouette_xor_fraction")


def verify_obj(path, expected_hash, face_count, reference_audit, archived=False):
    if digest(path) != expected_hash:
        raise ValueError(f"OBJ hash changed: {path}")
    points, faces = load_obj(path)
    if len(faces) != face_count:
        raise ValueError(f"Wrong face count: {path}")
    boundary, topology = audit(points, faces)
    source_boundary, source_topology = reference_audit
    boundary_ok = boundary == source_boundary
    if archived and not boundary_ok:
        boundary_ok = same_boundary({(0, a, b) for a, b in source_boundary},
                                    {(0, a, b) for a, b in boundary})
    if not boundary_ok or topology != source_topology:
        raise ValueError(f"Source boundary or component signature changed: {path}")


def hash_checked_views(run):
    if run["status"] != "complete" or len(run["images"]) != VIEWS:
        raise ValueError("Expected a complete archived camera sweep")
    if not any(EXPECTED_DEVICE in line for line in run["device_lines"]):
        raise ValueError("Archived capture device mismatch")
    paths = []
    for view, image in enumerate(run["images"]):
        path = Path(image["path"])
        if path.name != f"frame_v{view:02d}.png" or digest(path) != image["sha256"]:
            raise ValueError(f"Archived image does not match its receipt: {path}")
        paths.append(path)
    return paths


def capture(source, reference, geometry, run_dir, env):
    run_dir.mkdir(parents=True, exist_ok=False)
    cameras = run_dir / "cameras.txt"
    command = reference["command"].copy()
    if (command[0] != source["bench"] or "--fsr-upscale" in command
            or command[command.index("--msaa") + 1] != "4"):
        raise ValueError("Expected the frozen native MSAA reference command")
    command[command.index("--out") + 1] = str(run_dir / "frame.png")
    command[command.index("--camera-out") + 1] = str(cameras)
    command[-1] = str(geometry)
    process = subprocess.run(command, cwd=source["working_directory"], env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, timeout=1800)
    log = run_dir / "run.log"
    log.write_text(process.stdout, encoding="utf-8")
    if (process.returncode != 0 or EXPECTED_DEVICE not in process.stdout
            or digest(cameras) != reference["camera_sha256"]):
        raise RuntimeError(f"Renderer, adapter or camera check failed: {log}")
    paths = [run_dir / f"frame_v{view:02d}.png" for view in range(VIEWS)]
    return paths, {
        "command": command,
        "camera_sha256": reference["camera_sha256"],
        "log_sha256": digest(log),
        "device": EXPECTED_DEVICE,
        "images": [{"path": str(path), "sha256": digest(path)} for path in paths],
    }


def evaluate(source, geometry_root, target, archive, output, env):
    slug = target["asset"]
    record = {"asset": slug, "group": target["group"]}
    if target["status"] != "eligible":
        return {**record, "status": target["status"]}
    if target["group"] != archive["group"] or target["target_faces"] != archive["candidate_faces"]:
        raise ValueError(f"Asset or face target mismatch: {slug}")
    geometry = {arm: geometry_root / slug / (arm + ".obj") for arm in CONTROL_ARMS}
    reference = archive["geometry_inputs"]["reference_full"]
    ref_path = Path(reference["path"])
    if digest(ref_path) != reference["sha256"]:
        raise ValueError(f"Reference OBJ mismatch: {slug}")
    ref_points, ref_faces = load_obj(ref_path)
    if len(ref_faces) != archive["source_faces"]:
        raise ValueError(f"Original source face count mismatch: {slug}")
    ref_audit = audit(ref_points, ref_faces)
    try:
        for arm in ARCHIVE_ARMS:
            item = archive["geometry_inputs"][arm]
            verify_obj(Path(item["path"]), item["sha256"], target["target_faces"],
                       ref_audit, archived=True)
    except ValueError as error:
        return {**record, "status": "archive_ineligible", "reason": str(error)}
    for arm, path in geometry.items():
        verify_obj(path, target["obj_sha256"][path.name], target["target_faces"], ref_audit)
    if digest(geometry_root / slug / "neutral.mtl") != target["obj_sha256"]["neutral.mtl"]:
        raise ValueError(f"Material hash changed: {slug}")
    runs = {(row["distance"], row["arm"]): row for row in archive["runs"]}
    archive_scores = {(row["distance"], row["view"]): row for row in archive["per_view"]}
    capture_rows = []
    views = []
    for distance in DISTANCES:
        ref = runs[distance, "reference_full"]
        ref_paths = hash_checked_views(ref)
        for arm in ARCHIVE_ARMS:
            run = runs[distance, arm]
            if run["camera_sha256"] != ref["camera_sha256"]:
                raise ValueError(f"Archived cameras disagree: {slug}/{distance}")
            hash_checked_views(run)
        captures = {}
        for arm, path in geometry.items():
            paths, receipt = capture(source, ref, path, output / slug / str(distance) / arm, env)
            captures[arm] = paths
            capture_rows.append({"arm": arm, "distance": distance, **receipt})
        for view in range(VIEWS):
            metrics = {arm: pair_metrics(ref_paths[view], captures[arm][view])
                       for arm in CONTROL_ARMS}
            for arm in ARCHIVE_ARMS:
                key = arm.removesuffix("_msaa4")
                metrics["archive_" + key] = archive_scores[distance, view]["native_" + key]
            views.append({"distance": distance, "view": view, "scores": metrics})
    means = {arm: {metric: float(np.mean([row["scores"][arm][metric] for row in views]))
                   for metric in METRICS} for arm in views[0]["scores"]}
    return {
        **record,
        "status": "scored",
        "face_count": target["target_faces"],
        "capture_runs": capture_rows,
        "views": views,
        "means": means,
        "seam_penalty_db": means["global_qem"]["psnr_db"] - means["locked_qem"]["psnr_db"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry-receipt", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    geometry_receipt = args.geometry_receipt.resolve()
    output = args.out.resolve()
    archive_path = ROOT / "tools/mmtrain/operator_floor_decomposition_20261201.json"
    source = json.loads(archive_path.read_text(encoding="utf-8"))
    geometry = json.loads(geometry_receipt.read_text(encoding="utf-8"))
    archived_assets = {row["asset"]: row for row in source["assets"]}
    if (geometry["status"] != "complete" or source["status"] != "complete"
            or len(archived_assets) != 21
            or {row["asset"] for row in geometry["assets"]} != set(archived_assets)):
        raise ValueError("Expected the complete frozen population in both receipts")
    if (digest(Path(source["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(source["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Pinned renderer or source hash mismatch")
    output.mkdir(parents=True, exist_ok=False)
    env = os.environ | source["environment"]
    report = {
        "status": "running",
        "archive_sha256": digest(archive_path),
        "geometry_receipt_sha256": digest(geometry_receipt),
        "script_sha256": digest(Path(__file__)),
        "bench_sha256": EXPECTED_BENCH_SHA256,
        "environment": source["environment"],
        "packages": {name: importlib.metadata.version(name) for name in source["packages"]},
        "assets": [],
    }
    path = output / "score_receipt.json"
    for target in geometry["assets"]:
        row = evaluate(source, geometry_receipt.parent, target,
                       archived_assets[target["asset"]], output, env)
        report["assets"].append(row)
        write_json(path, report)
        print(f'{row["asset"]}: {row["status"]}', flush=True)
    scored = [row for row in report["assets"] if row["status"] == "scored"]
    decision = "unresolved_eligibility"
    if scored:
        stats = group_bootstrap(scored, "seam_penalty_db", seed=20261202)
        report["seam_penalty_db"] = stats
        low, high = stats["ci95_percentile"]
        if len(scored) == 21 and stats["group_count"] == 16:
            decision = "unresolved_interval"
            if low >= 2.1:
                decision = "substantial_static_seam_penalty"
            elif low >= -0.5 and high <= 0.5:
                decision = "small_static_seam_penalty"
    report.update(status="complete", scored_assets=len(scored), decision=decision)
    write_json(path, report)


if __name__ == "__main__":
    main()

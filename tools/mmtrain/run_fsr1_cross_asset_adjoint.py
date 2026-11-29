#!/usr/bin/env python3
"""Measure midpoint FSR1 directional-derivative transfer on a second asset."""

import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shlex
import subprocess
import time

import numpy as np
from PIL import Image
import torch
from scipy.stats import spearmanr

from fsr1_mobile_torch import fsr1_mobile
import preflight_fsr1_cross_asset_adjoint as geometry_preflight


ROOT = geometry_preflight.ROOT
DATA = ROOT / "out/fsr1-cross-asset-adjoint-20261128"
RENDER = DATA / "render_v1"
PREFLIGHT = DATA / "preflight_v2.json"
DIRECTION_PREFLIGHT = DATA / "direction_preflight.json"
DIRECTIONS = DATA / "directions.npy"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_CROSS_ASSET_ADJOINT_20261128_PROTOCOL.md"
AMENDMENT = ROOT / "tools/mmtrain/FILAMENT_FSR1_CROSS_ASSET_ADJOINT_EXECUTION_AMENDMENT_20261128.md"
BUILD_PROVENANCE = ROOT / "tools/mmtrain/filament_fsr1_build_provenance_20261128.json"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_cross_asset_adjoint_20261128.json"
BENCH = "/root/ManyMesh-build/samples/mm_bench"
DISTRO = "ManyMesh-Ubuntu-D"
EXPECTED_BENCH_SHA256 = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"
EXPECTED_BENCH_SOURCE_SHA256 = "6089a1857b26e58fa331c73fc90166675e6da3fcb70a4964d60b8e572f980362"
EXPECTED_CAMERA_SHA256 = "bd4a77ea2ffe71537b3326a63a6c17fe833c78db4b3e8e5343b9298106b3feea"
SOURCE = geometry_preflight.REFERENCE
BASE_MESH = geometry_preflight.CANDIDATE
CAMERA_REFERENCE = ROOT / "out/filament-fsr1-quality-640x360-20261128/crystalline_iceplant/distance_3.3r/reference_msaa4/cameras.txt"
TRAIN_VIEWS = tuple(range(8))
VIEW_HELDOUT = tuple(range(8, 12))
VIEW_COUNT = 12
BOOTSTRAP_SEED = 20261130
BOOTSTRAP_SAMPLES = 2000
WIDTH, HEIGHT = 640, 360
INPUT_WIDTH, INPUT_HEIGHT = 320, 180


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n",
                         encoding="utf-8", newline="\n")
    temporary.replace(path)


def camera_rows(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            rows.append(" ".join(fields[:8]))
    return rows


def read_rgb(path, expected_size=None):
    with Image.open(path) as image:
        image = image.convert("RGB")
        if expected_size and image.size != expected_size:
            raise ValueError(f"image dimensions {image.size} != {expected_size}: {path}")
        return np.asarray(image, dtype=np.float32) / 255.0


def wsl_path(path):
    relative = Path(path).resolve().relative_to(ROOT).as_posix()
    return "/mnt/e/ManyMesh/" + relative


def capture_job(key, mesh, mode, eye, target, expected_camera_rows):
    out_dir = RENDER / key
    receipt_path = out_dir / "capture.json"
    if receipt_path.is_file():
        old = json.loads(receipt_path.read_text(encoding="utf-8"))
        if old.get("mesh_sha256") != sha256(mesh) or old.get("mode") != mode:
            raise ValueError(f"completed capture input changed: {key}")
        if len(old.get("frame_sha256", [])) != VIEW_COUNT:
            raise ValueError(f"completed capture has wrong frame count: {key}")
        for frame, expected in zip(old["frames"], old["frame_sha256"]):
            if sha256(frame) != expected:
                raise ValueError(f"saved capture frame hash mismatch: {frame}")
        if camera_rows(old["camera_file"]) != expected_camera_rows:
            raise ValueError(f"saved capture camera rows changed: {key}")
        return old
    if out_dir.exists() and any(out_dir.iterdir()):
        raise FileExistsError(f"partial capture exists without a valid receipt: {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)

    width, height = ((INPUT_WIDTH, INPUT_HEIGHT) if mode == "input" else
                     (WIDTH, HEIGHT))
    camera_file = out_dir / "cameras.txt"
    fields = [
        BENCH, "--headless", "--api=vulkan", "--window-size", f"{width}x{height}",
        "--fixed-timestep", "0.0166667", "--out", wsl_path(out_dir / "frame.png"),
        "--eye", ",".join(f"{float(x):.9g}" for x in eye),
        "--target", ",".join(f"{float(x):.9g}" for x in target),
        "--warmup", "0", "--measure", "1", "--views", str(VIEW_COUNT),
        "--camera-out", wsl_path(camera_file), "--no-shadows", "--msaa", "4",
    ]
    if mode == "input":
        fields.append("--postprocess-only")
    elif mode == "fsr":
        fields.append("--fsr-upscale")
    elif mode != "reference":
        raise ValueError(f"unknown capture mode: {mode}")
    fields.append(wsl_path(mesh))
    linux_command = "cd /root/ManyMesh && exec " + " ".join(shlex.quote(arg) for arg in fields)
    command = ["wsl", "-d", DISTRO, "-u", "root", "--exec", "/bin/bash", "-lc",
               linux_command]
    started = time.perf_counter()
    try:
        result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True,
                                encoding="utf-8", errors="replace", timeout=240)
    except subprocess.TimeoutExpired as error:
        (out_dir / "command.log").write_text(str(error.stdout or ""), encoding="utf-8")
        raise RuntimeError(f"capture timed out: {key}") from error
    log = result.stdout or ""
    (out_dir / "command.log").write_text(log, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"mm_bench failed for {key} ({result.returncode})")
    actual_rows = camera_rows(camera_file)
    if actual_rows != expected_camera_rows:
        raise ValueError(f"renderer generated a different camera ring: {key}")
    frames = [out_dir / f"frame_v{index:02d}.png" for index in range(VIEW_COUNT)]
    for frame in frames:
        read_rgb(frame, (width, height))
    capture = {
        "key": key,
        "mode": mode,
        "mesh": str(mesh.relative_to(ROOT).as_posix()),
        "mesh_sha256": sha256(mesh),
        "command": command,
        "return_code": result.returncode,
        "elapsed_seconds": time.perf_counter() - started,
        "camera_file": str(camera_file),
        "camera_sha256": sha256(camera_file),
        "frame_count": len(frames),
        "frames": [str(frame) for frame in frames],
        "frame_sha256": [sha256(frame) for frame in frames],
    }
    write_json(receipt_path, capture)
    return capture


def metric_summary(predicted, actual):
    predicted = np.asarray(predicted, dtype=np.float64)
    actual = np.asarray(actual, dtype=np.float64)
    rho = float(spearmanr(predicted, actual).statistic)
    sign_agreement = float(np.mean(np.sign(predicted) == np.sign(actual)))
    return {"spearman_rho": rho, "sign_agreement": sign_agreement,
            "direction_count": int(len(predicted))}


def bootstrap_rho_lower(predicted, actual):
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    predicted = np.asarray(predicted, dtype=np.float64)
    actual = np.asarray(actual, dtype=np.float64)
    values = np.empty(BOOTSTRAP_SAMPLES, dtype=np.float64)
    for sample in range(BOOTSTRAP_SAMPLES):
        indices = rng.integers(0, len(predicted), size=len(predicted))
        values[sample] = spearmanr(predicted[indices], actual[indices]).statistic
    values = values[np.isfinite(values)]
    return float(np.quantile(values, 0.025)) if len(values) else float("nan")


def main():
    torch.set_num_threads(2)
    if RECEIPT.exists():
        raise FileExistsError(f"refusing to overwrite {RECEIPT}")
    preflight = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    directions_receipt = json.loads(DIRECTION_PREFLIGHT.read_text(encoding="utf-8"))
    build = json.loads(BUILD_PROVENANCE.read_text(encoding="utf-8"))
    if preflight.get("status") != "geometry_preflight_pass":
        raise ValueError("geometry preflight did not pass")
    if preflight.get("preflight_script_sha256") != sha256(
            ROOT / "tools/mmtrain/preflight_fsr1_cross_asset_adjoint.py"):
        raise ValueError("geometry preflight script hash changed")
    if directions_receipt.get("status") != "serialized_geometry_direction_pool_frozen":
        raise ValueError("serialized direction preflight did not pass")
    if directions_receipt["selected_count"] != 32:
        raise ValueError("expected 32 frozen direction pairs")
    if build.get("current_binary_sha256") != EXPECTED_BENCH_SHA256:
        raise ValueError("renderer binary provenance changed")
    if build.get("current_workspace_revision") != "825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d":
        raise ValueError("workspace source revision changed")
    if sha256(ROOT / "samples/mm_bench.cpp") != EXPECTED_BENCH_SOURCE_SHA256:
        raise ValueError("mm_bench source hash changed")
    if sha256(CAMERA_REFERENCE) != EXPECTED_CAMERA_SHA256:
        raise ValueError("camera ring hash changed")
    if sha256(PROTOCOL) != directions_receipt["protocol_sha256"]:
        raise ValueError("direction pool is not bound to the current protocol")
    if sha256(PREFLIGHT) != directions_receipt["geometry_preflight_sha256"]:
        raise ValueError("direction pool is not bound to the current geometry preflight")
    if sha256(DIRECTIONS) != directions_receipt["direction_file_sha256"]:
        raise ValueError("direction array hash changed")
    for row in directions_receipt["directions"]:
        for sign in ("plus", "minus"):
            variant = ROOT / row["variant_paths"][sign]
            if sha256(variant) != row["variant_sha256"][sign]:
                raise ValueError(f"serialized variant hash changed: {variant}")
    direction_array = np.load(DIRECTIONS, allow_pickle=False).astype(np.float64)
    if direction_array.shape != (32, preflight["candidate"]["vertex_count"], 3):
        raise ValueError(f"unexpected direction array shape: {direction_array.shape}")
    if len(directions_receipt["directions"]) != 32:
        raise ValueError("direction receipt count mismatch")
    if list(DIRECTION_PREFLIGHT.parent.glob("variants/d*/plus/mesh.obj")) == []:
        raise ValueError("frozen direction geometry files are missing")

    existing_cameras = camera_rows(CAMERA_REFERENCE)
    if len(existing_cameras) != VIEW_COUNT:
        raise ValueError("frozen camera file does not contain 12 views")
    first_fields = existing_cameras[0].split()
    eye = [float(value) for value in first_fields[1:4]]
    target = [float(value) for value in first_fields[4:7]]
    initial = {
        "schema": 1,
        "status": "capturing",
        "asset": "crystalline_iceplant",
        "experiment_role": "second geometry for estimator development; not independent confirmation",
        "base_protocol_sha256": sha256(PROTOCOL),
        "execution_amendment_sha256": sha256(AMENDMENT),
        "geometry_preflight_sha256": sha256(PREFLIGHT),
        "direction_preflight_sha256": sha256(DIRECTION_PREFLIGHT),
        "direction_freezer_sha256": sha256(
            ROOT / "tools/mmtrain/freeze_fsr1_cross_asset_directions.py"),
        "direction_array_sha256": sha256(DIRECTIONS),
        "source_mesh_sha256": sha256(SOURCE),
        "candidate_mesh_sha256": sha256(BASE_MESH),
        "renderer_binary_sha256": EXPECTED_BENCH_SHA256,
        "renderer_source_sha256": EXPECTED_BENCH_SOURCE_SHA256,
        "wsl_build_checkout_revision": build["wsl_build_checkout_revision"],
        "workspace_revision": build["current_workspace_revision"],
        "camera_sha256": sha256(CAMERA_REFERENCE),
        "camera_rows": existing_cameras,
        "view_count": VIEW_COUNT,
        "training_views": list(TRAIN_VIEWS),
        "view_heldout_diagnostics": list(VIEW_HELDOUT),
        "selection_seed": directions_receipt["seed"],
        "bootstrap_seed": BOOTSTRAP_SEED,
        "bootstrap_samples": BOOTSTRAP_SAMPLES,
        "python": __import__("platform").python_version(),
        "packages": {name: importlib.metadata.version(name) for name in
                     ("numpy", "torch", "Pillow", "scipy")},
        "captures": {},
        "base_operator_parity": None,
        "direction_results": None,
        "decision": None,
    }
    RENDER.mkdir(parents=True, exist_ok=True)
    if RECEIPT.exists():
        previous = json.loads(RECEIPT.read_text(encoding="utf-8"))
        if previous.get("status") != "capturing":
            raise FileExistsError(f"experiment already reached a terminal state: {RECEIPT}")
        keys = ("base_protocol_sha256", "execution_amendment_sha256",
                "geometry_preflight_sha256", "direction_preflight_sha256",
                "direction_array_sha256", "source_mesh_sha256",
                "candidate_mesh_sha256", "renderer_binary_sha256",
                "renderer_source_sha256", "camera_sha256")
        if any(previous.get(key) != initial.get(key) for key in keys):
            raise ValueError("existing execution receipt is bound to different inputs")
        initial = previous
    else:
        write_json(RECEIPT, initial)

    jobs = [("source_reference", SOURCE, "reference"),
            ("base_input", BASE_MESH, "input"),
            ("base_fsr", BASE_MESH, "fsr")]
    for index in range(32):
        for sign in ("plus", "minus"):
            mesh = DATA / "variants" / f"d{index:02d}" / sign / "mesh.obj"
            jobs.extend([
                (f"d{index:02d}_{sign}_input", mesh, "input"),
                (f"d{index:02d}_{sign}_fsr", mesh, "fsr"),
            ])

    captures = dict(initial.get("captures", {}))
    for job_index, (key, mesh, mode) in enumerate(jobs, 1):
        capture = capture_job(key, mesh, mode, eye, target, existing_cameras)
        captures[key] = capture
        initial["captures"] = captures
        initial["capture_progress"] = {"completed": job_index, "total": len(jobs),
                                       "last_completed": key}
        write_json(RECEIPT, initial)
        print(f"capture {job_index}/{len(jobs)}: {key} ({mode})", flush=True)

    targets = [read_rgb(frame, (WIDTH, HEIGHT))
               for frame in captures["source_reference"]["frames"]]
    base_inputs = [read_rgb(frame, (INPUT_WIDTH, INPUT_HEIGHT))
                   for frame in captures["base_input"]["frames"]]
    base_actual = [read_rgb(frame, (WIDTH, HEIGHT))
                   for frame in captures["base_fsr"]["frames"]]
    parity = []
    for view in range(VIEW_COUNT):
        with torch.no_grad():
            cpu = fsr1_mobile(torch.from_numpy(base_inputs[view].copy())).numpy().clip(0.0, 1.0)
        difference = cpu - base_actual[view]
        rmse = float(np.sqrt(np.mean(difference * difference)))
        correlation = float(np.corrcoef(cpu.reshape(-1), base_actual[view].reshape(-1))[0, 1])
        parity.append({"view": view, "rmse": rmse, "pearson_rgb": correlation})
    parity_summary = {
        "mean_rmse": float(np.mean([row["rmse"] for row in parity])),
        "max_rmse": float(np.max([row["rmse"] for row in parity])),
        "mean_pearson_rgb": float(np.mean([row["pearson_rgb"] for row in parity])),
        "views": parity,
        "passes_gate": (float(np.mean([row["rmse"] for row in parity])) <= 0.015 and
                        float(np.max([row["rmse"] for row in parity])) <= 0.030 and
                        float(np.mean([row["pearson_rgb"] for row in parity])) >= 0.990),
    }
    initial["base_operator_parity"] = parity_summary
    if not parity_summary["passes_gate"]:
        initial["status"] = "stopped_base_operator_parity_failure"
        initial["decision"] = "close_cross_asset_derivative_transfer_before_scoring"
        write_json(RECEIPT, initial)
        print(json.dumps({"status": initial["status"], "parity": parity_summary}, indent=2))
        return

    started = time.perf_counter()
    direction_results = list(initial.get("direction_results_partial", []))
    if len(direction_results) > 32 or any(
            row.get("direction_index") != index
            for index, row in enumerate(direction_results)):
        raise ValueError("partial derivative receipt has an invalid prefix")
    for direction_index in range(len(direction_results), 32):
        row = directions_receipt["directions"][direction_index]
        epsilon = float(row["epsilon"])
        per_view = []
        for view in range(VIEW_COUNT):
            plus_input = read_rgb(captures[f"d{direction_index:02d}_plus_input"]["frames"][view],
                                  (INPUT_WIDTH, INPUT_HEIGHT))
            minus_input = read_rgb(captures[f"d{direction_index:02d}_minus_input"]["frames"][view],
                                   (INPUT_WIDTH, INPUT_HEIGHT))
            plus_output = read_rgb(captures[f"d{direction_index:02d}_plus_fsr"]["frames"][view],
                                   (WIDTH, HEIGHT))
            minus_output = read_rgb(captures[f"d{direction_index:02d}_minus_fsr"]["frames"][view],
                                    (WIDTH, HEIGHT))
            tangent = (plus_input - minus_input) / (2.0 * epsilon)
            midpoint = 0.5 * (plus_input + minus_input)
            x = torch.tensor(midpoint, dtype=torch.float32, requires_grad=True)
            target = torch.from_numpy(targets[view].copy())
            loss = torch.mean((fsr1_mobile(x) - target) ** 2)
            gradient, = torch.autograd.grad(loss, x)
            predicted = float(np.sum(gradient.detach().numpy() * tangent))
            plus_loss = float(np.mean((plus_output - targets[view]) ** 2))
            minus_loss = float(np.mean((minus_output - targets[view]) ** 2))
            actual = (plus_loss - minus_loss) / (2.0 * epsilon)
            per_view.append({"view": view, "predicted_derivative": predicted,
                             "actual_derivative": actual,
                             "plus_output_mse": plus_loss,
                             "minus_output_mse": minus_loss})
        train_pred = float(np.mean([per_view[index]["predicted_derivative"]
                                    for index in TRAIN_VIEWS]))
        train_actual = float(np.mean([per_view[index]["actual_derivative"]
                                      for index in TRAIN_VIEWS]))
        heldout_pred = float(np.mean([per_view[index]["predicted_derivative"]
                                      for index in VIEW_HELDOUT]))
        heldout_actual = float(np.mean([per_view[index]["actual_derivative"]
                                        for index in VIEW_HELDOUT]))
        direction_results.append({
            "direction_index": direction_index,
            "original_candidate_index": row["candidate_index"],
            "epsilon": epsilon,
            "minimum_normal_ratio": row["minimum_normal_ratio_after_serialization"],
            "training_predicted_derivative": train_pred,
            "training_actual_derivative": train_actual,
            "training_sign_agreement": bool(np.sign(train_pred) == np.sign(train_actual)),
            "view_heldout_predicted_derivative": heldout_pred,
            "view_heldout_actual_derivative": heldout_actual,
            "views": per_view,
        })
        initial["direction_results_partial"] = direction_results
        initial["derivative_progress"] = {"completed": direction_index + 1, "total": 32}
        write_json(RECEIPT, initial)
        print(f"derivative {direction_index + 1}/32: pred={train_pred:.6g} "
              f"actual={train_actual:.6g}", flush=True)

    train_predicted = [row["training_predicted_derivative"] for row in direction_results]
    train_actual = [row["training_actual_derivative"] for row in direction_results]
    heldout_predicted = [row["view_heldout_predicted_derivative"] for row in direction_results]
    heldout_actual = [row["view_heldout_actual_derivative"] for row in direction_results]
    train_metrics = metric_summary(train_predicted, train_actual)
    train_metrics["bootstrap_rho_95_lower"] = bootstrap_rho_lower(train_predicted, train_actual)
    train_metrics["passes_gate"] = (
        train_metrics["spearman_rho"] >= 0.50 and
        train_metrics["bootstrap_rho_95_lower"] > 0.0 and
        train_metrics["sign_agreement"] >= 0.70)
    heldout_metrics = metric_summary(heldout_predicted, heldout_actual)
    per_view_metrics = []
    for view in range(VIEW_COUNT):
        predicted = [row["views"][view]["predicted_derivative"] for row in direction_results]
        actual = [row["views"][view]["actual_derivative"] for row in direction_results]
        per_view_metrics.append({"view": view, **metric_summary(predicted, actual)})

    initial["status"] = "completed_derivative_screen"
    initial["decision"] = ("advance_to_frozen_two_asset_optimizer_feasibility_protocol"
                           if train_metrics["passes_gate"] else
                           "close_cross_asset_derivative_transfer")
    initial["direction_results"] = direction_results
    initial.pop("direction_results_partial", None)
    initial["derivative_metrics"] = {
        "training_views_0_7": train_metrics,
        "view_heldout_diagnostics_8_11": heldout_metrics,
        "per_view": per_view_metrics,
    }
    initial["elapsed_derivative_seconds"] = time.perf_counter() - started
    initial["limitations"] = [
        "one reused Poly Haven development asset; no independent asset confirmation",
        "fixed-topology single-cut perturbations with cut boundary vertices locked",
        "software Vulkan llvmpipe; no hardware GPU timing, mobile run, or quality optimizer",
        "directional-derivative fidelity is not an image-quality improvement",
    ]
    write_json(RECEIPT, initial)
    print(json.dumps({"status": initial["status"], "decision": initial["decision"],
                      "base_operator_parity": parity_summary,
                      "training_metrics": train_metrics,
                      "view_heldout_diagnostics": heldout_metrics,
                      "elapsed_derivative_seconds": initial["elapsed_derivative_seconds"]},
                     indent=2))


if __name__ == "__main__":
    main()

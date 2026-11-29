#!/usr/bin/env python3
"""Post-hoc training-only diagnostic for an update kept in the probe span."""

import hashlib
import json
import shlex
import subprocess
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from fsr1_mobile_torch import fsr1_mobile

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_PROBE_SPAN_UPDATE_DIAGNOSTIC_20261128_PROTOCOL.md"
PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_PREFLIGHT_V2.json"
BASE_PARITY = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_BASE_PARITY.json"
DERIVATIVE = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_DERIVATIVE_GATE.json"
PRIOR_TRAINING = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_TRAINING_GATE_V2.json"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_probe_span_update_diagnostic_20261128.json"
BASE_ROOT = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/base_capture_v1"
GEOMETRY = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/directions"
OUT = ROOT / "out/fsr1-probe-span-update-diagnostic-20261128"
DISTRO = "ManyMesh-Ubuntu-D"
BENCH = "/root/ManyMesh-build/samples/mm_bench"
BENCH_SHA = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"
TRAIN_VIEWS = tuple(range(8))
VIEW_COUNT = 12
INPUT_SIZE, OUTPUT_SIZE = (320, 180), (640, 360)
MULTIPLIERS = (1.0, 0.5, 0.25, 0.125)
STEP_CAP_OVER_RADIUS, TOTAL_CAP_OVER_RADIUS, NORMAL_FLOOR = 0.002, 0.012, 0.20


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path, obj):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    tmp.replace(path)


def read_obj(path):
    points, faces = [], []
    with Path(path).open("r", encoding="utf-8") as stream:
        for line in stream:
            fields = line.split()
            if fields and fields[0] == "v":
                points.append([float(v) for v in fields[1:4]])
            elif fields and fields[0] == "f":
                face = [int(v.split("/", 1)[0]) - 1 for v in fields[1:]]
                if len(face) != 3:
                    raise ValueError(f"non-triangle in {path}")
                faces.append(face)
    return np.asarray(points, dtype=np.float64), np.asarray(faces, dtype=np.int64)


def save_obj(path, points, faces):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for p in points:
            stream.write("v %.9g %.9g %.9g\n" % tuple(p))
        for tri in faces:
            stream.write("f %d %d %d\n" % tuple((tri + 1).tolist()))


def read_rgb(path, size):
    with Image.open(path) as image:
        image = image.convert("RGB")
        if image.size != size:
            raise ValueError(f"image size mismatch: {image.size} != {size}: {path}")
        return np.asarray(image, dtype=np.float32) / 255.0


def camera_rows(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            rows.append(" ".join(fields[:8]))
    return rows


def wsl_path(path):
    return "/mnt/e/ManyMesh/" + Path(path).resolve().relative_to(ROOT).as_posix()


def min_normal_ratio(base, moved, faces):
    n0 = np.cross(base[faces[:, 1]] - base[faces[:, 0]],
                  base[faces[:, 2]] - base[faces[:, 0]])
    n1 = np.cross(moved[faces[:, 1]] - moved[faces[:, 0]],
                  moved[faces[:, 2]] - moved[faces[:, 0]])
    den = np.linalg.norm(n0, axis=1) * np.linalg.norm(n1, axis=1)
    return float(np.min(np.einsum("ij,ij->i", n0, n1) / np.maximum(den, 1e-30)))


def audit_candidate(base, candidate, faces, locked, radius):
    if candidate.shape != base.shape or not np.isfinite(candidate).all():
        raise ValueError("invalid candidate positions")
    if not np.array_equal(candidate[locked], base[locked]):
        raise ValueError("locked vertex moved")
    if len(np.unique(np.sort(faces, axis=1), axis=0)) != len(faces):
        raise ValueError("duplicate faces in fixed topology")
    displacement = np.linalg.norm(candidate - base, axis=1)
    maximum = float(displacement.max())
    if maximum > STEP_CAP_OVER_RADIUS * radius * (1 + 1e-8):
        raise ValueError("per-step displacement cap exceeded")
    if maximum > TOTAL_CAP_OVER_RADIUS * radius * (1 + 1e-8):
        raise ValueError("total displacement cap exceeded")
    ratio = min_normal_ratio(base, candidate, faces)
    if ratio < NORMAL_FLOOR:
        raise ValueError(f"normal floor failed: {ratio}")
    return {"face_count": int(len(faces)), "vertex_count": int(len(base)),
            "locked_vertices": int(locked.sum()), "max_displacement": maximum,
            "max_displacement_over_radius": maximum / radius,
            "minimum_oriented_normal_ratio": ratio, "topology_pass": True}


def cpu_training_loss(input_frames, targets):
    values = []
    for path, target in zip(input_frames, targets):
        source = torch.from_numpy(read_rgb(path, INPUT_SIZE).copy())
        with torch.no_grad():
            output = fsr1_mobile(source).numpy().clip(0.0, 1.0)
        values.append(float(np.mean((output - target) ** 2)))
    return float(np.mean(values)), values


def capture_input(name, mesh, expected_rows, receipt):
    out = OUT / "captures" / name
    local = out / "capture.json"
    mesh_hash = sha(mesh)
    if local.is_file():
        saved = json.loads(local.read_text(encoding="utf-8"))
        if saved.get("mesh_sha256") != mesh_hash or camera_rows(saved["camera_file"]) != expected_rows:
            raise ValueError(f"resume capture mismatch: {name}")
        for path, digest in zip(saved["frames"], saved["frame_sha256"]):
            if sha(path) != digest:
                raise ValueError(f"resume frame hash mismatch: {path}")
        receipt["captures"][name] = saved
        write_json(RECEIPT, receipt)
        return saved
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"partial capture without receipt: {out}")
    out.mkdir(parents=True, exist_ok=True)
    camera_file = out / "cameras.txt"
    fields = expected_rows[0].split()
    eye = [float(value) for value in fields[1:4]]
    target = [float(value) for value in fields[4:7]]
    args = [BENCH, "--headless", "--api=vulkan", "--window-size", "320x180",
            "--fixed-timestep", "0.0166667", "--out", wsl_path(out / "frame.png"),
            "--eye", ",".join(f"{value:.9g}" for value in eye),
            "--target", ",".join(f"{value:.9g}" for value in target),
            "--warmup", "0", "--measure", "1", "--views", str(VIEW_COUNT),
            "--camera-out", wsl_path(camera_file), "--no-shadows", "--msaa", "4",
            "--postprocess-only", wsl_path(mesh)]
    command = "cd /root/ManyMesh && exec " + shlex.join(args)
    started = time.perf_counter()
    run = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "/bin/bash", "-lc", command],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    (out / "command.log").write_text(command + "\n\n" + (run.stdout or "") + (run.stderr or ""),
                                     encoding="utf-8", newline="\n")
    if run.returncode:
        raise RuntimeError(f"renderer failed for {name}: {run.returncode}")
    if camera_rows(camera_file) != expected_rows:
        raise ValueError(f"camera rows mismatch: {name}")
    frames = [out / f"frame_v{i:02d}.png" for i in range(VIEW_COUNT)]
    if any(not frame.is_file() for frame in frames):
        raise FileNotFoundError(f"incomplete 12-view capture: {name}")
    saved = {"name": name, "mode": "input", "mesh": mesh.relative_to(ROOT).as_posix(),
             "mesh_sha256": mesh_hash, "command_sha256": hashlib.sha256(command.encode()).hexdigest(),
             "return_code": run.returncode, "elapsed_seconds": time.perf_counter() - started,
             "camera_file": str(camera_file), "camera_sha256": sha(camera_file),
             "frames": [str(frame) for frame in frames],
             "frame_sha256": [sha(frame) for frame in frames]}
    write_json(out / "capture.json", saved)
    receipt["captures"][name] = saved
    write_json(RECEIPT, receipt)
    return saved


def main():
    torch.set_num_threads(2)
    if RECEIPT.exists() or (OUT.exists() and any(OUT.iterdir())):
        raise FileExistsError("refusing to overwrite diagnostic artifacts")
    preflight = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    parity = json.loads(BASE_PARITY.read_text(encoding="utf-8"))
    derivative = json.loads(DERIVATIVE.read_text(encoding="utf-8"))
    prior = json.loads(PRIOR_TRAINING.read_text(encoding="utf-8"))
    if preflight.get("status") != "geometry_preflight_pass" or parity.get("status") != "base_parity_pass":
        raise ValueError("geometry or base parity prerequisite failed")
    if derivative.get("status") != "derivative_gate_pass" or prior.get("status") != "training_gate_fail":
        raise ValueError("frozen prerequisites do not match this diagnostic")
    if any(r.get("protocol_sha256") != sha(ROOT / "tools/mmtrain/FILAMENT_FSR1_TWO_ASSET_OPTIMIZER_FEASIBILITY_20261128_PROTOCOL.md")
           for r in (preflight, parity, derivative, prior)):
        raise ValueError("prerequisite protocol hash mismatch")
    if prior.get("derivative_receipt_sha256") != sha(DERIVATIVE):
        raise ValueError("training receipt does not bind derivative gate")
    live_hash = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "sha256sum", BENCH],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, timeout=30).stdout.split()[0]
    if live_hash != BENCH_SHA:
        raise ValueError("live renderer differs from frozen binary")
    protocol_hash = sha(PROTOCOL)
    runner_hash = sha(Path(__file__))
    receipt = {"schema": 1, "status": "probe_span_diagnostic_running",
               "protocol_sha256": protocol_hash, "runner_sha256": runner_hash,
               "preflight_sha256": sha(PREFLIGHT), "base_parity_sha256": sha(BASE_PARITY),
               "derivative_sha256": sha(DERIVATIVE), "prior_training_gate_sha256": sha(PRIOR_TRAINING),
               "renderer_binary_sha256": live_hash, "training_views_used": list(TRAIN_VIEWS),
               "candidate_metric_views": list(TRAIN_VIEWS), "nontraining_views_used_for_metrics": [],
               "update": "step = -mean(predicted_derivative_i * frozen_direction_i)",
               "multipliers": list(MULTIPLIERS), "step_cap_over_radius": STEP_CAP_OVER_RADIUS,
               "total_cap_over_radius": TOTAL_CAP_OVER_RADIUS, "normal_floor": NORMAL_FLOOR,
               "captures": {}, "arms": {}, "candidate_quality_scored": False,
               "post_hoc_same_probe_and_training_data": True}
    write_json(RECEIPT, receipt)
    OUT.mkdir(parents=True, exist_ok=False)
    base_targets, camera_by_asset = {}, {}
    for asset in ("thingi84736", "crystalline_iceplant"):
        ref = BASE_ROOT / f"{asset}_source_reference"
        base_targets[asset] = [read_rgb(ref / f"frame_v{view:02d}.png", OUTPUT_SIZE) for view in TRAIN_VIEWS]
        camera_by_asset[asset] = camera_rows(ref / "cameras.txt")

    for arm in preflight["arms"]:
        key, asset = arm["key"], arm["asset"]
        frozen = np.load(GEOMETRY / key / "frozen_directions.npz", allow_pickle=False)
        base = frozen["base_positions"].astype(np.float64)
        faces = frozen["faces"].astype(np.int64)
        locked = frozen["locked_mask"].astype(bool)
        directions = frozen["directions"].astype(np.float64)
        rows = derivative["arm_results"][key]["directions"]
        if len(directions) != 32 or len(rows) != 32:
            raise ValueError(f"direction count mismatch: {key}")
        slopes = np.asarray([row["training_predicted_derivative"] for row in rows], dtype=np.float64)
        q = np.mean(slopes[:, None, None] * directions, axis=0)
        step = -q
        step[locked] = 0.0
        maximum = float(np.linalg.norm(step, axis=1).max())
        if not np.isfinite(maximum) or maximum <= 0:
            raise ValueError(f"empty probe-span update: {key}")
        radius = float(arm["source_radius"])
        step *= min(1.0, STEP_CAP_OVER_RADIUS * radius / maximum)

        base_input = BASE_ROOT / f"{key}_input"
        baseline, baseline_views = cpu_training_loss(
            [base_input / f"frame_v{view:02d}.png" for view in TRAIN_VIEWS], base_targets[asset])
        arm_result = {"base_training_mse": baseline, "base_training_mse_per_view": baseline_views,
                      "proposal_max_displacement_over_radius": float(np.linalg.norm(step, axis=1).max() / radius),
                      "accepted": None, "trials": []}
        receipt["arms"][key] = arm_result
        for multiplier in MULTIPLIERS:
            name = f"{key}_m{multiplier:g}"
            candidate = np.asarray([[float(f"{value:.9g}") for value in row]
                                    for row in base + multiplier * step], dtype=np.float64)
            try:
                geometry = audit_candidate(base, candidate, faces, locked, radius)
            except ValueError as error:
                arm_result["trials"].append({"multiplier": multiplier, "eligible": False,
                                             "rejection_reason": str(error)})
                write_json(RECEIPT, receipt)
                continue
            candidate_path = OUT / "candidate_geometry" / f"{name}.obj"
            save_obj(candidate_path, candidate, faces)
            serialized, serialized_faces = read_obj(candidate_path)
            if not np.array_equal(serialized_faces, faces) or not np.array_equal(serialized[locked], base[locked]):
                raise ValueError(f"serialized geometry invariant failed: {name}")
            geometry = audit_candidate(base, serialized, faces, locked, radius)
            capture = capture_input(name, candidate_path, camera_by_asset[asset], receipt)
            loss, per_view = cpu_training_loss(
                [Path(capture["frames"][view]) for view in TRAIN_VIEWS], base_targets[asset])
            accepted = loss < baseline
            trial = {"multiplier": multiplier, "eligible": True, "training_mse": loss,
                     "training_mse_per_view": per_view, "strict_descent": accepted,
                     "geometry": geometry, "candidate_mesh": candidate_path.relative_to(ROOT).as_posix(),
                     "candidate_sha256": sha(candidate_path), "capture_elapsed_seconds": capture["elapsed_seconds"]}
            arm_result["trials"].append(trial)
            write_json(RECEIPT, receipt)
            print(f"{key} x{multiplier:g}: mse={loss:.9g} base={baseline:.9g} descent={accepted}", flush=True)
            if accepted:
                arm_result["accepted"] = {"multiplier": multiplier, "training_mse": loss,
                                           "improvement": baseline - loss, "geometry": geometry,
                                           "candidate_mesh": trial["candidate_mesh"],
                                           "candidate_sha256": trial["candidate_sha256"]}
                write_json(RECEIPT, receipt)
                break

    all_pass = len(receipt["arms"]) == len(preflight["arms"]) and all(
        value["accepted"] is not None for value in receipt["arms"].values())
    receipt["status"] = "probe_span_gate_pass" if all_pass else "probe_span_gate_fail"
    receipt["decision"] = "freeze_independent_probe_gate" if all_pass else "close_probe_span_update_on_this_diagnostic"
    receipt["limitations"] = [
        "post-hoc method diagnostic reusing the prior 32 direction probes and training views",
        "only CPU FSR1 training MSE on views 0 to 7 used for selection",
        "candidate outputs on views 8 to 11 were not opened or scored",
        "no PSNR, SSIM, FLIP, fresh-camera quality, asset-held-out, hardware-GPU, or mobile result",
    ]
    write_json(RECEIPT, receipt)
    print(json.dumps({"status": receipt["status"], "decision": receipt["decision"],
                      "arms": {key: {"accepted": item["accepted"] is not None,
                                    "baseline_mse": item["base_training_mse"],
                                    "new_mse": item["accepted"]["training_mse"] if item["accepted"] else None,
                                    "multiplier": item["accepted"]["multiplier"] if item["accepted"] else None}
                               for key, item in receipt["arms"].items()}}, indent=2))


if __name__ == "__main__":
    main()

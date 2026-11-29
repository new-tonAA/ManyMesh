#!/usr/bin/env python3
"""Run the frozen all-arm training-only FSR1 optimizer feasibility gate."""

import hashlib
import json
import math
import shlex
import subprocess
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from scipy.sparse import coo_matrix, diags, eye

from fsr1_mobile_torch import fsr1_mobile


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_TWO_ASSET_OPTIMIZER_FEASIBILITY_20261128_PROTOCOL.md"
PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_PREFLIGHT_V2.json"
BASE_PARITY = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_BASE_PARITY.json"
DERIVATIVE = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_DERIVATIVE_GATE.json"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_TRAINING_GATE_V2.json"
BASE_ROOT = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/base_capture_v1"
GEOMETRY = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/directions"
DERIV_CAPTURE_ROOT = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/direction_capture_v1"
OUT = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/training_optimizer_v2"
DISTRO = "ManyMesh-Ubuntu-D"
BENCH = "/root/ManyMesh-build/samples/mm_bench"
BENCH_SHA = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"
BENCH_SOURCE_SHA = "6089a1857b26e58fa331c73fc90166675e6da3fcb70a4964d60b8e572f980362"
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
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(path)


def camera_rows(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            rows.append(" ".join(fields[:8]))
    return rows


def read_obj(path):
    points, faces = [], []
    with Path(path).open("r", encoding="utf-8", errors="strict") as stream:
        for line in stream:
            fields = line.split()
            if fields and fields[0] == "v":
                points.append([float(v) for v in fields[1:4]])
            elif fields and fields[0] == "f":
                face = [int(v.split("/", 1)[0]) - 1 for v in fields[1:]]
                if len(face) != 3:
                    raise ValueError(f"non-triangle in {path}")
                faces.append(face)
    return np.asarray(points, np.float64), np.asarray(faces, np.int64)


def save_obj(path, points, faces):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for p in points:
            stream.write("v %.9g %.9g %.9g\n" % tuple(p))
        for tri in faces:
            stream.write("f %d %d %d\n" % tuple((tri + 1).tolist()))


def read_rgb(path, size):
    with Image.open(path) as im:
        im = im.convert("RGB")
        if im.size != size:
            raise ValueError(f"image size mismatch: {im.size} != {size}: {path}")
        return np.asarray(im, dtype=np.float32) / 255.0


def wsl_path(path):
    return "/mnt/e/ManyMesh/" + Path(path).resolve().relative_to(ROOT).as_posix()


def min_normal_ratio(base, moved, faces):
    n0 = np.cross(base[faces[:, 1]] - base[faces[:, 0]], base[faces[:, 2]] - base[faces[:, 0]])
    n1 = np.cross(moved[faces[:, 1]] - moved[faces[:, 0]], moved[faces[:, 2]] - moved[faces[:, 0]])
    denom = np.linalg.norm(n0, axis=1) * np.linalg.norm(n1, axis=1)
    return float(np.min(np.einsum("ij,ij->i", n0, n1) / np.maximum(denom, 1e-30)))


def edge_set(faces):
    edges = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]), axis=0)
    unique, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    return unique[counts == 1]


def graph_operator(n, faces):
    edges = np.unique(np.sort(np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]), axis=0), axis=1), axis=0)
    src = np.concatenate((edges[:, 0], edges[:, 1]))
    dst = np.concatenate((edges[:, 1], edges[:, 0]))
    adj = coo_matrix((np.ones(len(src)), (src, dst)), shape=(n, n)).tocsc()
    degree = np.asarray(adj.sum(axis=1)).ravel()
    return eye(n, format="csc") + 4.0 * (diags(degree, format="csc") - adj)


def audit_candidate(base, candidate, faces, locked, source_radius):
    if candidate.shape != base.shape or not np.isfinite(candidate).all():
        raise ValueError("invalid candidate vertex array")
    if not np.array_equal(candidate[locked], base[locked]):
        raise ValueError("locked vertex moved")
    if len(np.unique(np.sort(faces, axis=1), axis=0)) != len(faces):
        raise ValueError("duplicate faces in frozen topology")
    displacement = np.linalg.norm(candidate - base, axis=1)
    maximum = float(displacement.max())
    if maximum > STEP_CAP_OVER_RADIUS * source_radius * (1.0 + 1e-8):
        raise ValueError("per-update displacement cap exceeded")
    if maximum > TOTAL_CAP_OVER_RADIUS * source_radius * (1.0 + 1e-8):
        raise ValueError("total displacement cap exceeded")
    ratio = min_normal_ratio(base, candidate, faces)
    if ratio < NORMAL_FLOOR:
        raise ValueError(f"normal floor failed: {ratio}")
    return {"face_count": int(len(faces)), "vertex_count": int(len(base)),
            "locked_vertices": int(locked.sum()), "max_displacement": maximum,
            "max_displacement_over_radius": maximum / source_radius,
            "minimum_oriented_normal_ratio": ratio, "topology_pass": True}


def cpu_training_loss(input_frames, targets):
    losses = []
    for path, target in zip(input_frames, targets):
        source = torch.from_numpy(read_rgb(path, INPUT_SIZE).copy())
        with torch.no_grad():
            output = fsr1_mobile(source).numpy().clip(0.0, 1.0)
        losses.append(float(np.mean((output - target) ** 2)))
    return float(np.mean(losses)), losses


def capture_input(name, mesh, expected_rows, receipt):
    out = OUT / "captures" / name
    local = out / "capture.json"
    mesh_hash = sha(mesh)
    if local.is_file():
        saved = json.loads(local.read_text(encoding="utf-8"))
        if saved.get("mesh_sha256") != mesh_hash or camera_rows(saved["camera_file"]) != expected_rows:
            raise ValueError(f"resume capture mismatch: {name}")
        for path, h in zip(saved["frames"], saved["frame_sha256"]):
            if sha(path) != h:
                raise ValueError(f"resume frame hash mismatch: {path}")
        receipt["captures"][name] = saved
        write_json(RECEIPT, receipt)
        return saved
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"partial capture without receipt: {out}")
    out.mkdir(parents=True, exist_ok=True)
    eye = [float(x) for x in expected_rows[0].split()[1:4]]
    target = [float(x) for x in expected_rows[0].split()[4:7]]
    camera_file = out / "cameras.txt"
    args = [BENCH, "--headless", "--api=vulkan", "--window-size", "320x180",
            "--fixed-timestep", "0.0166667", "--out", wsl_path(out / "frame.png"),
            "--eye", ",".join(f"{x:.9g}" for x in eye), "--target", ",".join(f"{x:.9g}" for x in target),
            "--warmup", "0", "--measure", "1", "--views", str(VIEW_COUNT),
            "--camera-out", wsl_path(camera_file), "--no-shadows", "--msaa", "4",
            "--postprocess-only", wsl_path(mesh)]
    command = "cd /root/ManyMesh && exec " + shlex.join(args)
    start = time.perf_counter()
    result = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "/bin/bash", "-lc", command],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    (out / "command.log").write_text(command + "\n\n" + (result.stdout or ""), encoding="utf-8", newline="\n")
    if result.returncode:
        raise RuntimeError(f"mm_bench input capture failed for {name}: {result.returncode}")
    if camera_rows(camera_file) != expected_rows:
        raise ValueError(f"camera rows mismatch for update capture {name}")
    frames = [out / f"frame_v{i:02d}.png" for i in range(VIEW_COUNT)]
    if any(not p.is_file() for p in frames):
        raise FileNotFoundError(f"incomplete frame set for {name}")
    saved = {
        "name": name, "mode": "input", "mesh": mesh.relative_to(ROOT).as_posix(),
        "mesh_sha256": mesh_hash, "command_sha256": hashlib.sha256(command.encode()).hexdigest(),
        "return_code": result.returncode, "elapsed_seconds": time.perf_counter() - start,
        "camera_file": str(camera_file), "camera_sha256": sha(camera_file),
        "frames": [str(p) for p in frames], "frame_sha256": [sha(p) for p in frames],
    }
    write_json(local, saved)
    receipt["captures"][name] = saved
    write_json(RECEIPT, receipt)
    return saved


def main():
    torch.set_num_threads(2)
    preflight = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    base_gate = json.loads(BASE_PARITY.read_text(encoding="utf-8"))
    derivative = json.loads(DERIVATIVE.read_text(encoding="utf-8"))
    if preflight.get("status") != "geometry_preflight_pass" or base_gate.get("status") != "base_parity_pass":
        raise ValueError("geometry or CPU/Filament base parity gate failed")
    if derivative.get("status") != "derivative_gate_pass":
        raise ValueError("five-arm derivative gate did not pass")
    protocol_hash = sha(PROTOCOL)
    if any(r.get("protocol_sha256") != protocol_hash for r in (preflight, base_gate, derivative)):
        raise ValueError("prerequisite receipt protocol hash mismatch")
    if (derivative.get("preflight_receipt_sha256") != sha(PREFLIGHT) or
            derivative.get("base_parity_receipt_sha256") != sha(BASE_PARITY)):
        raise ValueError("prerequisite receipts do not bind to current geometry/base results")
    if preflight.get("runner_sha256") != sha(ROOT / "tools/mmtrain/preflight_fsr1_two_asset_optimizer_feasibility.py"):
        raise ValueError("geometry preflight runner changed after its receipt")
    if base_gate.get("runner_sha256") != sha(ROOT / "tools/mmtrain/capture_fsr1_two_asset_base_parity.py"):
        raise ValueError("base parity runner changed after its receipt")
    if derivative.get("runner_sha256") != sha(ROOT / "tools/mmtrain/capture_fsr1_two_asset_direction_gate.py"):
        raise ValueError("direction capture runner changed after its receipt")
    live_hash = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "sha256sum", BENCH],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, timeout=30).stdout.split()[0]
    if live_hash != BENCH_SHA or derivative.get("renderer_binary_sha256") != BENCH_SHA:
        raise ValueError("live renderer differs from frozen binary")
    runner_hash = sha(Path(__file__))
    if RECEIPT.exists():
        receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
        if receipt.get("status") in ("training_gate_pass", "training_gate_fail"):
            raise FileExistsError(f"completed receipt exists: {RECEIPT}")
        if any(receipt.get(k) != v for k, v in {
            "protocol_sha256": protocol_hash,
            "preflight_receipt_sha256": sha(PREFLIGHT),
            "base_parity_receipt_sha256": sha(BASE_PARITY),
            "derivative_receipt_sha256": sha(DERIVATIVE),
            "runner_sha256": runner_hash,
        }.items()):
            raise ValueError("partial optimizer receipt inputs changed")
    else:
        receipt = {
            "schema": 1, "status": "training_optimizer_running", "protocol_sha256": protocol_hash,
            "preflight_receipt_sha256": sha(PREFLIGHT), "base_parity_receipt_sha256": sha(BASE_PARITY),
            "derivative_receipt_sha256": sha(DERIVATIVE), "runner_sha256": runner_hash,
            "renderer_binary_sha256": live_hash, "training_views": list(TRAIN_VIEWS),
            "multipliers": list(MULTIPLIERS), "step_cap_over_radius": STEP_CAP_OVER_RADIUS,
            "total_cap_over_radius": TOTAL_CAP_OVER_RADIUS, "normal_floor": NORMAL_FLOOR,
            "captures": {}, "arms": {}, "candidate_outputs_scored": False,
            "nontraining_views_used_for_metrics": [], "decision": None,
        }
        write_json(RECEIPT, receipt)
    OUT.mkdir(parents=True, exist_ok=True)

    base_targets = {}
    cameras_by_asset = {}
    for asset in ("thingi84736", "crystalline_iceplant"):
        arm = next(a for a in preflight["arms"] if a["asset"] == asset)
        ref_dir = BASE_ROOT / f"{asset}_source_reference"
        base_targets[asset] = [read_rgb(ref_dir / f"frame_v{view:02d}.png", OUTPUT_SIZE) for view in TRAIN_VIEWS]
        cameras_by_asset[asset] = camera_rows(ref_dir / "cameras.txt")

    for arm in preflight["arms"]:
        key = arm["key"]
        frozen_path = GEOMETRY / key / "frozen_directions.npz"
        frozen = np.load(frozen_path, allow_pickle=False)
        base = frozen["base_positions"].astype(np.float64)
        faces = frozen["faces"].astype(np.int64)
        locked = frozen["locked_mask"].astype(bool)
        directions = frozen["directions"].astype(np.float64)
        deriv_rows = derivative["arm_results"][key]["directions"]
        if len(directions) != 32 or len(deriv_rows) != 32:
            raise ValueError(f"direction/derivative mismatch in {key}")
        radius = float(arm["source_radius"])
        A = graph_operator(len(base), faces)
        slopes = np.asarray([r["training_predicted_derivative"] for r in deriv_rows], dtype=np.float64)
        q = np.mean(slopes[:, None, None] * directions, axis=0)
        step = -(A @ q)
        step[locked] = 0.0
        max_step = float(np.linalg.norm(step, axis=1).max())
        if not math.isfinite(max_step) or max_step <= 0:
            raise ValueError(f"empty secant update for {key}")
        step *= min(1.0, STEP_CAP_OVER_RADIUS * radius / max_step)

        base_key = f"{key}_input"
        base_input_dir = BASE_ROOT / base_key
        baseline_loss, baseline_per_view = cpu_training_loss(
            [base_input_dir / f"frame_v{view:02d}.png" for view in TRAIN_VIEWS],
            base_targets[arm["asset"]])
        arm_result = receipt["arms"].setdefault(key, {
            "base_training_loss": baseline_loss,
            "base_training_loss_per_view": baseline_per_view,
            "step_max_over_radius": float(np.linalg.norm(step, axis=1).max() / radius),
            "accepted": None, "trials": [],
        })
        if arm_result.get("accepted") is not None:
            continue
        for multiplier in MULTIPLIERS:
            trial_name = f"{key}_m{multiplier:g}"
            existing = next((t for t in arm_result["trials"] if t["multiplier"] == multiplier), None)
            if existing is not None:
                if existing.get("eligible") and existing.get("training_loss", math.inf) < baseline_loss:
                    arm_result["accepted"] = {"multiplier": multiplier,
                                               "training_loss": existing["training_loss"],
                                               "improvement": baseline_loss - existing["training_loss"],
                                               "geometry": existing["geometry"],
                                               "candidate_mesh": existing["candidate_mesh"],
                                               "candidate_sha256": existing["candidate_sha256"]}
                    break
                continue
            candidate = base + multiplier * step
            candidate = np.asarray([[float(f"{x:.9g}") for x in row] for row in candidate], dtype=np.float64)
            try:
                geom_info = audit_candidate(base, candidate, faces, locked, radius)
            except ValueError as error:
                trial = {"multiplier": multiplier, "eligible": False, "rejection_reason": str(error)}
                arm_result["trials"].append(trial)
                write_json(RECEIPT, receipt)
                continue
            candidate_path = OUT / "candidate_geometry" / f"{trial_name}.obj"
            save_obj(candidate_path, candidate, faces)
            serialized, serialized_faces = read_obj(candidate_path)
            if not np.array_equal(serialized_faces, faces) or not np.array_equal(serialized[locked], base[locked]):
                raise ValueError(f"serialized candidate violated topology or lock: {trial_name}")
            geom_info = audit_candidate(base, serialized, faces, locked, radius)
            training_capture = capture_input(trial_name, candidate_path, cameras_by_asset[arm["asset"]], receipt)
            loss_value, per_view = cpu_training_loss(
                [Path(training_capture["frames"][view]) for view in TRAIN_VIEWS],
                base_targets[arm["asset"]])
            trial = {
                "multiplier": multiplier, "eligible": True, "training_loss": loss_value,
                "training_loss_per_view": per_view, "strict_descent": loss_value < baseline_loss,
                "geometry": geom_info, "candidate_mesh": candidate_path.relative_to(ROOT).as_posix(),
                "candidate_sha256": sha(candidate_path), "capture_elapsed_seconds": training_capture["elapsed_seconds"],
            }
            arm_result["trials"].append(trial)
            if trial["strict_descent"]:
                arm_result["accepted"] = {
                    "multiplier": multiplier, "training_loss": loss_value,
                    "improvement": baseline_loss - loss_value, "geometry": geom_info,
                    "candidate_mesh": trial["candidate_mesh"], "candidate_sha256": trial["candidate_sha256"],
                }
            write_json(RECEIPT, receipt)
            print(f"training trial {key} x{multiplier:g}: loss={loss_value:.9g} "
                  f"baseline={baseline_loss:.9g} accepted={arm_result['accepted'] is not None}", flush=True)
            if arm_result["accepted"] is not None:
                break

    accepted = {key: value.get("accepted") is not None for key, value in receipt["arms"].items()}
    all_arms_present = len(receipt["arms"]) == len(preflight["arms"])
    all_pass = all_arms_present and all(accepted.values())
    receipt["status"] = "training_gate_pass" if all_pass else "training_gate_fail"
    receipt["decision"] = "advance_to_fresh_camera_quality_protocol" if all_pass else "stop_before_quality_scoring"
    receipt["candidate_outputs_scored"] = False
    receipt["limitations"] = [
        "only CPU FSR1 training loss on views 0 to 7 was used for step selection",
        "views 8 to 11 were not read for candidate metrics",
        "no PSNR/SSIM/FLIP, held-out quality, hardware GPU, or mobile comparison was run",
        "both assets are reused development assets; this is not independent confirmation",
    ]
    write_json(RECEIPT, receipt)
    print(json.dumps({"status": receipt["status"], "decision": receipt["decision"],
                      "arms": {key: {"accepted": val.get("accepted") is not None,
                                    "baseline_loss": val["base_training_loss"],
                                    "new_loss": val["accepted"]["training_loss"] if val.get("accepted") else None,
                                    "multiplier": val["accepted"]["multiplier"] if val.get("accepted") else None}
                               for key, val in receipt["arms"].items()}}, indent=2))


if __name__ == "__main__":
    main()

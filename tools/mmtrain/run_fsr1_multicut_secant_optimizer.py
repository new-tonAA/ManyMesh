#!/usr/bin/env python3
"""Capture frozen multi-cut FSR1 probes and evaluate training-view derivatives."""

import hashlib
import json
import math
import shlex
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from fsr1_mobile_torch import fsr1_mobile

PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_PREFLIGHT_FROZEN_V3.json"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_PROTOCOL.md"
GEOMETRY = ROOT / "out/fsr1-multicut-secant-optimizer-20261128-frozen-preflight-v3"
DATA = ROOT / "out/fsr1-multicut-secant-optimizer-20261128-image-probes"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json"
BENCH = "/root/ManyMesh-build/samples/mm_bench"
BENCH_SHA256 = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"
DISTRO = "ManyMesh-Ubuntu-D"
VIEW_COUNT, TRAIN_VIEWS, DIRECTION_COUNT = 12, 8, 32
BOOTSTRAP_SEED, BOOTSTRAP_SAMPLES = 20261202, 2000


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def windows_to_wsl(path):
    path = Path(path).resolve()
    relative = path.relative_to(ROOT).as_posix()
    return "/mnt/e/ManyMesh/" + relative


def camera_rows(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            rows.append(" ".join(fields[:8]))
    return rows


def read_rgb(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0


def read_obj(path):
    positions, faces = [], []
    with Path(path).open("r", encoding="utf-8") as stream:
        for line in stream:
            fields = line.split()
            if fields and fields[0] == "v":
                positions.append([float(v) for v in fields[1:4]])
            elif fields and fields[0] == "f":
                face = [int(v.split("/", 1)[0]) - 1 for v in fields[1:]]
                if len(face) != 3:
                    raise ValueError(f"non-triangle in {path}")
                faces.append(face)
    return np.asarray(positions, np.float64), np.asarray(faces, np.int64)


def save_obj(path, positions, faces):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for point in positions:
            stream.write("v %.9g %.9g %.9g\n" % tuple(point))
        for face in faces:
            stream.write("f %d %d %d\n" % tuple(int(v) + 1 for v in face))


def face_normals(points, faces):
    tri = points[faces]
    return np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])


def min_normal_ratio(base, moved, faces):
    n0, n1 = face_normals(base, faces), face_normals(moved, faces)
    denom = np.linalg.norm(n0, axis=1) * np.linalg.norm(n1, axis=1)
    return float(np.min(np.einsum("ij,ij->i", n0, n1) / np.maximum(denom, 1e-30)))


def run_capture(mesh, output_dir, mode, expected_cameras=None):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=False)
    camera_file = output_dir / "cameras.txt"
    size = "320x180" if mode == "input" else "640x360"
    command = [BENCH, "--headless", "--api=vulkan", "--window-size", size,
               "--fixed-timestep", "0.0166667", "--out", windows_to_wsl(output_dir / "frame.png"),
               "--eye", "1.35839859,0.933899032,3.05639683", "--target", "0,0,0",
               "--warmup", "0", "--measure", "1", "--views", str(VIEW_COUNT),
               "--camera-out", windows_to_wsl(camera_file), "--no-shadows", "--msaa", "4"]
    if mode == "input":
        command.append("--postprocess-only")
    elif mode == "fsr":
        command.append("--fsr-upscale")
    elif mode != "reference":
        raise ValueError(f"unknown render mode: {mode}")
    command.append(windows_to_wsl(mesh))
    shell_command = "cd /root/ManyMesh && exec " + shlex.join(command)
    started = time.perf_counter()
    completed = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "/bin/bash", "-lc", shell_command],
        cwd=ROOT, capture_output=True, text=True, timeout=300)
    elapsed = time.perf_counter() - started
    (output_dir / "command.log").write_text(
        shell_command + "\n\n" + completed.stdout + completed.stderr,
        encoding="utf-8", newline="\n")
    if completed.returncode:
        raise RuntimeError(f"mm_bench failed ({completed.returncode}): {output_dir / 'command.log'}")
    actual = camera_rows(camera_file)
    if len(actual) != VIEW_COUNT:
        raise ValueError(f"expected {VIEW_COUNT} camera poses, got {len(actual)} in {camera_file}")
    if expected_cameras is not None and actual != expected_cameras:
        raise ValueError(f"camera pose mismatch in {output_dir}")
    frames = [output_dir / f"frame_v{i:02d}.png" for i in range(VIEW_COUNT)]
    for frame in frames:
        if not frame.is_file():
            raise FileNotFoundError(frame)
    return {"elapsed_seconds": elapsed, "camera_sha256": sha(camera_file),
            "command_sha256": hashlib.sha256(shell_command.encode()).hexdigest(),
            "frames": [str(p.relative_to(ROOT)) for p in frames],
            "frame_sha256": [sha(p) for p in frames]}


def bootstrap_lower(predicted, measured):
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    predicted, measured = np.asarray(predicted), np.asarray(measured)
    values = np.empty(BOOTSTRAP_SAMPLES, dtype=np.float64)
    for index in range(BOOTSTRAP_SAMPLES):
        sample = rng.integers(0, len(predicted), size=len(predicted))
        values[index] = spearmanr(predicted[sample], measured[sample]).statistic
    values = values[np.isfinite(values)]
    return float(np.quantile(values, 0.025)) if len(values) else float("nan")


def derivative_pair(plus_input, minus_input, plus_fsr, minus_fsr, target, epsilon):
    plus_in = read_rgb(plus_input)
    minus_in = read_rgb(minus_input)
    midpoint = torch.from_numpy((0.5 * (plus_in + minus_in)).copy()).requires_grad_(True)
    tangent = (plus_in - minus_in) / (2.0 * epsilon)
    target_t = torch.from_numpy(target.copy())
    loss = torch.mean((fsr1_mobile(midpoint) - target_t) ** 2)
    gradient, = torch.autograd.grad(loss, midpoint)
    predicted = float(np.sum(gradient.detach().numpy() * tangent))
    plus_loss = float(np.mean((read_rgb(plus_fsr) - target) ** 2))
    minus_loss = float(np.mean((read_rgb(minus_fsr) - target) ** 2))
    return predicted, (plus_loss - minus_loss) / (2.0 * epsilon)


def make_geometry_sets():
    archive = np.load(GEOMETRY / "frozen_geometry_and_directions.npz", allow_pickle=False)
    many_directions = np.load(GEOMETRY / "mm_directions.npy", allow_pickle=False).astype(np.float64)
    entities = []
    for index, ratio in enumerate(("0.25", "0.50", "0.75")):
        ids = archive[f"mm_cut_{index}_union_ids"].astype(np.int64)
        entities.append({
            "key": f"mmlg_{ratio}", "family": "mmlg", "budget": index,
            "positions": archive["union_positions"][ids].astype(np.float64),
            "faces": archive[f"mm_cut_{index}_faces"].astype(np.int64),
            "locked": archive[f"mm_cut_{index}_locked"].astype(bool),
            "directions": many_directions[:, ids, :],
            "epsilons": archive[f"mm_cut_{index}_epsilons"].astype(np.float64),
            "union_ids": ids,
        })
    for index, face_count in enumerate((2286, 5290, 7934)):
        entities.append({
            "key": f"control_{index}_{face_count}", "family": "control", "budget": index,
            "positions": archive[f"control_{index}_positions"].astype(np.float64),
            "faces": archive[f"control_{index}_faces"].astype(np.int64),
            "locked": archive[f"control_{index}_locked"].astype(bool),
            "directions": archive[f"control_{index}_directions"].astype(np.float64),
            "epsilons": archive[f"control_{index}_epsilons"].astype(np.float64),
            "union_ids": None,
        })
    for entity in entities:
        if entity["directions"].shape != (DIRECTION_COUNT, len(entity["positions"]), 3):
            raise ValueError(f"bad frozen direction shape for {entity['key']}: {entity['directions'].shape}")
        if np.any(entity["directions"][:, entity["locked"], :] != 0):
            raise ValueError(f"frozen directions move locked vertices in {entity['key']}")
        entity["base_obj"] = DATA / "geometry" / f"{entity['key']}.obj"
        save_obj(entity["base_obj"], entity["positions"], entity["faces"])
        serialized, serialized_faces = read_obj(entity["base_obj"])
        if not np.array_equal(serialized_faces, entity["faces"]):
            raise ValueError(f"serialized topology mismatch in {entity['key']}")
        if not np.array_equal(serialized[entity["locked"]], entity["positions"][entity["locked"]]):
            raise ValueError(f"serialized locked coordinates changed in {entity['key']}")
        entity["positions"] = serialized
    return entities


def main():
    torch.set_num_threads(2)
    if DATA.exists() or RECEIPT.exists():
        raise FileExistsError("refusing to overwrite multi-cut FSR1 probe artifacts")
    preflight = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    if preflight.get("status") != "preflight_pass":
        raise ValueError("frozen geometry preflight did not pass")
    if preflight["protocol_sha256"] != sha(PROTOCOL):
        raise ValueError("final geometry preflight is not bound to the current protocol hash")
    if preflight["runner_sha256"] != sha(ROOT / "tools/mmtrain/preflight_fsr1_multicut_secant_optimizer.py"):
        raise ValueError("frozen geometry preflight runner hash mismatch")
    bench_hash = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "sha256sum", BENCH],
        capture_output=True, text=True, check=True).stdout.split()[0]
    if bench_hash != BENCH_SHA256:
        raise ValueError(f"mm_bench binary hash changed: {bench_hash}")
    DATA.mkdir(parents=True)
    (DATA / "geometry").mkdir()
    entities = make_geometry_sets()
    source_path = GEOMETRY / "source_normalized.obj"
    source_positions, source_faces = read_obj(source_path)
    reference_dir = DATA / "source_reference"
    reference_run = run_capture(source_path, reference_dir, "reference")
    expected_cameras = camera_rows(reference_dir / "cameras.txt")
    if len(expected_cameras) != VIEW_COUNT:
        raise ValueError("source reference did not produce the frozen 12-view camera ring")
    targets = [read_rgb(reference_dir / f"frame_v{i:02d}.png") for i in range(VIEW_COUNT)]

    base_results = {}
    elapsed_capture = reference_run["elapsed_seconds"]
    for entity in entities:
        key = entity["key"]
        inputs = run_capture(entity["base_obj"], DATA / "base" / key / "input", "input", expected_cameras)
        fsr = run_capture(entity["base_obj"], DATA / "base" / key / "fsr", "fsr", expected_cameras)
        elapsed_capture += inputs["elapsed_seconds"] + fsr["elapsed_seconds"]
        parity = []
        base_loss = []
        for view in range(TRAIN_VIEWS):
            source = read_rgb(inputs["frames"][view])
            actual = read_rgb(fsr["frames"][view])
            with torch.no_grad():
                predicted = fsr1_mobile(torch.from_numpy(source.copy())).numpy().clip(0, 1)
            delta = predicted - actual
            parity.append({"view": view,
                           "rmse": float(np.sqrt(np.mean(delta * delta))),
                           "pearson_rgb": float(np.corrcoef(predicted.ravel(), actual.ravel())[0, 1])})
            base_loss.append(float(np.mean((predicted - targets[view]) ** 2)))
        base_results[key] = {"input": inputs, "fsr": fsr, "parity": parity,
                             "training_loss": float(np.mean(base_loss))}
        rows = {"status": "running", "stage": "base_capture", "completed_entities": len(base_results),
                "protocol_sha256": sha(PROTOCOL), "preflight_sha256": sha(PREFLIGHT),
                "base_results": base_results}
        (DATA / "partial.json").write_text(json.dumps(rows, indent=2, allow_nan=False) + "\n",
                                           encoding="utf-8", newline="\n")
        print(f"base {key}: parity RMSE={np.mean([r['rmse'] for r in parity]):.6g}", flush=True)

    all_parity = [row for item in base_results.values() for row in item["parity"]]
    parity_mean = float(np.mean([row["rmse"] for row in all_parity]))
    parity_max = float(max(row["rmse"] for row in all_parity))
    parity_corr = float(np.mean([row["pearson_rgb"] for row in all_parity]))
    if parity_mean > 0.015 or parity_max > 0.03 or parity_corr < 0.99:
        raise ValueError(f"CPU FSR primal parity failed: mean={parity_mean}, max={parity_max}, corr={parity_corr}")

    targets_train = targets[:TRAIN_VIEWS]
    direction_rows = {entity["key"]: [] for entity in entities}
    capture_count = 0
    for entity in entities:
        key = entity["key"]
        for direction_index in range(DIRECTION_COUNT):
            epsilon = float(entity["epsilons"][direction_index])
            direction = entity["directions"][direction_index]
            captures, geometry_checks = {}, {}
            for sign_name, sign in (("plus", 1.0), ("minus", -1.0)):
                variant_dir = DATA / "directions" / key / f"d{direction_index:02d}" / sign_name
                variant_obj = variant_dir / "mesh.obj"
                moved = entity["positions"] + sign * epsilon * direction
                if not np.array_equal(moved[entity["locked"]], entity["positions"][entity["locked"]]):
                    raise ValueError(f"locked coordinate changed in {key} d{direction_index} {sign_name}")
                ratio = min_normal_ratio(entity["positions"], moved, entity["faces"])
                if ratio < 0.20:
                    raise ValueError(f"normal ratio {ratio} below floor in {key} d{direction_index}")
                save_obj(variant_obj, moved, entity["faces"])
                parsed, parsed_faces = read_obj(variant_obj)
                if not np.array_equal(parsed[entity["locked"]], entity["positions"][entity["locked"]]):
                    raise ValueError(f"serialized lock changed in {key} d{direction_index}")
                if not np.array_equal(parsed_faces, entity["faces"]):
                    raise ValueError(f"face topology changed in {key} d{direction_index}")
                geometry_checks[sign_name] = {"minimum_normal_ratio": ratio,
                                              "obj_sha256": sha(variant_obj)}
                input_run = run_capture(variant_obj, variant_dir / "input", "input", expected_cameras)
                fsr_run = run_capture(variant_obj, variant_dir / "fsr", "fsr", expected_cameras)
                capture_count += 2
                elapsed_capture += input_run["elapsed_seconds"] + fsr_run["elapsed_seconds"]
                captures[sign_name] = {"input": input_run, "fsr": fsr_run}
            predicted, measured = [], []
            for view in range(TRAIN_VIEWS):
                value, observed = derivative_pair(
                    ROOT / captures["plus"]["input"]["frames"][view],
                    ROOT / captures["minus"]["input"]["frames"][view],
                    ROOT / captures["plus"]["fsr"]["frames"][view],
                    ROOT / captures["minus"]["fsr"]["frames"][view],
                    targets_train[view], epsilon)
                predicted.append(value)
                measured.append(observed)
            record = {"direction": direction_index, "epsilon": epsilon,
                      "predicted_derivative": float(np.mean(predicted)),
                      "measured_derivative": float(np.mean(measured)),
                      "per_view_predicted": predicted, "per_view_measured": measured,
                      "geometry": geometry_checks, "captures": captures}
            direction_rows[key].append(record)
            snapshot = {"status": "running", "stage": "directional_derivatives",
                        "completed_capture_pairs": sum(map(len, direction_rows.values())),
                        "total_capture_pairs": len(entities) * DIRECTION_COUNT,
                        "capture_count": capture_count, "elapsed_capture_seconds": elapsed_capture,
                        "protocol_sha256": sha(PROTOCOL), "preflight_sha256": sha(PREFLIGHT),
                        "base_results": base_results, "directions": direction_rows}
            (DATA / "partial.json").write_text(json.dumps(snapshot, indent=2, allow_nan=False) + "\n",
                                                encoding="utf-8", newline="\n")
            print(f"{key} direction {direction_index + 1:02d}/{DIRECTION_COUNT}: "
                  f"pred={record['predicted_derivative']:.6g} actual={record['measured_derivative']:.6g}",
                  flush=True)

    def gate(rows):
        predicted = np.asarray([row["predicted_derivative"] for row in rows])
        measured = np.asarray([row["measured_derivative"] for row in rows])
        rho = float(spearmanr(predicted, measured).statistic)
        lower = bootstrap_lower(predicted, measured)
        nonzero = (np.abs(predicted) > 1e-12) & (np.abs(measured) > 1e-12)
        signs = float(np.mean(np.sign(predicted[nonzero]) == np.sign(measured[nonzero]))) if np.any(nonzero) else 0.0
        return {"spearman_rho": rho, "bootstrap_95_lower": lower,
                "sign_agreement": signs, "nonzero_count": int(np.sum(nonzero)),
                "pass": bool(rho >= 0.50 and lower > 0.0 and signs >= 0.70)}

    gates = {key: gate(rows) for key, rows in direction_rows.items()}
    many_keys = [entity["key"] for entity in entities if entity["family"] == "mmlg"]
    pooled_rows = []
    for index in range(DIRECTION_COUNT):
        pooled_rows.append({
            "predicted_derivative": float(np.mean([direction_rows[key][index]["predicted_derivative"] for key in many_keys])),
            "measured_derivative": float(np.mean([direction_rows[key][index]["measured_derivative"] for key in many_keys]))})
    gates["mmlg_pooled"] = gate(pooled_rows)
    passed = all(value["pass"] for value in gates.values())
    receipt = {
        "schema": 1, "status": "directional_gate_pass" if passed else "directional_gate_failed",
        "decision": "proceed_to_one_step_optimizer" if passed else "stop_before_candidate_generation",
        "protocol_sha256": sha(PROTOCOL), "runner_sha256": sha(Path(__file__)),
        "preflight_sha256": sha(PREFLIGHT), "preflight_runner_sha256": preflight["runner_sha256"],
        "source_sha256": preflight["source_sha256"], "mmlg_sha256": preflight["mmlg_sha256"],
        "mm_bench_sha256": bench_hash, "python": sys.version,
        "torch_version": torch.__version__, "torch_device": "cpu",
        "views": {"total": VIEW_COUNT, "train": list(range(TRAIN_VIEWS)),
                  "held_out_reserved": list(range(TRAIN_VIEWS, VIEW_COUNT))},
        "primal_gate": {"mean_rmse": parity_mean, "max_rmse": parity_max,
                        "mean_pearson": parity_corr, "thresholds": {"mean_rmse_max": 0.015,
                                                                        "max_rmse_max": 0.03,
                                                                        "mean_pearson_min": 0.99}},
        "directional_gates": gates, "base_results": base_results,
        "directions": direction_rows,
        "measurements": {"capture_process_count": 1 + 2 * len(entities) + capture_count,
                         "capture_seconds": elapsed_capture,
                         "directional_pairs": len(entities) * DIRECTION_COUNT,
                         "directions_per_entity": DIRECTION_COUNT,
                         "bootstrap_seed": BOOTSTRAP_SEED,
                         "bootstrap_samples": BOOTSTRAP_SAMPLES},
        "limitations": ["one reused train asset", "software Vulkan renderer; not hardware GPU evidence",
                        "directional derivative screen only; no geometry update or held-out quality score"],
    }
    RECEIPT.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                       encoding="utf-8", newline="\n")
    (DATA / "partial.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                                        encoding="utf-8", newline="\n")
    print(json.dumps({"status": receipt["status"], "decision": receipt["decision"],
                      "primal_gate": receipt["primal_gate"], "directional_gates": gates,
                      "capture_seconds": elapsed_capture}, indent=2), flush=True)


if __name__ == "__main__":
    main()

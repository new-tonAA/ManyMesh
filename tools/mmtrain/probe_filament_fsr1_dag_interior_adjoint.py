#!/usr/bin/env python3
"""Validate midpoint FSR adjoints on boundary-locked directions of a real DAG cut."""

import hashlib
import json
import math
from pathlib import Path
import subprocess
import time

import numpy as np
from PIL import Image
from scipy.stats import spearmanr
import torch

from fsr1_mobile_torch import fsr1_mobile


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "out/fsr1-dag-interior-adjoint-20261128"
PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_dag_interior_adjoint_20261128.json"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_PROTOCOL_20261128.md"
RENDER_ROOT = DATA / "render_v2"
REFERENCE = RENDER_ROOT / "source_reference"
BASE_INPUT = RENDER_ROOT / "cut_base_input"
BASE_FSR = RENDER_ROOT / "cut_base_fsr"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_dag_interior_adjoint_20261128_RESULT.json"
BENCH = Path("/root/ManyMesh-build/samples/mm_bench")
COUNT = 32
VIEW_COUNT = 12


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_rgb(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0


def obj_data(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    positions, faces, vertex_line_indices = [], [], []
    for line_index, line in enumerate(lines):
        fields = line.split()
        if fields and fields[0] == "v":
            positions.append([float(x) for x in fields[1:4]])
            vertex_line_indices.append(line_index)
        elif fields and fields[0] == "f":
            face = []
            for item in fields[1:]:
                index = int(item.split("/")[0])
                face.append(index - 1 if index > 0 else len(positions) + index)
            if len(face) != 3:
                raise ValueError("expected triangulated OBJ")
            faces.append(face)
    return lines, np.asarray(positions, np.float64), np.asarray(faces, np.int64), vertex_line_indices


def normal_ratios(base, moved, faces):
    p = base[faces]
    q = moved[faces]
    n0 = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n1 = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    denom = np.linalg.norm(n0, axis=1) * np.linalg.norm(n1, axis=1)
    return np.einsum("ij,ij->i", n0, n1) / np.maximum(denom, 1e-30)


def camera_rows(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            rows.append(" ".join(fields[:8]))
    return rows


def run_capture(mesh, out_dir, mode, reference_cameras=None):
    out_dir.mkdir(parents=True, exist_ok=False)
    camera_file = out_dir / "cameras.txt"
    size = "320x180" if mode == "input" else "640x360"
    command = [str(BENCH), "--headless", "--api=vulkan", "--window-size", size,
               "--fixed-timestep", "0.0166667", "--out", str(out_dir / "frame.png"),
               "--eye", "1.35839859,0.933899032,3.05639683", "--target", "0,0,0",
               "--warmup", "0", "--measure", "1", "--views", str(VIEW_COUNT),
               "--camera-out", str(camera_file), "--no-shadows", "--msaa", "4"]
    if mode == "fsr":
        command.append("--fsr-upscale")
    elif mode == "input":
        command.extend(["--postprocess-only"])
    elif mode != "reference":
        raise ValueError(f"unknown capture mode {mode}")
    command.append(str(mesh))
    started = time.perf_counter()
    result = subprocess.run(command, cwd="/root/ManyMesh", text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            timeout=240)
    (out_dir / "command.log").write_text(result.stdout, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"mm_bench failed ({result.returncode}): {out_dir / 'command.log'}")
    expected = camera_rows(reference_cameras) if reference_cameras else None
    actual = camera_rows(camera_file)
    if expected is not None and actual != expected:
        raise ValueError(f"camera pose mismatch in {out_dir}")
    return {"command": command, "camera_sha256": sha(camera_file),
            "elapsed_seconds": time.perf_counter() - started,
            "frames": [str(out_dir / f"frame_v{i:02d}.png") for i in range(VIEW_COUNT)]}


def write_variant(original_lines, positions, vertex_lines, inverse_weld, direction,
                  epsilon, path):
    moved = positions + epsilon * direction[inverse_weld]
    lines = list(original_lines)
    for vertex_index, line_index in enumerate(vertex_lines):
        fields = lines[line_index].split()
        lines[line_index] = "v " + " ".join([*(f"{x:.12g}" for x in moved[vertex_index]), *fields[4:]])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    mtl = DATA / "neutral.mtl"
    if mtl.exists():
        (path.parent / mtl.name).write_bytes(mtl.read_bytes())
    return moved


def bootstrap_lower(x, y, seed=20261128, samples=2000):
    rng = np.random.default_rng(seed)
    n = len(x)
    values = np.empty(samples, dtype=np.float64)
    for i in range(samples):
        ids = rng.integers(0, n, size=n)
        values[i] = spearmanr(np.asarray(x)[ids], np.asarray(y)[ids]).statistic
    values = values[np.isfinite(values)]
    return float(np.quantile(values, 0.025)) if len(values) else float("nan")


def main():
    torch.set_num_threads(2)
    if RENDER_ROOT.exists() or RECEIPT.exists():
        raise FileExistsError("refusing to overwrite boundary-locked FSR captures")
    preflight = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    if preflight.get("status") != "preflight_pass":
        raise ValueError("DAG interior direction preflight did not pass")
    if preflight["protocol_sha256"] != sha(PROTOCOL):
        raise ValueError("geometry preflight does not match the frozen protocol")
    if any(sha(DATA / name) != expected
           for name, expected in preflight["artifacts"].items()):
        raise ValueError("preflight geometry artifact hash mismatch")

    mesh_path = DATA / "cut_50_normalized.obj"
    source_path = DATA / "source_normalized.obj"
    lines, positions, faces, vertex_lines = obj_data(mesh_path)
    locked = np.load(DATA / "locked_vertices.npy", allow_pickle=False).astype(bool)
    directions = np.load(DATA / "directions.npy", allow_pickle=False).astype(np.float64)
    selected = preflight["selected_candidate_indices"]
    rows_by_id = {row["candidate_index"]: row for row in preflight["candidate_preflight"]}
    selected_rows = [rows_by_id[index] for index in selected]
    epsilons = [row["epsilon"] for row in selected_rows]
    ratios = [row["minimum_normal_ratio"] for row in selected_rows]
    if len(directions) != COUNT or directions.shape[1:] != positions.shape:
        raise ValueError(f"frozen direction shape {directions.shape} does not match cut {positions.shape}")
    if np.any(directions[:, locked] != 0):
        raise ValueError("a frozen direction moves a cluster-boundary vertex")
    direction_digest = hashlib.sha256(directions.astype("<f4").tobytes()).hexdigest()
    if direction_digest != preflight["direction_sha256"]:
        raise ValueError("frozen direction hash mismatch")
    inverse = np.arange(len(positions), dtype=np.int64)

    RENDER_ROOT.mkdir(parents=True)
    reference_run = run_capture(source_path, REFERENCE, "reference")
    reference_poses = camera_rows(REFERENCE / "cameras.txt")
    if len(reference_poses) != VIEW_COUNT:
        raise ValueError("source reference did not produce 12 camera poses")
    base_input_run = run_capture(mesh_path, BASE_INPUT, "input", REFERENCE / "cameras.txt")
    base_fsr_run = run_capture(mesh_path, BASE_FSR, "fsr", REFERENCE / "cameras.txt")
    targets = [read_rgb(REFERENCE / f"frame_v{i:02d}.png") for i in range(VIEW_COUNT)]
    base_inputs = [read_rgb(BASE_INPUT / f"frame_v{i:02d}.png") for i in range(VIEW_COUNT)]
    base_actual = [read_rgb(BASE_FSR / f"frame_v{i:02d}.png") for i in range(VIEW_COUNT)]

    primal = []
    for view in range(VIEW_COUNT):
        with torch.no_grad():
            output = fsr1_mobile(torch.from_numpy(base_inputs[view].copy())).numpy().clip(0, 1)
        diff = output - base_actual[view]
        rmse = float(np.sqrt(np.mean(diff * diff)))
        corr = float(np.corrcoef(output.reshape(-1), base_actual[view].reshape(-1))[0, 1])
        primal.append({"view": view, "rmse": rmse, "pearson_rgb": corr})
    mean_rmse = float(np.mean([row["rmse"] for row in primal]))
    max_rmse = float(max(row["rmse"] for row in primal))
    mean_corr = float(np.mean([row["pearson_rgb"] for row in primal]))
    if mean_rmse > 0.015 or max_rmse > 0.03 or mean_corr < 0.99:
        raise ValueError("base CPU FSR primal parity failed; no derivative scores")

    scored = []
    for index, (direction, epsilon, expected_ratio) in enumerate(
            zip(directions, epsilons, ratios, strict=True)):
        direction_dir = RENDER_ROOT / f"direction_{index:02d}"
        direction_dir.mkdir()
        captures = {}
        for sign_name, sign in (("plus", 1.0), ("minus", -1.0)):
            variant_dir = direction_dir / sign_name
            variant_obj = variant_dir / "manymesh.obj"
            moved = write_variant(lines, positions, vertex_lines, inverse,
                                  direction, sign * epsilon, variant_obj)
            if not np.array_equal(moved[locked], positions[locked]):
                raise ValueError("a perturbed mesh moved a locked boundary vertex")
            actual_ratio = float(normal_ratios(positions, moved, faces).min())
            if actual_ratio < 0.20:
                raise ValueError("a perturbed mesh violated the normal-ratio floor")
            input_run = run_capture(variant_obj, variant_dir / "input", "input",
                                    REFERENCE / "cameras.txt")
            fsr_run = run_capture(variant_obj, variant_dir / "fsr", "fsr",
                                  REFERENCE / "cameras.txt")
            captures[sign_name] = {"input_run": input_run, "fsr_run": fsr_run,
                                   "minimum_normal_ratio": actual_ratio}

        predicted_views, actual_views, per_view = [], [], []
        for view in range(VIEW_COUNT):
            plus_input = read_rgb(Path(captures["plus"]["input_run"]["frames"][view]))
            minus_input = read_rgb(Path(captures["minus"]["input_run"]["frames"][view]))
            plus_fsr = read_rgb(Path(captures["plus"]["fsr_run"]["frames"][view]))
            minus_fsr = read_rgb(Path(captures["minus"]["fsr_run"]["frames"][view]))
            tangent = (plus_input - minus_input) / (2.0 * epsilon)
            midpoint = 0.5 * (plus_input + minus_input)
            x = torch.tensor(midpoint, dtype=torch.float32, requires_grad=True)
            target = torch.from_numpy(targets[view].copy())
            loss = torch.mean((fsr1_mobile(x) - target) ** 2)
            gradient, = torch.autograd.grad(loss, x)
            predicted = float(np.sum(gradient.detach().numpy() * tangent))
            lp = float(np.mean((plus_fsr - targets[view]) ** 2))
            lm = float(np.mean((minus_fsr - targets[view]) ** 2))
            actual = (lp - lm) / (2.0 * epsilon)
            predicted_views.append(predicted)
            actual_views.append(actual)
            per_view.append({"view": view, "predicted": predicted, "actual": actual,
                             "mean_abs_input_delta": float(np.mean(np.abs(plus_input - minus_input))),
                             "plus_loss": lp, "minus_loss": lm})
        scored.append({"index": index, "candidate_index": selected[index],
                       "epsilon": epsilon, "preflight_minimum_normal_ratio": expected_ratio,
                       "minimum_actual_normal_ratio": min(
                           captures[s]["minimum_normal_ratio"] for s in ("plus", "minus")),
                       "predicted_derivative": float(np.mean(predicted_views)),
                       "measured_derivative": float(np.mean(actual_views)),
                       "views": per_view, "captures": captures})
        partial = {"status": "running", "completed_directions": len(scored),
                   "protocol_sha256": sha(PROTOCOL), "runner_sha256": sha(Path(__file__)),
                   "preflight_receipt_sha256": sha(PREFLIGHT),
                   "directions": scored}
        (RENDER_ROOT / "partial_receipt.json").write_text(
            json.dumps(partial, indent=2, allow_nan=False) + "\n",
            encoding="utf-8", newline="\n")
        print(f"DAG direction {index + 1:02d}/{COUNT}: "
              f"pred={scored[-1]['predicted_derivative']:.6g} "
              f"actual={scored[-1]['measured_derivative']:.6g} "
              f"locked={int(locked.sum())}", flush=True)

    predicted = np.asarray([row["predicted_derivative"] for row in scored])
    measured = np.asarray([row["measured_derivative"] for row in scored])
    rho = float(spearmanr(predicted, measured).statistic)
    lower = bootstrap_lower(predicted, measured, seed=20261202)
    nonzero = (np.abs(predicted) > 1e-12) & (np.abs(measured) > 1e-12)
    sign = float(np.mean(np.sign(predicted[nonzero]) == np.sign(measured[nonzero])))
    passed = rho >= 0.50 and lower > 0.0 and sign >= 0.70
    receipt = {
        "schema": 1, "status": "scored",
        "decision": "fsr_dag_interior_midpoint_adjoint_pass" if passed else
                    "fsr_dag_interior_midpoint_adjoint_failed",
        "interpretation": "midpoint FSR directional derivative on one real boundary-locked MMLG cut; not a mesh-quality or optimizer result",
        "source_revision": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                           check=True, text=True,
                                           stdout=subprocess.PIPE).stdout.strip(),
        "protocol_sha256": sha(PROTOCOL), "runner_sha256": sha(Path(__file__)),
        "module_sha256": sha(ROOT / "tools/mmtrain/fsr1_mobile_torch.py"),
        "preflight_receipt_sha256": sha(PREFLIGHT),
        "mmlg_sha256": preflight["mmlg_sha256"],
        "cut_obj_sha256": sha(mesh_path), "source_reference_obj_sha256": sha(source_path),
        "locked_mask_sha256": sha(DATA / "locked_vertices.npy"),
        "direction_sha256": direction_digest,
        "bench_path": str(BENCH), "bench_sha256": sha(BENCH),
        "protocol": {"asset": "Thingi10K 84736, train split", "cut_faces": 5290,
                     "cut_vertices": len(positions), "selected_nodes": 29,
                     "locked_boundary_vertices": int(locked.sum()),
                     "free_vertices": int((~locked).sum()), "selected_directions": COUNT,
                     "candidate_directions": preflight["candidate_count"],
                     "selected_candidate_indices": selected, "seed": preflight["seed"],
                     "bootstrap_seed": 20261202, "bootstrap_samples": 2000,
                     "views": VIEW_COUNT, "input_resolution": [320, 180],
                     "output_resolution": [640, 360], "msaa_samples": 4,
                     "normal_ratio_floor": 0.20,
                     "objective": "decoded-sRGB RGB MSE against full-source 4x-MSAA output"},
        "primal_gate": {"mean_rmse": mean_rmse, "max_rmse": max_rmse,
                        "mean_pearson": mean_corr, "views": primal},
        "gradient_gate": {"spearman_rho": rho, "bootstrap_95_lower": lower,
                           "sign_agreement": sign,
                           "nonzero_direction_count": int(np.sum(nonzero)),
                           "required": {"rho_min": 0.50,
                                        "bootstrap_95_lower_min": 0.0,
                                        "sign_agreement_min": 0.70}},
        "base_capture": {"source_reference": reference_run,
                         "cut_input": base_input_run, "cut_fsr": base_fsr_run},
        "directions": scored,
        "limitations": ["one reused train asset and one 50% DAG cut",
                        "Vulkan llvmpipe software rendering, not hardware GPU",
                        "postprocess inputs captured as standalone 8-bit PNGs",
                        "geometry directional changes measured by renderer finite differences",
                        "does not validate cross-level optimization or image-quality gains"]}
    RECEIPT.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                       encoding="utf-8", newline="\n")
    print(json.dumps({"decision": receipt["decision"], **receipt["gradient_gate"]}, indent=2))

if __name__ == "__main__":
    main()

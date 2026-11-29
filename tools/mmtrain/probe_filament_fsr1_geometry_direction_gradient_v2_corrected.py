#!/usr/bin/env python3
"""Compare CPU FSR input gradients to actual Filament geometry finite differences."""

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
ASSET = "crystalline_iceplant"
DISTANCE = "distance_3.3r"
DATA = ROOT / "out/polyhaven-matched-face-20261124/crystalline_iceplant/exports"
REPLAY = ROOT / "out/filament-fsr1-quality-640x360-replay-20261128/crystalline_iceplant/distance_3.3r"
CAPTURE = ROOT / "out/fsr1-mobile-forward-preflight-20261128/crystalline_iceplant/distance_3.3r"
BASE_INPUT = CAPTURE / "native_input_postprocess1"
BASE_FSR = REPLAY / "manymesh_fsr1"
REFERENCE = REPLAY / "reference_msaa4"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_GEOMETRY_DIRECTION_GRADIENT_20261128_V2_PROTOCOL.md"
FORWARD_RECEIPT = ROOT / "tools/mmtrain/FILAMENT_FSR1_MOBILE_CPU_FORWARD_POSTPROCESSED_20261128.json"
BENCH = Path("/root/ManyMesh-build/samples/mm_bench")
SEED = 20261129
COUNT = 32
CANDIDATE_COUNT = 64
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


def run_capture(mesh, out_dir, fsr):
    out_dir.mkdir(parents=True, exist_ok=False)
    camera_file = out_dir / "cameras.txt"
    size = "640x360" if fsr else "320x180"
    command = [str(BENCH), "--headless", "--api=vulkan", "--window-size", size,
               "--fixed-timestep", "0.0166667", "--out", str(out_dir / "frame.png"),
               "--eye", "1.35839859,0.933899032,3.05639683", "--target", "0,0,0",
               "--warmup", "0", "--measure", "1", "--views", str(VIEW_COUNT),
               "--camera-out", str(camera_file), "--no-shadows", "--msaa", "4"]
    if fsr:
        command.append("--fsr-upscale")
    else:
        command.extend(["--postprocess-only"])
    command.append(str(mesh))
    started = time.perf_counter()
    result = subprocess.run(command, cwd="/root/ManyMesh", text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            timeout=240)
    (out_dir / "command.log").write_text(result.stdout, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"mm_bench failed ({result.returncode}): {out_dir / 'command.log'}")
    expected = camera_rows(BASE_FSR / "cameras.txt")
    actual = camera_rows(camera_file)
    if actual != expected:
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
    out_root = ROOT / "out/filament-fsr1-geometry-direction-gradient-20261128-v2-corrected"
    receipt_path = ROOT / "tools/mmtrain/filament_fsr1_geometry_direction_gradient_20261128_v2_corrected.json"
    if out_root.exists() or receipt_path.exists():
        raise FileExistsError("refusing to overwrite gradient screen artifacts")
    mesh_path, reference_path = DATA / "manymesh.obj", DATA / "reference.obj"
    if sha(mesh_path) != "7789583b17436746330cc2b0e639250a464567530afe8f1a35ab4d4e3affb07f":
        raise ValueError("frozen ManyMesh input hash changed")
    if sha(reference_path) != "c9dbd3d248ae5a4f0b62c056f05f4cccfc0c792f344f1f00cb8b9a0d2efdcd49":
        raise ValueError("frozen source reference hash changed")
    forward = json.loads(FORWARD_RECEIPT.read_text(encoding="utf-8"))
    if forward.get("decision") != "cpu_mobile_fsr_forward_preflight_pass":
        raise ValueError("the frozen primal FSR gate did not pass")
    lines, positions, faces, vertex_lines = obj_data(mesh_path)
    low, high = positions.min(axis=0), positions.max(axis=0)
    radius = float(np.linalg.norm(high - low) * 0.5)
    unique, inverse = np.unique(positions, axis=0, return_inverse=True)
    rng = np.random.default_rng(SEED)
    candidates = rng.integers(0, 2, size=(CANDIDATE_COUNT, len(unique), 3), dtype=np.int8)
    candidates = (candidates * 2 - 1).astype(np.float64)
    candidates /= np.linalg.norm(candidates, axis=2).max(axis=1)[:, None, None]
    epsilons_all, ratios_all, eligible_rows = [], [], []
    cap = 0.001 * radius
    for candidate_index, direction in enumerate(candidates):
        expanded = direction[inverse]
        lo, hi = 0.0, cap
        for _ in range(40):
            mid = (lo + hi) * 0.5
            minimum = min(float(normal_ratios(positions, positions + mid * expanded, faces).min()),
                          float(normal_ratios(positions, positions - mid * expanded, faces).min()))
            if minimum >= 0.20:
                lo = mid
            else:
                hi = mid
        minimum = min(float(normal_ratios(positions, positions + lo * expanded, faces).min()),
                      float(normal_ratios(positions, positions - lo * expanded, faces).min()))
        is_eligible = lo >= 0.0001 * radius and minimum >= 0.20
        epsilons_all.append(lo)
        ratios_all.append(minimum)
        eligible_rows.append({"candidate_index": candidate_index, "epsilon": lo,
                              "epsilon_over_radius": lo / radius,
                              "minimum_normal_ratio": minimum,
                              "eligible": is_eligible})
    selected_rows = [row for row in eligible_rows if row["eligible"]][:COUNT]
    if len(selected_rows) != COUNT:
        raise ValueError(f"only {len(selected_rows)}/{COUNT} geometry-eligible directions "
                         f"in the frozen {CANDIDATE_COUNT}-candidate pool")
    selected_indices = [row["candidate_index"] for row in selected_rows]
    directions = candidates[selected_indices]
    epsilons = [epsilons_all[index] for index in selected_indices]
    ratios = [ratios_all[index] for index in selected_indices]
    direction_digest = hashlib.sha256(directions.astype("<f4").tobytes()).hexdigest()

    out_root.mkdir(parents=True)
    candidate_file = out_root / "candidate_directions.npy"
    np.save(candidate_file, candidates.astype(np.float32), allow_pickle=False)
    direction_file = out_root / "directions.npy"
    np.save(direction_file, directions.astype(np.float32), allow_pickle=False)
    if hashlib.sha256(np.load(direction_file).astype("<f4").tobytes()).hexdigest() != direction_digest:
        raise ValueError("direction array hash mismatch")
    preflight = {"status": "geometry_preflight_complete",
                 "mesh_sha256": sha(mesh_path), "direction_sha256": direction_digest,
                 "candidate_direction_sha256": hashlib.sha256(candidates.astype("<f4").tobytes()).hexdigest(),
                 "candidate_file_sha256": sha(candidate_file),
                 "directions_file_sha256": sha(direction_file), "radius": radius,
                 "epsilon_cap": cap, "minimum_epsilon": 0.0001 * radius,
                 "normal_ratio_floor": 0.20, "candidate_count": CANDIDATE_COUNT,
                 "selected_candidate_indices": selected_indices,
                 "eligible_count": sum(row["eligible"] for row in eligible_rows),
                 "candidates": eligible_rows}
    (out_root / "geometry_preflight.json").write_text(
        json.dumps(preflight, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")
    baseline_pose = camera_rows(BASE_FSR / "cameras.txt")
    if len(baseline_pose) != VIEW_COUNT or baseline_pose != camera_rows(BASE_INPUT / "cameras.txt"):
        raise ValueError("base input and FSR cameras differ")
    base_inputs = [read_rgb(BASE_INPUT / f"frame_v{i:02d}.png") for i in range(VIEW_COUNT)]
    targets = [read_rgb(REFERENCE / f"frame_v{i:02d}.png") for i in range(VIEW_COUNT)]
    base_actual = [read_rgb(BASE_FSR / f"frame_v{i:02d}.png") for i in range(VIEW_COUNT)]

    # Recheck the fixed primal gate before any perturbed geometry is rendered.
    primal = []
    for i in range(VIEW_COUNT):
        with torch.no_grad():
            candidate = fsr1_mobile(torch.from_numpy(base_inputs[i].copy())).numpy().clip(0, 1)
        diff = candidate - base_actual[i]
        rmse = float(np.sqrt(np.mean(diff * diff)))
        corr = float(np.corrcoef(candidate.reshape(-1), base_actual[i].reshape(-1))[0, 1])
        primal.append({"view": i, "rmse": rmse, "pearson_rgb": corr})
    if (float(np.mean([r["rmse"] for r in primal])) > 0.015 or
            max(r["rmse"] for r in primal) > 0.03 or
            float(np.mean([r["pearson_rgb"] for r in primal])) < 0.99):
        raise ValueError("base primal parity failed; no derivative scores will be produced")

    # CPU image-space derivatives of the actual frozen candidate objective.
    image_gradients, base_losses = [], []
    for i in range(VIEW_COUNT):
        x = torch.tensor(base_inputs[i].copy(), dtype=torch.float32, requires_grad=True)
        target = torch.from_numpy(targets[i].copy())
        loss = torch.mean((fsr1_mobile(x) - target) ** 2)
        grad, = torch.autograd.grad(loss, x)
        image_gradients.append(grad.detach().numpy())
        base_losses.append(float(loss.detach().item()))

    rows = []
    for direction_index, (direction, epsilon, normal_ratio) in enumerate(zip(directions, epsilons, ratios)):
        direction_dir = out_root / f"direction_{direction_index:02d}"
        direction_dir.mkdir()
        signs = {}
        for sign_name, sign in (("plus", 1.0), ("minus", -1.0)):
            variant_dir = direction_dir / sign_name
            variant_obj = variant_dir / "manymesh.obj"
            write_variant(lines, positions, vertex_lines, inverse,
                          direction, sign * epsilon, variant_obj)
            input_run = run_capture(variant_obj, variant_dir / "input", fsr=False)
            fsr_run = run_capture(variant_obj, variant_dir / "fsr", fsr=True)
            signs[sign_name] = {"input_run": input_run, "fsr_run": fsr_run}
        predicted_views, measured_views = [], []
        input_fd_views, base_loss_view = [], []
        for view in range(VIEW_COUNT):
            plus_input = read_rgb(Path(signs["plus"]["input_run"]["frames"][view]))
            minus_input = read_rgb(Path(signs["minus"]["input_run"]["frames"][view]))
            plus_fsr = read_rgb(Path(signs["plus"]["fsr_run"]["frames"][view]))
            minus_fsr = read_rgb(Path(signs["minus"]["fsr_run"]["frames"][view]))
            input_tangent = (plus_input - minus_input) / (2.0 * epsilon)
            predicted = float(np.sum(image_gradients[view] * input_tangent))
            plus_loss = float(np.mean((plus_fsr - targets[view]) ** 2))
            minus_loss = float(np.mean((minus_fsr - targets[view]) ** 2))
            measured = (plus_loss - minus_loss) / (2.0 * epsilon)
            predicted_views.append(predicted)
            measured_views.append(measured)
            input_fd_views.append(float(np.mean(np.abs(plus_input - minus_input))))
            base_loss_view.append({"plus": plus_loss, "minus": minus_loss,
                                   "central_difference": measured})
        rows.append({"index": direction_index, "epsilon": epsilon,
                     "minimum_normal_ratio": normal_ratio,
                     "predicted_derivative": float(np.mean(predicted_views)),
                     "measured_derivative": float(np.mean(measured_views)),
                     "views": [{"view": view, "predicted": predicted_views[view],
                                "measured": measured_views[view],
                                "mean_abs_input_delta": input_fd_views[view],
                                "losses": base_loss_view[view]}
                               for view in range(VIEW_COUNT)],
                     "captures": signs})
        checkpoint = {"status": "running", "completed_directions": len(rows),
                      "protocol_sha256": sha(PROTOCOL), "runner_sha256": sha(Path(__file__)),
                      "direction_sha256": direction_digest, "directions": rows}
        (out_root / "partial_receipt.json").write_text(
            json.dumps(checkpoint, indent=2, allow_nan=False) + "\n",
            encoding="utf-8", newline="\n")
        print(f"direction {direction_index + 1:02d}/{COUNT}: eps={epsilon:.6g} "
              f"pred={rows[-1]['predicted_derivative']:.6g} "
              f"actual={rows[-1]['measured_derivative']:.6g}", flush=True)

    predicted = np.asarray([r["predicted_derivative"] for r in rows])
    measured = np.asarray([r["measured_derivative"] for r in rows])
    rho = float(spearmanr(predicted, measured).statistic)
    lower = bootstrap_lower(predicted, measured)
    nonzero = (np.abs(predicted) > 1e-12) & (np.abs(measured) > 1e-12)
    sign_agreement = float(np.mean(np.sign(predicted[nonzero]) == np.sign(measured[nonzero]))) if np.any(nonzero) else 0.0
    passed = rho >= 0.50 and sign_agreement >= 0.70 and lower > 0.0
    receipt = {
        "schema": 1, "status": "scored",
        "decision": "fsr_operator_geometry_direction_gradient_pass" if passed else
                    "fsr_operator_geometry_direction_gradient_failed",
        "interpretation": "FSR operator derivative chained with renderer-observed input finite differences; not a differentiable geometry-gradient test",
        "source_revision": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                           check=True, text=True, stdout=subprocess.PIPE).stdout.strip(),
        "protocol_sha256": sha(PROTOCOL), "runner_sha256": sha(Path(__file__)),
        "module_sha256": sha(ROOT / "tools/mmtrain/fsr1_mobile_torch.py"),
        "forward_receipt_sha256": sha(FORWARD_RECEIPT),
        "mesh_sha256": sha(mesh_path), "reference_mesh_sha256": sha(reference_path),
        "direction_sha256": direction_digest, "directions_file_sha256": sha(direction_file),
        "bench_path": str(BENCH), "bench_sha256": sha(BENCH),
        "protocol": {"selected_directions": COUNT, "candidate_directions": CANDIDATE_COUNT,
                     "selected_candidate_indices": selected_indices,
                     "seed": SEED, "views": VIEW_COUNT,
                     "input_resolution": [320, 180], "output_resolution": [640, 360],
                     "msaa": 4, "objective": "decoded-sRGB RGB MSE against paired full-source 4x-MSAA output",
                     "epsilon_cap": 0.001 * radius, "normal_ratio_floor": 0.20},
        "primal_gate": {"mean_rmse": float(np.mean([r["rmse"] for r in primal])),
                        "max_rmse": max(r["rmse"] for r in primal),
                        "mean_pearson": float(np.mean([r["pearson_rgb"] for r in primal])),
                        "views": primal},
        "gradient_gate": {"spearman_rho": rho, "bootstrap_95_lower": lower,
                           "sign_agreement": sign_agreement,
                           "nonzero_direction_count": int(np.sum(nonzero)),
                           "required": {"rho_min": 0.50, "bootstrap_95_lower_min": 0.0,
                                        "sign_agreement_min": 0.70}},
        "base_loss_by_view": base_losses, "directions": rows,
        "limitations": ["single reused development asset and camera ring",
                        "Vulkan llvmpipe, not a hardware GPU",
                        "input images are standalone 8-bit postprocessed captures",
                        "renderer input directional derivatives are measured by finite differences, not differentiated",
                        "does not validate a geometry optimizer or quality improvement"],
    }
    receipt_path.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                            encoding="utf-8", newline="\n")
    print(json.dumps({"decision": receipt["decision"], **receipt["gradient_gate"]}, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Test sub-LSB antithetic smoothing on the failed FSR1 QEM derivative arm."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.func import grad as torch_grad, jvp, vmap

from fsr1_mobile_torch import fsr1_mobile


ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools/mmtrain"
GEOMETRY = TOOLS / "filament_fsr1_attribute_preserving_preflight_20261128_V2.json"
BASE = TOOLS / "filament_fsr1_attribute_preserving_base_capture_20261129.json"
GATE = TOOLS / "filament_fsr1_attribute_preserving_direction_gate_20261129.json"
PROTOCOL = TOOLS / "FILAMENT_FSR1_QEM_DITHERED_GRADIENT_DIAGNOSTIC_20261129_PROTOCOL.md"
OUT = TOOLS / "filament_fsr1_qem_dithered_gradient_diagnostic_20261129.json"
CAPTURES = ROOT / "out/fsr1-attribute-preserving-captures-20261129/direction_v1"
BASE_CAPTURES = ROOT / "out/fsr1-attribute-preserving-captures-20261129/base_v1"
ARM = "crystalline_iceplant_qem_6546"
VIEWS = tuple(range(8))
INPUT_SIZE = (320, 180)
OUTPUT_SIZE = (640, 360)
DITHERS = 8
BOOTSTRAPS = 2000
SEED = 20261215
EXPECTED_GEOMETRY_SHA = "4ea2e52aaa2606210d5874d72c8fdde55d7c03b203efb219bc76a309d291cbda"
EXPECTED_BASE_SHA = "c957cf45f57d73b9b867459c5dc87c26356e51441fab2269aa7eb04fa74fdfab"
EXPECTED_GATE_SHA = "0f6a0232e6c15c980f2d95b7b3bb4afa28b3f9f1df9452cf1e171bda8dc05d6a"
EXPECTED_RENDERER_SHA = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_rgb(path: Path, size: tuple[int, int]) -> np.ndarray:
    with Image.open(path) as image:
        image = image.convert("RGB")
        if image.size != size:
            raise ValueError(f"image size mismatch for {path}: {image.size} != {size}")
        return np.asarray(image, dtype=np.float32) / 255.0


def verify_capture(receipt: dict, key: str, mode: str) -> dict:
    row = receipt["captures"][key]
    if row["mode"] != mode or row["frame_count"] != 12:
        raise ValueError(f"unexpected capture mode/frame count: {key}")
    for image, expected in zip(row["frames"], row["frame_sha256"]):
        path = Path(image)
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f"capture frame missing or hash mismatch: {image}")
    camera = Path(row["camera_file"])
    if not camera.is_file() or digest(camera) != row["camera_sha256"]:
        raise ValueError(f"capture camera missing or hash mismatch: {key}")
    return row


def loss(image: np.ndarray, target: np.ndarray) -> float:
    delta = image - target
    return float(np.mean(delta * delta))


def average_ranks(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values)
    order = np.argsort(values, kind="mergesort")
    sorted_values = values[order]
    ranks = np.empty(len(values), dtype=np.float64)
    start = 0
    while start < len(values):
        end = start + 1
        while end < len(values) and sorted_values[end] == sorted_values[start]:
            end += 1
        ranks[order[start:end]] = 0.5 * (start + end - 1) + 1.0
        start = end
    return ranks


def spearman_rho(x: np.ndarray, y: np.ndarray) -> float:
    rx, ry = average_ranks(x), average_ranks(y)
    rx, ry = rx - rx.mean(), ry - ry.mean()
    denominator = np.sqrt(np.dot(rx, rx) * np.dot(ry, ry))
    return float(np.dot(rx, ry) / denominator) if denominator else float("nan")


def gradient_prediction(midpoint: np.ndarray, tangent: np.ndarray,
                        target: np.ndarray) -> float:
    x = torch.from_numpy(midpoint.copy()).requires_grad_(True)
    target_tensor = torch.from_numpy(target.copy())
    output = fsr1_mobile(x)
    objective = torch.mean((output - target_tensor) ** 2)
    gradient, = torch.autograd.grad(objective, x)
    return float(np.sum(gradient.detach().numpy() * tangent))


def dithered_gradient_predictions(midpoint: np.ndarray, tangent: np.ndarray,
                                  target: np.ndarray,
                                  noises: np.ndarray) -> np.ndarray:
    target_tensor = torch.from_numpy(target.copy())
    input_batch = torch.from_numpy(np.stack([
        np.clip(midpoint + noise, 0.0, 1.0) for noise in noises
    ]).astype(np.float32))
    tangent_tensor = torch.from_numpy(tangent.copy())

    def objective(image: torch.Tensor) -> torch.Tensor:
        return torch.mean((fsr1_mobile(image) - target_tensor) ** 2)

    # Compute the required directional derivative directly. Materializing the
    # full 320x180x3 input gradient for each dither is needlessly expensive.
    def directional_derivative(image: torch.Tensor) -> torch.Tensor:
        return jvp(objective, (image,), (tangent_tensor,))[1]

    values = vmap(directional_derivative)(input_batch)
    return values.detach().cpu().numpy().astype(np.float64)


def bootstrap_lower(values: np.ndarray, seed: int) -> float:
    rng = np.random.default_rng(seed)
    rho = np.empty(BOOTSTRAPS, dtype=np.float64)
    n = len(values)
    for i in range(BOOTSTRAPS):
        sample = values[rng.integers(0, n, size=n)]
        rho[i] = spearman_rho(sample[:, 0], sample[:, 1])
        if not np.isfinite(rho[i]):
            rho[i] = -1.0
    return float(np.quantile(rho, 0.025))


def paired_rho_delta_lower(baseline: np.ndarray, dithered: np.ndarray,
                           seed: int) -> float:
    rng = np.random.default_rng(seed)
    n = len(baseline)
    deltas = np.empty(BOOTSTRAPS, dtype=np.float64)
    for i in range(BOOTSTRAPS):
        idx = rng.integers(0, n, size=n)
        r0 = spearman_rho(baseline[idx, 0], baseline[idx, 1])
        r1 = spearman_rho(dithered[idx, 0], dithered[idx, 1])
        deltas[i] = r1 - r0 if np.isfinite(r0) and np.isfinite(r1) else -2.0
    return float(np.quantile(deltas, 0.025))


def main() -> None:
    torch.set_num_threads(2)
    hashes = {"geometry": digest(GEOMETRY), "base": digest(BASE), "gate": digest(GATE)}
    expected = {"geometry": EXPECTED_GEOMETRY_SHA, "base": EXPECTED_BASE_SHA,
                "gate": EXPECTED_GATE_SHA}
    if hashes != expected:
        raise ValueError(f"frozen receipt hash mismatch: {hashes}")

    geometry = json.loads(GEOMETRY.read_text(encoding="utf-8"))
    base = json.loads(BASE.read_text(encoding="utf-8"))
    gate = json.loads(GATE.read_text(encoding="utf-8"))
    if geometry["status"] != "attribute_preserving_geometry_pass":
        raise ValueError("geometry preflight did not pass")
    if base["status"] != "fresh_base_parity_pass":
        raise ValueError("fresh base parity did not pass")
    if gate["status"] != "derivative_gate_fail":
        raise ValueError("expected the corrected derivative gate failure")
    if gate["renderer_binary_sha256"] != EXPECTED_RENDERER_SHA:
        raise ValueError("renderer hash differs from the frozen gate")

    source_geometry = geometry["arms"][ARM]
    saved_result = gate["arm_results"][ARM]
    if len(source_geometry["directions"]) != 32 or saved_result["direction_count"] != 32:
        raise ValueError("expected exactly 32 frozen QEM directions")

    reference_key = "crystalline_iceplant_source_reference"
    ref_capture = verify_capture(base, reference_key, "reference")
    verified_direction_captures = {}

    def direction_capture(key: str, mode: str) -> dict:
        if key not in verified_direction_captures:
            verified_direction_captures[key] = verify_capture(gate, key, mode)
        row = verified_direction_captures[key]
        if row["mode"] != mode:
            raise ValueError(f"capture mode mismatch: {key}")
        return row

    target_by_view = {
        view: read_rgb(Path(ref_capture["frames"][view]), OUTPUT_SIZE)
        for view in VIEWS
    }

    dithered_rows = []
    baseline_rows = []
    per_direction = []
    base_seed = 20261129
    lsb = 1.0 / 255.0
    gradient_seconds = 0.0
    baseline_seconds = 0.0

    for index, direction in enumerate(source_geometry["directions"]):
        old_direction = saved_result["directions"][index]
        if old_direction["direction_index"] != index:
            raise ValueError("saved direction order changed")
        epsilon = float(direction["adjusted_epsilon"])
        actual_by_view = {row["view"]: float(row["actual"])
                          for row in old_direction["views_0_7"]}
        baseline_view_predictions = {row["view"]: float(row["predicted"])
                                     for row in old_direction["views_0_7"]}
        predicted_jittered_by_view = {}
        predicted_baseline_by_view = {}
        jitter_std_by_view = {}

        for view in VIEWS:
            prefix = f"{ARM}_d{index:02d}"
            plus_input_key = f"{prefix}_plus_input"
            minus_input_key = f"{prefix}_minus_input"
            plus_fsr_key = f"{prefix}_plus_fsr"
            minus_fsr_key = f"{prefix}_minus_fsr"
            plus_input = direction_capture(plus_input_key, "input")
            minus_input = direction_capture(minus_input_key, "input")
            plus_fsr = direction_capture(plus_fsr_key, "fsr")
            minus_fsr = direction_capture(minus_fsr_key, "fsr")

            plus = read_rgb(Path(plus_input["frames"][view]), INPUT_SIZE)
            minus = read_rgb(Path(minus_input["frames"][view]), INPUT_SIZE)
            midpoint = 0.5 * (plus + minus)
            tangent = (plus - minus) / (2.0 * epsilon)
            target = target_by_view[view]
            actual_plus = read_rgb(Path(plus_fsr["frames"][view]), OUTPUT_SIZE)
            actual_minus = read_rgb(Path(minus_fsr["frames"][view]), OUTPUT_SIZE)
            actual = (loss(actual_plus, target) - loss(actual_minus, target)) / (2.0 * epsilon)
            if abs(actual - actual_by_view[view]) > 1e-12:
                raise ValueError(f"actual derivative mismatch at direction {index}, view {view}")

            started = time.perf_counter()
            baseline_prediction = gradient_prediction(midpoint, tangent, target)
            baseline_seconds += time.perf_counter() - started
            if abs(baseline_prediction - baseline_view_predictions[view]) > 1e-8:
                raise ValueError(
                    f"midpoint replay mismatch at direction {index}, view {view}: "
                    f"{baseline_prediction} != {baseline_view_predictions[view]}")

            seed = base_seed + index * 1009 + view * 9176
            rng = np.random.default_rng(seed)
            noise_rows = []
            for _ in range(DITHERS // 2):
                noise = rng.uniform(-0.5 * lsb, 0.5 * lsb,
                                    size=midpoint.shape).astype(np.float32)
                noise_rows.extend((noise, -noise))
            started = time.perf_counter()
            jitter_predictions = dithered_gradient_predictions(
                midpoint, tangent, target, np.stack(noise_rows))
            gradient_seconds += time.perf_counter() - started
            predicted_baseline_by_view[view] = baseline_prediction
            predicted_jittered_by_view[view] = float(np.mean(jitter_predictions))
            jitter_std_by_view[view] = float(np.std(jitter_predictions, ddof=1))

        actual_direction = float(np.mean([actual_by_view[view] for view in VIEWS]))
        baseline_direction = float(np.mean([predicted_baseline_by_view[view] for view in VIEWS]))
        dithered_direction = float(np.mean([predicted_jittered_by_view[view] for view in VIEWS]))
        baseline_rows.append((baseline_direction, actual_direction))
        dithered_rows.append((dithered_direction, actual_direction))
        per_direction.append({
            "direction": index,
            "epsilon": epsilon,
            "baselinePredicted": baseline_direction,
            "ditheredPredicted": dithered_direction,
            "actual": actual_direction,
            "baselineSignAgreement": bool(np.sign(baseline_direction) == np.sign(actual_direction)),
            "ditheredSignAgreement": bool(np.sign(dithered_direction) == np.sign(actual_direction)),
            "meanWithinViewDitherStd": float(np.mean(list(jitter_std_by_view.values()))),
            "views": [
                {"view": view, "baselinePredicted": predicted_baseline_by_view[view],
                 "ditheredPredicted": predicted_jittered_by_view[view],
                 "actual": actual_by_view[view], "ditherStd": jitter_std_by_view[view]}
                for view in VIEWS
            ],
        })
        if (index + 1) % 4 == 0 or index == 31:
            print(f"dithered QEM gradient {index + 1}/32", flush=True)

    baseline = np.asarray(baseline_rows, dtype=np.float64)
    dithered = np.asarray(dithered_rows, dtype=np.float64)
    rho_base = spearman_rho(baseline[:, 0], baseline[:, 1])
    rho_dither = spearman_rho(dithered[:, 0], dithered[:, 1])
    sign_base = float(np.mean(np.sign(baseline[:, 0]) == np.sign(baseline[:, 1])))
    sign_dither = float(np.mean(np.sign(dithered[:, 0]) == np.sign(dithered[:, 1])))
    lower_dither = bootstrap_lower(dithered, SEED)
    delta_rho_lower = paired_rho_delta_lower(baseline, dithered, SEED + 1)
    cost_ratio = gradient_seconds / max(baseline_seconds, 1e-12)

    thresholds = {
        "rhoAtLeast": 0.50,
        "rhoBootstrap95LowerGreaterThan": 0.0,
        "signAgreementAtLeast": 0.70,
        "pairedRhoDelta95LowerGreaterThan": 0.0,
        "signAgreementStrictlyAboveBaseline": sign_base,
        "computeCostRatioAtMost": 10.0,
    }
    passed = bool(
        np.isfinite(rho_dither) and rho_dither >= thresholds["rhoAtLeast"] and
        lower_dither > thresholds["rhoBootstrap95LowerGreaterThan"] and
        sign_dither >= thresholds["signAgreementAtLeast"] and
        delta_rho_lower > thresholds["pairedRhoDelta95LowerGreaterThan"] and
        sign_dither > sign_base and cost_ratio <= thresholds["computeCostRatioAtMost"])

    result = {
        "schema": "manymesh-fsr1-qem-dithered-gradient-diagnostic-v1",
        "status": "pass_diagnostic" if passed else "fail_diagnostic",
        "protocol_sha256": digest(PROTOCOL),
        "runner_sha256": digest(Path(__file__)),
        "input_receipt_hashes": hashes,
        "fsr_module_sha256": digest(TOOLS / "fsr1_mobile_torch.py"),
        "renderer_binary_sha256": EXPECTED_RENDERER_SHA,
        "arm": ARM,
        "direction_count": len(per_direction),
        "training_views": list(VIEWS),
        "nontraining_views_read": [],
        "dither": {"replicates": DITHERS, "antitheticPairs": DITHERS // 2,
                   "rangeLsb": [-0.5, 0.5], "baseSeed": base_seed,
                   "inputLsb": lsb},
        "baseline": {"rho": rho_base, "signAgreement": sign_base,
                     "gradientSeconds": baseline_seconds},
        "dithered": {"rho": rho_dither, "bootstrap95Lower": lower_dither,
                     "signAgreement": sign_dither, "gradientSeconds": gradient_seconds,
                     "eightGradientCostRatio": cost_ratio,
                     "pairedRhoDelta95Lower": delta_rho_lower},
        "thresholds": thresholds,
        "decision": ("a fresh five-arm directional gate is eligible for a new protocol"
                     if passed else "do not proceed to optimizer updates"),
        "limitations": [
            "one failed arm and reused development asset",
            "training views only; no held-out or image-quality metrics",
            "CPU differentiable FSR transcription; no hardware GPU evidence",
            "passing this diagnostic does not establish a geometry-quality gain or novelty",
        ],
        "directions": per_direction,
    }
    OUT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "status": result["status"],
        "baseline": result["baseline"],
        "dithered": result["dithered"],
        "thresholds": thresholds,
    }, indent=2))


if __name__ == "__main__":
    main()

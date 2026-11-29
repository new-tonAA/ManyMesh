#!/usr/bin/env python3
"""Post-hoc audit of 8-bit sensitivity in the failed FSR1 QEM derivative arm.

Only the eight frozen training views are opened. This diagnostic cannot
attribute the derivative failure to quantization; it measures how much the
captured plus/minus images differ and whether a conservative one-LSB bound can
identify the finite-difference sign.
"""

import hashlib
import json
from pathlib import Path
import platform

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
DIRECTION_RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_direction_gate_20261129.json"
BASE_RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_base_capture_20261129.json"
OUT = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_qem_quantization_diagnostic_20261129.json"
ARM = "crystalline_iceplant_qem_6546"
ASSET = "crystalline_iceplant"
VIEWS = tuple(range(8))
DIRECTIONS = 32


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_rgb(path, expected_sha256):
    path = Path(path)
    if sha256(path) != expected_sha256:
        raise ValueError(f"captured image hash mismatch: {path}")
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB"), dtype=np.int16)
    if rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError(f"invalid RGB image shape: {path}: {rgb.shape}")
    return rgb


def main():
    direction_receipt = json.loads(DIRECTION_RECEIPT.read_text(encoding="utf-8"))
    base_receipt = json.loads(BASE_RECEIPT.read_text(encoding="utf-8"))
    if direction_receipt["status"] != "derivative_gate_fail":
        raise ValueError("expected the frozen failed direction-gate receipt")
    if direction_receipt["training_views"] != list(VIEWS):
        raise ValueError("training view set changed")
    refs = base_receipt["captures"][f"{ASSET}_source_reference"]

    changed_fractions = []
    mean_abs_deltas_lsb = []
    observed_derivatives = []
    derivative_intervals = []
    per_direction = []
    verified_frames = 0

    for direction in range(DIRECTIONS):
        losses = {"plus": [], "minus": []}
        interval_lowers = {"plus": [], "minus": []}
        interval_uppers = {"plus": [], "minus": []}
        channel_changed = []
        channel_abs_delta = []
        for view in VIEWS:
            target = read_rgb(refs["frames"][view], refs["frame_sha256"][view])
            pair = {}
            for sign in ("plus", "minus"):
                key = f"{ARM}_d{direction:02d}_{sign}_fsr"
                capture = direction_receipt["captures"][key]
                output = read_rgb(capture["frames"][view], capture["frame_sha256"][view])
                pair[sign] = output
                verified_frames += 1
                residual_lsb = np.abs(output.astype(np.float64) - target.astype(np.float64))
                losses[sign].append(float(np.mean(residual_lsb ** 2) / (255.0 ** 2)))
                # Conservative bound: both the decoded output and target may
                # differ from an unquantized value by up to half an LSB.
                interval_lowers[sign].append(float(
                    np.mean(np.maximum(residual_lsb - 1.0, 0.0) ** 2) / (255.0 ** 2)))
                interval_uppers[sign].append(float(
                    np.mean((residual_lsb + 1.0) ** 2) / (255.0 ** 2)))
            delta = np.abs(pair["plus"] - pair["minus"])
            channel_changed.append(float(np.mean(delta != 0)))
            channel_abs_delta.append(float(np.mean(delta)))

        epsilon = float(direction_receipt["arm_results"][ARM]["directions"][direction]["epsilon"])
        plus_loss = float(np.mean(losses["plus"]))
        minus_loss = float(np.mean(losses["minus"]))
        observed = (plus_loss - minus_loss) / (2.0 * epsilon)
        lower = (float(np.mean(interval_lowers["plus"])) -
                 float(np.mean(interval_uppers["minus"]))) / (2.0 * epsilon)
        upper = (float(np.mean(interval_uppers["plus"])) -
                 float(np.mean(interval_lowers["minus"]))) / (2.0 * epsilon)
        frozen = direction_receipt["arm_results"][ARM]["directions"][direction]
        if abs(observed - frozen["training_actual_derivative"]) > 2e-8:
            raise ValueError(f"recomputed derivative disagrees with frozen receipt at direction {direction}")

        changed = float(np.mean(channel_changed))
        mean_delta = float(np.mean(channel_abs_delta))
        ambiguous = lower <= 0.0 <= upper
        changed_fractions.append(changed)
        mean_abs_deltas_lsb.append(mean_delta)
        observed_derivatives.append(observed)
        derivative_intervals.append((lower, upper))
        per_direction.append({
            "direction": direction,
            "epsilon": epsilon,
            "predicted_derivative": float(frozen["training_predicted_derivative"]),
            "recomputed_actual_derivative": observed,
            "fraction_changed_rgb_channels_plus_minus": changed,
            "mean_absolute_plus_minus_difference_lsb": mean_delta,
            "one_lsb_derivative_interval": [lower, upper],
            "one_lsb_bound_sign_ambiguous": ambiguous,
        })

    receipt = {
        "schema": "manymesh-fsr1-qem-quantization-diagnostic-v1",
        "status": "posthoc_training_view_diagnostic",
        "asset": ASSET,
        "arm": ARM,
        "views_opened": list(VIEWS),
        "views_8_to_11_opened": False,
        "direction_count": DIRECTIONS,
        "verified_candidate_images": verified_frames,
        "verified_reference_images": len(VIEWS),
        "direction_receipt_sha256": sha256(DIRECTION_RECEIPT),
        "base_receipt_sha256": sha256(BASE_RECEIPT),
        "script_sha256": sha256(Path(__file__)),
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "pillow_version": Image.__version__ if hasattr(Image, "__version__") else None,
        "summary": {
            "median_fraction_changed_rgb_channels": float(np.median(changed_fractions)),
            "p10_fraction_changed_rgb_channels": float(np.quantile(changed_fractions, 0.1)),
            "p90_fraction_changed_rgb_channels": float(np.quantile(changed_fractions, 0.9)),
            "directions_below_1pct_changed_rgb_channels": int(np.sum(np.asarray(changed_fractions) < 0.01)),
            "median_mean_abs_plus_minus_difference_lsb": float(np.median(mean_abs_deltas_lsb)),
            "minimum_mean_abs_plus_minus_difference_lsb": float(np.min(mean_abs_deltas_lsb)),
            "maximum_mean_abs_plus_minus_difference_lsb": float(np.max(mean_abs_deltas_lsb)),
            "median_abs_observed_loss_derivative": float(np.median(np.abs(observed_derivatives))),
            "directions_sign_ambiguous_under_conservative_one_lsb_bound": int(
                sum(lower <= 0.0 <= upper for lower, upper in derivative_intervals)),
        },
        "interpretation": (
            "Captured plus/minus FSR images often differ by much less than one "
            "8-bit code value on average. A conservative one-LSB uncertainty "
            "bound makes every QEM direction sign ambiguous, so this audit "
            "cannot attribute the failed derivative gate to quantization."
        ),
        "limitations": [
            "Post-hoc diagnostic; it does not change the frozen derivative gate.",
            "Only reused-asset training views 0-7 were opened.",
            "The one-LSB interval is conservative and is not an estimate of actual renderer noise.",
            "No geometry quality or held-out metric was scored.",
        ],
        "directions": per_direction,
    }
    OUT.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt["summary"], indent=2))
    print(f"output: {OUT.relative_to(ROOT)}")
    print(f"output_sha256: {sha256(OUT)}")


if __name__ == "__main__":
    main()

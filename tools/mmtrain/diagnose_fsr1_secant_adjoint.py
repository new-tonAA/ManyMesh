#!/usr/bin/env python3
"""Post-hoc diagnostic of midpoint and endpoint-averaged FSR adjoints."""

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.stats import spearmanr
import torch

from fsr1_mobile_torch import fsr1_mobile


ROOT = Path(__file__).resolve().parents[2]
SCORE = ROOT / "tools/mmtrain/filament_fsr1_geometry_direction_gradient_20261128_v2_corrected.json"
AUDIT = ROOT / "tools/mmtrain/filament_fsr1_geometry_direction_gradient_20261128_v2_corrected_IMAGES.json"
OUT = ROOT / "tools/mmtrain/filament_fsr1_secant_adjoint_diagnostic_20261128.json"
REFERENCE = ROOT / "out/filament-fsr1-quality-640x360-replay-20261128/crystalline_iceplant/distance_3.3r/reference_msaa4"


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_image(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0


def image_gradient(value, target):
    x = torch.tensor(value, dtype=torch.float32, requires_grad=True)
    y = torch.from_numpy(target)
    loss = torch.mean((fsr1_mobile(x) - y) ** 2)
    gradient, = torch.autograd.grad(loss, x)
    return gradient.detach().numpy()


def predict(gradient, plus, minus, epsilon):
    tangent = (plus - minus) / (2.0 * epsilon)
    return float(np.sum(gradient * tangent))


def stats(predicted, measured):
    predicted = np.asarray(predicted, dtype=np.float64)
    measured = np.asarray(measured, dtype=np.float64)
    nonzero = (np.abs(predicted) > 1e-12) & (np.abs(measured) > 1e-12)
    return {"spearman_rho": float(spearmanr(predicted, measured).statistic),
            "sign_agreement": float(np.mean(np.sign(predicted[nonzero]) ==
                                             np.sign(measured[nonzero]))) if np.any(nonzero) else 0.0,
            "nonzero_count": int(np.sum(nonzero)),
            "median_absolute_error": float(np.median(np.abs(predicted - measured)))}


def main():
    torch.set_num_threads(2)
    score = json.loads(SCORE.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    if audit.get("status") != "audit_pass":
        raise ValueError("perturbed images and camera poses did not pass audit")
    references = [read_image(REFERENCE / f"frame_v{i:02d}.png") for i in range(12)]
    rows = []
    for direction in score["directions"]:
        epsilon = direction["epsilon"]
        projections = {name: [] for name in ("base_gradient", "midpoint_gradient",
                                             "endpoint_average_gradient", "cpu_secant")}
        for view in range(12):
            endpoints = {}
            for sign in ("plus", "minus"):
                path = direction["captures"][sign]["input_run"]["frames"][view]
                endpoints[sign] = read_image(ROOT / path.removeprefix("/mnt/e/ManyMesh/"))
            plus, minus = endpoints["plus"], endpoints["minus"]
            midpoint = 0.5 * (plus + minus)
            base = 0.5 * (plus + minus)  # symmetric midpoint in captured input space
            target = references[view]
            midpoint_gradient = image_gradient(midpoint, target)
            plus_gradient = image_gradient(plus, target)
            minus_gradient = image_gradient(minus, target)
            projections["midpoint_gradient"].append(
                predict(midpoint_gradient, plus, minus, epsilon))
            projections["endpoint_average_gradient"].append(
                predict(0.5 * (plus_gradient + minus_gradient), plus, minus, epsilon))
            # The original baseline is not the arithmetic endpoint midpoint.
            base_path = ROOT / "out/fsr1-mobile-forward-preflight-20261128/crystalline_iceplant/distance_3.3r/native_input_postprocess1" / f"frame_v{view:02d}.png"
            base_image = read_image(base_path)
            base_gradient = image_gradient(base_image, target)
            projections["base_gradient"].append(
                predict(base_gradient, plus, minus, epsilon))
            cpu_secant = ((direction["views"][view]["losses"]["plus"] -
                           direction["views"][view]["losses"]["minus"]) /
                          (2.0 * epsilon))
            projections["cpu_secant"].append(cpu_secant)

        measured = float(direction["measured_derivative"])
        row = {"direction": direction["index"], "measured_filament_derivative": measured,
               "predictions": {name: float(np.mean(values))
                               for name, values in projections.items()}}
        rows.append(row)
        print(f"direction {direction['index'] + 1:02d}/32: "
              f"base={row['predictions']['base_gradient']:.5g} "
              f"mid={row['predictions']['midpoint_gradient']:.5g} "
              f"end={row['predictions']['endpoint_average_gradient']:.5g} "
              f"cpuFD={row['predictions']['cpu_secant']:.5g} "
              f"actual={measured:.5g}", flush=True)

    actual = [row["measured_filament_derivative"] for row in rows]
    summary = {}
    for name in ("base_gradient", "midpoint_gradient", "endpoint_average_gradient", "cpu_secant"):
        summary[name] = stats([row["predictions"][name] for row in rows], actual)
    output = {"status": "diagnostic_complete",
              "interpretation": "post-hoc comparison of gradient sampling locations; diagnostic only, no pass/fail gate",
              "score_receipt_sha256": digest(SCORE), "image_audit_sha256": digest(AUDIT),
              "module_sha256": digest(ROOT / "tools/mmtrain/fsr1_mobile_torch.py"),
              "runner_sha256": digest(Path(__file__)), "view_count": 12,
              "direction_count": len(rows), "summary_vs_filament": summary,
              "directions": rows,
              "limitations": ["same asset, views, and perturbation directions as the failed screen",
                              "post-hoc diagnostic; it does not qualify a method",
                              "input and output captures are 8-bit PNGs",
                              "actual renderer is Vulkan llvmpipe"]}
    OUT.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

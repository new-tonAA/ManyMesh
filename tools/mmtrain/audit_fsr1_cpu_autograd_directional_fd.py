#!/usr/bin/env python3
"""Diagnostic: compare FSR autograd with finite differences of the same CPU operator."""

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.stats import spearmanr
import torch

from fsr1_mobile_torch import fsr1_mobile


ROOT = Path(__file__).resolve().parents[2]
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_geometry_direction_gradient_20261128_v2_corrected.json"
IMAGE_AUDIT = ROOT / "tools/mmtrain/filament_fsr1_geometry_direction_gradient_20261128_v2_corrected_IMAGES.json"
BASE_INPUT = ROOT / "out/fsr1-mobile-forward-preflight-20261128/crystalline_iceplant/distance_3.3r/native_input_postprocess1"
REFERENCE = ROOT / "out/filament-fsr1-quality-640x360-replay-20261128/crystalline_iceplant/distance_3.3r/reference_msaa4"
OUT = ROOT / "tools/mmtrain/filament_fsr1_cpu_autograd_directional_fd_20261128.json"


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def image(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0


def main():
    torch.set_num_threads(2)
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    artifact_audit = json.loads(IMAGE_AUDIT.read_text(encoding="utf-8"))
    if artifact_audit.get("status") != "audit_pass":
        raise ValueError("the perturbed image/camera artifact audit did not pass")
    directions = receipt["directions"]
    views = 12
    base = [image(BASE_INPUT / f"frame_v{i:02d}.png") for i in range(views)]
    targets = [image(REFERENCE / f"frame_v{i:02d}.png") for i in range(views)]
    gradients = []
    for view in range(views):
        x = torch.tensor(base[view], dtype=torch.float32, requires_grad=True)
        target = torch.from_numpy(targets[view])
        loss = torch.mean((fsr1_mobile(x) - target) ** 2)
        grad, = torch.autograd.grad(loss, x)
        gradients.append(grad.detach().numpy())

    rows = []
    for direction in directions:
        index = direction["index"]
        epsilon = direction["epsilon"]
        predicted_views, cpu_fd_views = [], []
        for view in range(views):
            endpoint_images = {}
            endpoint_losses = {}
            for sign in ("plus", "minus"):
                value = direction["captures"][sign]["input_run"]["frames"][view]
                path = ROOT / value.removeprefix("/mnt/e/ManyMesh/")
                endpoint = image(path)
                endpoint_images[sign] = endpoint
                with torch.no_grad():
                    output = fsr1_mobile(torch.from_numpy(endpoint.copy()))
                    loss = torch.mean((output - torch.from_numpy(targets[view])) ** 2)
                endpoint_losses[sign] = float(loss.item())
            tangent = (endpoint_images["plus"] - endpoint_images["minus"]) / (2.0 * epsilon)
            predicted = float(np.sum(gradients[view] * tangent))
            finite_difference = ((endpoint_losses["plus"] - endpoint_losses["minus"]) /
                                 (2.0 * epsilon))
            predicted_views.append(predicted)
            cpu_fd_views.append(finite_difference)
        rows.append({"direction": index,
                     "autograd_mean_over_views": float(np.mean(predicted_views)),
                     "cpu_finite_difference_mean_over_views": float(np.mean(cpu_fd_views)),
                     "views": [{"view": view, "autograd": predicted_views[view],
                                "cpu_finite_difference": cpu_fd_views[view]}
                               for view in range(views)]})
        print(f"direction {index + 1:02d}/{len(directions)}: "
              f"AD={rows[-1]['autograd_mean_over_views']:.6g} "
              f"CPU-FD={rows[-1]['cpu_finite_difference_mean_over_views']:.6g}",
              flush=True)

    ad = np.asarray([r["autograd_mean_over_views"] for r in rows])
    fd = np.asarray([r["cpu_finite_difference_mean_over_views"] for r in rows])
    rho = float(spearmanr(ad, fd).statistic)
    nonzero = (np.abs(ad) > 1e-12) & (np.abs(fd) > 1e-12)
    sign = float(np.mean(np.sign(ad[nonzero]) == np.sign(fd[nonzero]))) if np.any(nonzero) else 0.0
    out = {"status": "diagnostic_complete",
           "interpretation": "autograd vs centered finite differences of the same CPU FSR implementation; diagnostic only, no pass/fail gate",
           "gradient_screen_receipt_sha256": digest(RECEIPT),
           "image_audit_sha256": digest(IMAGE_AUDIT),
           "module_sha256": digest(ROOT / "tools/mmtrain/fsr1_mobile_torch.py"),
           "runner_sha256": digest(Path(__file__)),
           "summary": {"direction_count": len(rows), "spearman_rho": rho,
                       "sign_agreement": sign, "nonzero_count": int(np.sum(nonzero))},
           "directions": rows,
           "limitations": ["input endpoints are quantized 8-bit PNGs",
                           "finite perturbations can cross FSR gather and edge-classification branches",
                           "does not compare to actual Filament output derivatives"]}
    OUT.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(json.dumps(out["summary"], indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Check whether the CPU FSR autograd derivative matches infinitesimal input steps."""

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
BASE = ROOT / "out/fsr1-mobile-forward-preflight-20261128/crystalline_iceplant/distance_3.3r/native_input_postprocess1"
REFERENCE = ROOT / "out/filament-fsr1-quality-640x360-replay-20261128/crystalline_iceplant/distance_3.3r/reference_msaa4"
OUT = ROOT / "tools/mmtrain/filament_fsr1_cpu_autograd_local_step_sweep_20261128.json"
SCALES = (1.0, 0.1, 0.01, 0.001, 0.0001)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_image(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0


def loss(image, target):
    return torch.mean((fsr1_mobile(image) - target) ** 2)


def main():
    torch.set_num_threads(2)
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    audit = json.loads(IMAGE_AUDIT.read_text(encoding="utf-8"))
    if audit.get("status") != "audit_pass":
        raise ValueError("image/camera audit did not pass")
    targets = [torch.from_numpy(read_image(REFERENCE / f"frame_v{i:02d}.png"))
               for i in range(12)]
    bases = [torch.from_numpy(read_image(BASE / f"frame_v{i:02d}.png"))
             for i in range(12)]
    rows = []
    for direction in receipt["directions"]:
        per_scale = {scale: {"ad": [], "fd": []} for scale in SCALES}
        for view in range(12):
            endpoint = {}
            for sign in ("plus", "minus"):
                path = direction["captures"][sign]["input_run"]["frames"][view]
                path = ROOT / path.removeprefix("/mnt/e/ManyMesh/")
                endpoint[sign] = torch.from_numpy(read_image(path))
            tangent = 0.5 * (endpoint["plus"] - endpoint["minus"])
            x = bases[view].detach().clone().requires_grad_(True)
            base_loss = loss(x, targets[view])
            grad, = torch.autograd.grad(base_loss, x)
            for scale in SCALES:
                ad = float(torch.sum(grad * tangent).detach().item())
                with torch.no_grad():
                    plus = loss(bases[view] + scale * tangent, targets[view])
                    minus = loss(bases[view] - scale * tangent, targets[view])
                fd = float(((plus - minus) / (2.0 * scale)).item())
                per_scale[scale]["ad"].append(ad)
                per_scale[scale]["fd"].append(fd)
        scale_rows = []
        for scale in SCALES:
            ad = float(np.mean(per_scale[scale]["ad"]))
            fd = float(np.mean(per_scale[scale]["fd"]))
            scale_rows.append({"scale": scale, "autograd": ad,
                               "cpu_finite_difference": fd})
        rows.append({"direction": direction["index"], "scales": scale_rows})
        print(f"direction {direction['index'] + 1:02d}/{len(receipt['directions'])} "
              f"t=1 AD={scale_rows[0]['autograd']:.6g} "
              f"FD={scale_rows[0]['cpu_finite_difference']:.6g} "
              f"t=1e-4 FD={scale_rows[-1]['cpu_finite_difference']:.6g}", flush=True)

    summary = []
    for scale_index, scale in enumerate(SCALES):
        ad = np.asarray([row["scales"][scale_index]["autograd"] for row in rows])
        fd = np.asarray([row["scales"][scale_index]["cpu_finite_difference"] for row in rows])
        summary.append({"scale": scale,
                        "spearman_rho": float(spearmanr(ad, fd).statistic),
                        "sign_agreement": float(np.mean(np.sign(ad) == np.sign(fd))),
                        "median_abs_difference": float(np.median(np.abs(ad - fd)))})
    output = {"status": "diagnostic_complete",
              "interpretation": "step-size diagnostic on the same CPU operator; no pass/fail gate",
              "gradient_receipt_sha256": digest(RECEIPT),
              "image_audit_sha256": digest(IMAGE_AUDIT),
              "module_sha256": digest(ROOT / "tools/mmtrain/fsr1_mobile_torch.py"),
              "runner_sha256": digest(Path(__file__)),
              "scales": list(SCALES), "summary": summary, "directions": rows,
              "limitations": ["base and geometry endpoints come from 8-bit PNGs",
                              "this tests only the CPU FSR operator's local input derivative",
                              "it does not establish geometry-gradient fidelity"]}
    OUT.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

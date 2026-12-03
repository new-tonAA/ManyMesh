#!/usr/bin/env python3
"""Score a small rendered reference/candidate quality curve."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from gray_flip import gray_flip  # noqa: E402


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def face_count(path):
    with path.open("rb") as stream:
        header = stream.read(1 << 20)
    marker = b"end_header"
    end = header.find(marker)
    if end < 0:
        return None
    text = header[:end].decode("ascii", errors="replace")
    match = re.search(r"^element face (\d+)$", text, re.MULTILINE)
    return int(match.group(1)) if match else None


def image(path):
    value = np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)
    if value.ndim != 3 or value.shape[2] != 3:
        raise ValueError(f"expected RGB image: {path}")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--candidate", action="append", required=True,
                        metavar="LABEL=PNG:PLY")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    reference = image(args.reference)
    rows = []
    for value in args.candidate:
        try:
            label, payload = value.split("=", 1)
            png_path, ply_path = payload.split(":", 1)
        except ValueError as error:
            raise ValueError(f"candidate must be LABEL=PNG:PLY, got {value}") from error
        candidate = image(Path(png_path))
        if candidate.shape != reference.shape:
            raise ValueError(f"image shape mismatch for {label}")
        ref_float = reference.astype(np.float64) / 255.0
        cand_float = candidate.astype(np.float64) / 255.0
        difference = ref_float - cand_float
        mse = float(np.mean(difference * difference))
        psnr = float(10.0 * np.log10(1.0 / mse)) if mse else float("inf")
        ref_coverage = np.any(reference > 3, axis=2)
        cand_coverage = np.any(candidate > 3, axis=2)
        rows.append({
            "label": label,
            "faces": face_count(Path(ply_path)),
            "psnr_db": psnr,
            "ssim": float(structural_similarity(ref_float, cand_float,
                                                 channel_axis=2, data_range=1.0)),
            "ldr_flip": gray_flip(reference, candidate),
            "silhouette_xor_fraction": float(np.mean(ref_coverage != cand_coverage)),
            "mae": float(np.mean(np.abs(difference))),
            "png_sha256": sha256(Path(png_path)),
            "mesh_sha256": sha256(Path(ply_path)),
        })
    report = {
        "status": "software_quality_curve",
        "reference": {"png": str(args.reference), "sha256": sha256(args.reference),
                      "shape": list(reference.shape)},
        "candidates": rows,
        "limitations": [
            "single fixed camera and development asset",
            "Vulkan llvmpipe software rendering; no hardware cost or mobile result",
            "quality curve is not held-out evidence and does not establish a method win",
        ],
        "script_sha256": sha256(Path(__file__)),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "candidates": rows}, indent=2))


if __name__ == "__main__":
    main()

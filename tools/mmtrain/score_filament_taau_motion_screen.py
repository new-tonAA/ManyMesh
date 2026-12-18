#!/usr/bin/env python3
"""Score matched frames from the Filament moving-camera TAAU screen."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
import flip_evaluator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmmetrics"))
from compare import metric_row  # noqa: E402


ARMS = (
    "source-msaa4", "meshopt-msaa4", "manymesh-msaa4",
    "source-taau075", "meshopt-taau075", "manymesh-taau075",
)
PAIRS = {
    "meshopt-msaa4": "source-msaa4",
    "manymesh-msaa4": "source-msaa4",
    "source-taau075": "source-msaa4",
    "meshopt-taau075": "source-taau075",
    "manymesh-taau075": "source-taau075",
}
CROSS_OPERATOR_PAIRS = {
    "meshopt-taau075-vs-source-msaa4": ("source-msaa4", "meshopt-taau075"),
    "manymesh-taau075-vs-source-msaa4": ("source-msaa4", "manymesh-taau075"),
}


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def load_frames(root: Path) -> dict[str, list[Path]]:
    result = {}
    for arm in ARMS:
        frames = sorted((root / arm).glob("frame_v00_j*.png"))
        if len(frames) != 48:
            raise ValueError(f"{arm}: expected 48 camera samples, found {len(frames)}")
        result[arm] = frames
    camera_hashes = {digest(root / arm / "cameras.txt") for arm in ARMS}
    if len(camera_hashes) != 1:
        raise ValueError("camera manifests differ between arms")
    return result


def score_pair(frames: dict[str, list[Path]], reference_arm: str,
               candidate_arm: str) -> dict[str, object]:
    rows = []
    for reference_path, candidate_path in zip(frames[reference_arm], frames[candidate_arm]):
        with Image.open(reference_path) as image:
            reference = np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0
        with Image.open(candidate_path) as image:
            candidate = np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0
        if reference.shape != candidate.shape:
            raise ValueError(f"image-size mismatch: {reference_path}, {candidate_path}")
        row = metric_row(reference, candidate)
        _, flip_mean, _ = flip_evaluator.evaluate(
            reference.astype(np.float32), candidate.astype(np.float32), "LDR",
            inputsRGB=True, applyMagma=False, parameters={"ppd": 67.0})
        row["ldr_flip"] = float(flip_mean)
        rows.append(row)
    psnr = np.asarray([row["psnr_db"] for row in rows], dtype=np.float64)
    ssim = np.asarray([row["ssim"] for row in rows], dtype=np.float64)
    flip = np.asarray([row["ldr_flip"] for row in rows], dtype=np.float64)
    return {
        "reference": reference_arm,
        "candidate": candidate_arm,
        "frames": len(rows),
        "mean_psnr_db": float(np.mean(psnr)),
        "median_psnr_db": float(np.median(psnr)),
        "p05_psnr_db": float(np.percentile(psnr, 5)),
        "min_psnr_db": float(np.min(psnr)),
        "mean_ssim": float(np.mean(ssim)),
        "median_ssim": float(np.median(ssim)),
        "mean_ldr_flip": float(np.mean(flip)),
        "median_ldr_flip": float(np.median(flip)),
        "p95_ldr_flip": float(np.percentile(flip, 95)),
        "per_frame": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    capture_root = args.capture_root.resolve()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    frames = load_frames(capture_root)
    results = {
        "capture_root": str(capture_root),
        "camera_manifest_sha256": digest(capture_root / "source-msaa4/cameras.txt"),
        "metric_protocol": "8-bit sRGB PSNR, mean Gaussian-window SSIM, and LDR-FLIP at 67 pixels/degree; paired by camera-path sample",
        "operator_matched": {
            arm: score_pair(frames, reference, arm)
            for arm, reference in PAIRS.items()
        },
        "cross_operator_against_source_msaa4": {
            name: score_pair(frames, reference, candidate)
            for name, (reference, candidate) in CROSS_OPERATOR_PAIRS.items()
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    for arm, row in results["operator_matched"].items():
        print(f"{arm}: PSNR {row['mean_psnr_db']:.4f} dB, SSIM {row['mean_ssim']:.6f}, "
              f"FLIP {row['mean_ldr_flip']:.7f}")
    for name, row in results["cross_operator_against_source_msaa4"].items():
        print(f"{name}: PSNR {row['mean_psnr_db']:.4f} dB, SSIM {row['mean_ssim']:.6f}, "
              f"FLIP {row['mean_ldr_flip']:.7f}")


if __name__ == "__main__":
    main()

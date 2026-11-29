#!/usr/bin/env python3
"""Render and score one matched shared-parent alternative through Filament FSR1."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from flip_evaluator import evaluate as flip_evaluate  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_rgb(path: Path, width: int, height: int) -> np.ndarray:
    with Image.open(path) as image:
        if image.size != (width, height):
            raise ValueError(f"expected {width}x{height}: {path} has {image.size}")
        return np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0


def metrics(reference: Path, candidate: Path, width: int, height: int) -> dict:
    ref = read_rgb(reference, width, height)
    got = read_rgb(candidate, width, height)
    mse = float(np.mean(np.square(ref - got)))
    _, ssim_map = structural_similarity(ref, got, channel_axis=2,
                                        data_range=1.0, full=True)
    _, flip_mean, _ = flip_evaluate(
        str(reference), str(candidate), "LDR", inputsRGB=True,
        applyMagma=False, computeMeanError=True, parameters={"ppd": 67.0})
    ref_mask = np.max(ref, axis=2) > (8.0 / 255.0)
    got_mask = np.max(got, axis=2) > (8.0 / 255.0)
    return {"psnrDb": 120.0 if mse == 0 else 10.0 * math.log10(1.0 / mse),
            "ssim": float(ssim_map.mean()), "ldrFlip": float(flip_mean),
            "silhouetteXorFraction": float(np.mean(ref_mask != got_mask))}


def run(args: argparse.Namespace) -> None:
    args.out.mkdir(parents=True, exist_ok=True)
    width, height = args.width, args.height
    center = np.asarray(args.target, dtype=np.float64)
    camera_radius = args.camera_radius
    variants = {"sourceReference": args.source,
                "nativeFullMsaa": args.native,
                "alternativeFullMsaa": args.alternative,
                "nativeFsr": args.native,
                "alternativeFsr": args.alternative}
    records = []
    outputs: dict[tuple[int, str], Path] = {}
    for view_index in range(args.views):
        angle = 2.0 * math.pi * view_index / args.views
        eye = center + camera_radius * np.array([math.sin(angle), 0.0, math.cos(angle)])
        eye_arg = ",".join(f"{value:.9g}" for value in eye)
        target_arg = ",".join(f"{value:.9g}" for value in center)
        for name, mesh in variants.items():
            mode = "fsr" if name.endswith("Fsr") else "full"
            image = args.out / f"{name}_v{view_index:02d}.png"
            camera = args.out / f"{name}_v{view_index:02d}_camera.txt"
            log = args.out / f"{name}_v{view_index:02d}.log"
            command = [str(args.bench), "--headless", "--api=vulkan",
                       "--window-size", f"{width}x{height}",
                       "--fixed-timestep", "0.0166667", "--out", str(image),
                       "--eye", eye_arg, "--target", target_arg,
                       "--warmup", "0", "--measure", "1",
                       "--camera-out", str(camera), "--no-shadows", "--msaa", "4"]
            if mode == "fsr":
                command.append("--fsr-upscale")
            command.append(str(mesh))
            start = time.perf_counter()
            result = subprocess.run(command, text=True, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, timeout=300,
                                    cwd=args.source_checkout)
            elapsed = time.perf_counter() - start
            log.write_text(result.stdout, encoding="utf-8", newline="\n")
            if result.returncode or not image.is_file() or not camera.is_file():
                raise RuntimeError(f"renderer failed ({result.returncode}): {command}\n{result.stdout[-3000:]}")
            read_rgb(image, width, height)
            outputs[(view_index, name)] = image
            records.append({"view": view_index, "angleRadians": angle,
                            "arm": name, "mode": mode,
                            "meshSha256": sha256(mesh),
                            "image": str(image.resolve()), "imageSha256": sha256(image),
                            "cameraSha256": sha256(camera),
                            "elapsedWallSeconds": elapsed,
                            "workingDirectory": str(args.source_checkout),
                            "command": command, "log": str(log.resolve())})
            print(f"view={view_index} arm={name} elapsed={elapsed:.3f}s", flush=True)

    score_rows = []
    for view_index in range(args.views):
        reference = outputs[(view_index, "sourceReference")]
        row = {"view": view_index, "angleRadians": 2.0 * math.pi * view_index / args.views,
               "metrics": {}}
        for name in ("nativeFullMsaa", "alternativeFullMsaa", "nativeFsr", "alternativeFsr"):
            row["metrics"][name] = metrics(reference, outputs[(view_index, name)], width, height)
        row["alternativeMinusNativeFsr"] = {
            key: row["metrics"]["alternativeFsr"][key] - row["metrics"]["nativeFsr"][key]
            for key in ("psnrDb", "ssim", "ldrFlip", "silhouetteXorFraction")}
        row["alternativeMinusNativeFullMsaa"] = {
            key: row["metrics"]["alternativeFullMsaa"][key] - row["metrics"]["nativeFullMsaa"][key]
            for key in ("psnrDb", "ssim", "ldrFlip", "silhouetteXorFraction")}
        row["fsrInteraction"] = {
            key: row["alternativeMinusNativeFsr"][key] - row["alternativeMinusNativeFullMsaa"][key]
            for key in ("psnrDb", "ssim", "ldrFlip", "silhouetteXorFraction")}
        score_rows.append(row)

    fsr_deltas = [row["alternativeMinusNativeFsr"] for row in score_rows]
    mean = {key: float(np.mean([row[key] for row in fsr_deltas]))
            for key in ("psnrDb", "ssim", "ldrFlip", "silhouetteXorFraction")}
    positive_psnr = sum(row["psnrDb"] > 0 for row in fsr_deltas)
    worst_psnr = min(row["psnrDb"] for row in fsr_deltas)
    gate = (mean["psnrDb"] >= 0.25 and positive_psnr >= 6 and worst_psnr >= -0.10
            and mean["ssim"] >= -0.001 and mean["ldrFlip"] <= 0.0001)
    receipt = {
        "status": "pass_development_pair_gate" if gate else "fail_development_pair_gate",
        "scope": "one reused Shapes asset; one pre-existing same-child parent alternative; software Vulkan output",
        "hardwareEvidence": False,
        "settings": {"api": "vulkan", "width": width, "height": height,
                     "msaaSamples": 4, "fsr": "Filament fixed-half-resolution EASU+RCAS",
                     "views": args.views, "cameraTarget": center.tolist(),
                     "cameraRadius": camera_radius, "noShadows": True},
        "sourceCheckout": str(args.source_checkout),
        "sourceCommit": subprocess.run(["git", "rev-parse", "HEAD"],
                                        cwd=args.source_checkout, text=True,
                                        stdout=subprocess.PIPE, check=True).stdout.strip(),
        "hashes": {"bench": sha256(args.bench), "source": sha256(args.source),
                   "native": sha256(args.native), "alternative": sha256(args.alternative),
                   "runner": sha256(Path(__file__))},
        "captureRecords": records,
        "perViewScores": score_rows,
        "fsrAggregateAlternativeMinusNative": mean,
        "positivePsnrViews": positive_psnr,
        "worstPsnrViewDeltaDb": worst_psnr,
        "gate": {"meanPsnrDbAtLeast": 0.25, "positivePsnrViewsAtLeast": 6,
                 "worstViewPsnrDbAtLeast": -0.10, "meanSsimAtLeast": -0.001,
                 "meanFlipAtMost": 0.0001, "passed": gate},
    }
    out = args.out / "result.json"
    out.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "aggregate": mean,
                      "positivePsnrViews": positive_psnr,
                      "worstPsnrViewDeltaDb": worst_psnr, "result": str(out.resolve())}, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--alternative", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source-checkout", type=Path, default=Path("/root/ManyMesh-current"))
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=360)
    parser.add_argument("--views", type=int, default=8)
    parser.add_argument("--target", type=float, nargs=3, default=(0.0, 3.0, -4.0))
    parser.add_argument("--camera-radius", type=float, default=14.5553688348)
    args = parser.parse_args()
    run(args)


if __name__ == "__main__":
    main()

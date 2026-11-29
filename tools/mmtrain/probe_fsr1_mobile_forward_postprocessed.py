#!/usr/bin/env python3
"""Compare the CPU PyTorch FSR1 mobile path to frozen Filament captures."""

import hashlib
import json
import math
from pathlib import Path
import platform
import time

import numpy as np
from PIL import Image
import torch
from skimage.metrics import structural_similarity

from fsr1_mobile_torch import fsr1_mobile


ROOT = Path(__file__).resolve().parents[2]
ASSET = "crystalline_iceplant"
DISTANCE = "distance_3.3r"
REPLAY = ROOT / "out/filament-fsr1-quality-640x360-replay-20261128"
CAPTURE = ROOT / "out/fsr1-mobile-forward-preflight-20261128"
NATIVE = CAPTURE / ASSET / DISTANCE / "native_input_postprocess1"
FSR = REPLAY / ASSET / DISTANCE / "manymesh_fsr1"
OUT = CAPTURE / "cpu_forward_postprocessed"
RECEIPT = ROOT / "tools/mmtrain/FILAMENT_FSR1_MOBILE_CPU_FORWARD_POSTPROCESSED_20261128.json"
RUNNER = Path(__file__).resolve()
MODULE = RUNNER.with_name("fsr1_mobile_torch.py")
SHADER_FILES = [
    ROOT / "filament/src/materials/fsr/ffx_fsr1_mobile.fs",
    ROOT / "filament/src/materials/fsr/fsr_easu_mobile.mat",
    ROOT / "filament/src/materials/fsr/fsr_rcas.mat",
    ROOT / "filament/src/PostProcessManager.cpp",
    ROOT / "samples/mm_bench.cpp",
]
BENCH = Path("/root/ManyMesh-build/samples/mm_bench")


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_rgb(path):
    with Image.open(path) as image:
        image = image.convert("RGB")
        return np.asarray(image, dtype=np.float32) / 255.0


def camera_pose_rows(path):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            if len(fields) != 10:
                raise ValueError(f"unexpected camera row in {path}: {line}")
            rows.append(" ".join(fields[:8]))
    return rows


def metrics(reference, candidate):
    delta = reference.astype(np.float64) - candidate.astype(np.float64)
    mse = float(np.mean(delta * delta))
    corr = float(np.corrcoef(reference.reshape(-1), candidate.reshape(-1))[0, 1])
    _, ssim_map = structural_similarity(
        reference, candidate, channel_axis=2, data_range=1.0, full=True)
    return {
        "rmse": math.sqrt(mse),
        "pearson_rgb": corr,
        "psnr_db": 120.0 if mse == 0.0 else 10.0 * math.log10(1.0 / mse),
        "ssim": float(ssim_map.mean()),
    }


def main():
    torch.set_num_threads(2)
    input_cameras = NATIVE / "cameras.txt"
    target_cameras = FSR / "cameras.txt"
    input_pose_rows = camera_pose_rows(input_cameras)
    target_pose_rows = camera_pose_rows(target_cameras)
    if input_pose_rows != target_pose_rows or len(input_pose_rows) != 12:
        raise ValueError("native input and FSR camera poses differ")
    OUT.mkdir(parents=True, exist_ok=False)
    rows = []
    total_forward_seconds = 0.0
    for view in range(12):
        input_path = NATIVE / f"frame_v{view:02d}.png"
        target_path = FSR / f"frame_v{view:02d}.png"
        inp = read_rgb(input_path)
        target = read_rgb(target_path)
        if inp.shape != (180, 320, 3) or target.shape != (360, 640, 3):
            raise ValueError(f"unexpected dimensions for view {view}: {inp.shape}, {target.shape}")
        tensor = torch.from_numpy(inp.copy()).to(dtype=torch.float32)
        started = time.perf_counter()
        with torch.no_grad():
            result = fsr1_mobile(tensor)
        elapsed = time.perf_counter() - started
        total_forward_seconds += elapsed
        candidate = result.detach().cpu().numpy().clip(0.0, 1.0)
        encoded = np.rint(candidate * 255.0).astype(np.uint8)
        output_path = OUT / f"frame_v{view:02d}.png"
        Image.fromarray(encoded, mode="RGB").save(output_path)
        score = metrics(target, encoded.astype(np.float32) / 255.0)
        rows.append({
            "view": view,
            "input_sha256": sha(input_path),
            "target_sha256": sha(target_path),
            "output_sha256": sha(output_path),
            "output_path": str(output_path),
            "forward_seconds": elapsed,
            **score,
        })
        print(f"view {view:02d}: RMSE={score['rmse']:.6f} "
              f"corr={score['pearson_rgb']:.6f} PSNR={score['psnr_db']:.3f} "
              f"SSIM={score['ssim']:.6f} {elapsed:.3f}s", flush=True)

    aggregate = {
        "mean_rmse": float(np.mean([row["rmse"] for row in rows])),
        "max_rmse": float(np.max([row["rmse"] for row in rows])),
        "mean_pearson_rgb": float(np.mean([row["pearson_rgb"] for row in rows])),
        "mean_psnr_db": float(np.mean([row["psnr_db"] for row in rows])),
        "mean_ssim": float(np.mean([row["ssim"] for row in rows])),
    }
    passed = (aggregate["mean_rmse"] <= 0.015 and
              aggregate["mean_pearson_rgb"] >= 0.99 and
              aggregate["max_rmse"] <= 0.03)
    receipt = {
        "schema": 1,
        "status": "scored",
        "decision": "cpu_mobile_fsr_forward_preflight_pass" if passed else
                    "cpu_mobile_fsr_forward_preflight_failed",
        "cohort_role": "single reused development asset; feasibility only",
        "source_revision": __import__("subprocess").run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, text=True,
            stdout=__import__("subprocess").PIPE).stdout.strip(),
        "bench_path": str(BENCH),
        "bench_sha256": sha(BENCH),
        "runner_sha256": sha(RUNNER),
        "module_sha256": sha(MODULE),
        "shader_sha256": {str(path.relative_to(ROOT)): sha(path) for path in SHADER_FILES},
        "camera_sha256": sha(input_cameras),
        "camera_pose_sha256": hashlib.sha256(
            ("\n".join(input_pose_rows) + "\n").encode()).hexdigest(),
        "torch": torch.__version__,
        "python": platform.python_version(),
        "device": "CPU; Vulkan llvmpipe targets from local Filament replay",
        "budget": {"input": [320, 180], "output": [640, 360], "msaa_samples": 4,
                   "quality": "Filament DynamicResolutionOptions::HIGH",
                   "sharpness": 0.9, "views": 12,
                   "input_capture": "mm_bench --postprocess-only; post-processing enabled, no TAA or FSR"},
        "gate": {"mean_rmse_max": 0.015, "mean_pearson_min": 0.99,
                 "per_view_rmse_max": 0.03},
        "aggregate": aggregate,
        "total_forward_seconds": total_forward_seconds,
        "inputs": {"native_camera_sha256": sha(input_cameras),
                   "filament_camera_sha256": sha(target_cameras),
                   "native_camera_pose_sha256": hashlib.sha256(
                       ("\n".join(input_pose_rows) + "\n").encode()).hexdigest(),
                   "filament_camera_pose_sha256": hashlib.sha256(
                       ("\n".join(target_pose_rows) + "\n").encode()).hexdigest()},
        "views": rows,
        "limitations": [
            "input PNGs quantize the internal render target to 8 bits",
            "the 320x180 capture uses a standalone 1.0x-resolution viewport; it matches the FSR half-resolution target size and camera poses, but the exact pre-FSR GPU texture is not exported",
            "single reused asset and reused view set",
            "no hardware GPU or mobile evidence",
            "no geometry-gradient parity against actual Filament",
            "autograd finite differences on this CPU implementation are not an actual-renderer gradient test",
        ],
    }
    RECEIPT.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                       encoding="utf-8", newline="\n")
    print(json.dumps({"decision": receipt["decision"], **aggregate,
                      "total_forward_seconds": total_forward_seconds}, indent=2))


if __name__ == "__main__":
    main()

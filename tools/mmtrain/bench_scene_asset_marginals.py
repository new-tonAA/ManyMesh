#!/usr/bin/env python3
"""Measure scene-level source-to-cluster2 marginal cost per asset.

Every candidate coarse-renders only one asset's instances at authored scale
<= 0.48; all other assets remain source.  The result exposes draw/batching
effects that isolated asset timing cannot predict and is a development receipt
for the quality-constrained cost-aware controller.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from bench_component_gpu import linear_gray_to_srgb, select_adapter
from bench_mixed_scenes import SceneRaster, SceneReference, SCENES, load_asset_buffers
from bench_scale_quality_floor_mix import dense_scale_instances, run_timed, source_plan, split_plan
from bench_sparse_silhouette_guide import score


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", choices=tuple(SCENES), required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--meshes", type=Path, required=True)
    parser.add_argument("--stock", type=Path, required=True)
    parser.add_argument("--shader-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dense-count", type=int, default=200)
    parser.add_argument("--threshold", type=float, default=0.48)
    parser.add_argument("--frames", type=int, default=16)
    parser.add_argument("--batches", type=int, default=2)
    args = parser.parse_args()
    if args.dense_count < 1 or args.frames < 2 or args.batches < 1:
        parser.error("dense-count, frames, and batches must be positive")

    manifest_bytes = args.manifest.read_bytes()
    manifest = json.loads(manifest_bytes)
    stock_bytes = (args.stock / "cluster-cuts.json").read_bytes()
    stock = json.loads(stock_bytes)
    if stock["manifest_sha256"] != hashlib.sha256(manifest_bytes).hexdigest():
        raise ValueError("stock cuts do not match the frozen manifest")
    adapter = select_adapter("Iris(R) Xe", "D3D12")
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    groups = dense_scale_instances(args.scene, args.dense_count)
    eyes = SCENES[args.scene][2]
    assets = tuple(SCENES[args.scene][0])
    raster = SceneRaster(device, 1280, 720, args.shader_root)
    reference = SceneReference(device, 2560, 1440, 1, False)
    buffers = load_asset_buffers(device, args.meshes, manifest, args.stock, stock)
    source, source_transform_buffers = source_plan(device, buffers, groups)
    candidates = {"source": (source, source_transform_buffers)}
    asset_set = set(assets)
    for asset in assets:
        candidates[asset] = split_plan(
            device, buffers, groups, args.threshold, asset_set - {asset})

    rows = {}
    for eye_index, eye in enumerate(eyes):
        raster.camera_at(eye)
        reference.camera_at(eye)
        _, high = reference.run(source, "msaa4", 1, True)
        ref = linear_gray_to_srgb(
            high.reshape(720, 2, 1280, 2).mean(axis=(1, 3)))
        eye_rows = {}
        for name, (plan, _) in candidates.items():
            timing = run_timed(raster, plan, args.frames, args.batches)
            _, image = raster.run(plan, "msaa4", 1, True)
            candidate = linear_gray_to_srgb(image)
            quality = score(ref, candidate)
            eye_rows[name] = {
                **timing,
                "draws": len(plan),
                "quality": quality,
                "silhouette_xor_fraction": float(np.mean(
                    (image > 0) != (high.reshape(720, 2, 1280, 2).mean(axis=(1, 3)) > 0))),
            }
        rows[str(eye_index)] = {"eye": list(eye), "candidates": eye_rows}

    source_rows = [rows[str(i)]["candidates"]["source"] for i in range(len(eyes))]
    aggregate = {}
    for name in candidates:
        values = [rows[str(i)]["candidates"][name] for i in range(len(eyes))]
        aggregate[name] = {
            "draws": sorted({row["draws"] for row in values}),
            "mean_p50_gpu_ms": float(np.mean([row["p50_gpu_ms"] for row in values])),
            "mean_p95_gpu_ms": float(np.mean([row["p95_gpu_ms"] for row in values])),
            "mean_psnr_db": float(np.mean([row["quality"]["psnr_db"] for row in values])),
            "mean_ssim": float(np.mean([row["quality"]["ssim"] for row in values])),
            "mean_ldr_flip": float(np.mean([row["quality"]["flip"] for row in values])),
            "mean_silhouette_xor_fraction": float(np.mean(
                [row["silhouette_xor_fraction"] for row in values])),
        }
    source_aggregate = aggregate["source"]
    marginal = {}
    for asset in assets:
        row = aggregate[asset]
        marginal[asset] = {
            "gpu_delta_ms": row["mean_p50_gpu_ms"] - source_aggregate["mean_p50_gpu_ms"],
            "gpu_delta_percent": 100.0 * (row["mean_p50_gpu_ms"] /
                                           source_aggregate["mean_p50_gpu_ms"] - 1.0),
            "psnr_delta_db": row["mean_psnr_db"] - source_aggregate["mean_psnr_db"],
            "ssim_delta": row["mean_ssim"] - source_aggregate["mean_ssim"],
            "flip_delta": row["mean_ldr_flip"] - source_aggregate["mean_ldr_flip"],
            "silhouette_delta": row["mean_silhouette_xor_fraction"] -
            source_aggregate["mean_silhouette_xor_fraction"],
            "draws": row["draws"],
        }
    report = {
        "status": "scene_asset_marginal_screen",
        "scene": args.scene,
        "instance_count": int(sum(len(values) for values in groups.values())),
        "threshold": args.threshold,
        "manifest": {"path": str(args.manifest), "sha256": sha(args.manifest)},
        "stock": {"path": str(args.stock / "cluster-cuts.json"),
                   "sha256": hashlib.sha256(stock_bytes).hexdigest()},
        "adapter": dict(adapter.info),
        "size": [1280, 720], "reference_size": [2560, 1440],
        "frames": args.frames, "batches": args.batches,
        "eyes": [list(eye) for eye in eyes],
        "protocol": "one asset cluster2 below authored scale threshold; all other assets source",
        "source_reference": "full source, 4x MSAA at 2x resolution, linear-light 2x box",
        "per_eye": rows, "aggregate": aggregate, "marginal": marginal,
        "limitations": [
            "development-only reused assets and fixed camera eyes",
            "marginals are not additive; combined policy must be re-rendered",
            "CPU selection, upload, presentation, and power are excluded",
        ],
        "script_sha256": sha(Path(__file__)),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "marginal": marginal}, indent=2))
    for _, transform_buffers in candidates.values():
        for buffer in transform_buffers:
            buffer.destroy()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Measure isolated source-versus-cluster2 sensitivity for a frozen asset set.

The output is a calibration receipt for the scale/sensitivity mixed-LOD
controller.  It is deliberately separate from the mixed-scene scorer so that
asset exclusions can be derived before the scene result is inspected.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import wgpu

from bench_component_gpu import linear_gray_to_srgb, select_adapter
from bench_mixed_scenes import SCENES, SceneRaster, SceneReference, load_asset_buffers
from bench_sparse_silhouette_guide import score


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--meshes", type=Path, required=True)
    parser.add_argument("--stock", type=Path, required=True)
    parser.add_argument("--shader-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scene", choices=tuple(SCENES), default="mixed-scale")
    parser.add_argument("--scale", type=float, default=0.48)
    parser.add_argument("--frames", type=int, default=4)
    parser.add_argument("--batches", type=int, default=1)
    args = parser.parse_args()
    if args.scale <= 0 or args.frames < 1 or args.batches < 1:
        parser.error("scale, frames, and batches must be positive")

    manifest_bytes = args.manifest.read_bytes()
    manifest = json.loads(manifest_bytes)
    stock_bytes = (args.stock / "cluster-cuts.json").read_bytes()
    stock = json.loads(stock_bytes)
    if stock["manifest_sha256"] != hashlib.sha256(manifest_bytes).hexdigest():
        raise ValueError("stock cuts do not match the frozen manifest")
    assets = tuple(SCENES[args.scene][0])
    adapter = select_adapter("Iris(R) Xe", "D3D12")
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    raster = SceneRaster(device, 1280, 720, args.shader_root)
    reference = SceneReference(device, 2560, 1440, 1, False)
    buffers = load_asset_buffers(device, args.meshes, manifest, args.stock, stock)
    eyes = SCENES[args.scene][2]
    rows = {}

    for asset in assets:
        transforms = np.asarray([(0.0, 0.0, 0.0, args.scale, 1.0, 0.0)], dtype=np.float32)
        transform_buffer = device.create_buffer_with_data(
            data=transforms, usage=wgpu.BufferUsage.VERTEX)
        source_plan = [(*buffers[asset]["source"], transform_buffer, 1)]
        cluster_plan = [(*buffers[asset]["cluster2"], transform_buffer, 1)]
        per_view = []
        for eye in eyes:
            raster.camera_at(eye)
            reference.camera_at(eye)
            _, high = reference.run(source_plan, "msaa4", 1, True)
            ref = linear_gray_to_srgb(high.reshape(720, 2, 1280, 2).mean(axis=(1, 3)))
            raster.run(source_plan, "msaa4", min(4, args.frames), False)
            raster.run(cluster_plan, "msaa4", min(4, args.frames), False)
            source_samples = []
            cluster_samples = []
            for _ in range(args.batches):
                timing, _ = raster.run(source_plan, "msaa4", args.frames, False)
                source_samples.extend(float(value) for value in timing["gpuMs"])
                timing, _ = raster.run(cluster_plan, "msaa4", args.frames, False)
                cluster_samples.extend(float(value) for value in timing["gpuMs"])
            _, image = raster.run(cluster_plan, "msaa4", 1, True)
            candidate = linear_gray_to_srgb(image)
            quality = score(ref, candidate)
            per_view.append({
                "eye": list(eye),
                "source_p50_gpu_ms": float(np.median(source_samples)),
                "cluster2_p50_gpu_ms": float(np.median(cluster_samples)),
                "estimated_gpu_saving_ms": float(
                    np.median(source_samples) - np.median(cluster_samples)),
                "quality": quality,
            })
        rows[asset] = {
            "source_faces": manifest["assets"][asset]["exports"]["source"]["faces"],
            "cluster2_faces": stock["assets"][asset]["cuts"]["cluster2"]["count"],
            "views": per_view,
            "mean_psnr_db": float(np.mean([row["quality"]["psnr_db"] for row in per_view])),
            "mean_ssim": float(np.mean([row["quality"]["ssim"] for row in per_view])),
            "mean_ldr_flip": float(np.mean([row["quality"]["flip"] for row in per_view])),
            "mean_source_p50_gpu_ms": float(np.mean(
                [row["source_p50_gpu_ms"] for row in per_view])),
            "mean_cluster2_p50_gpu_ms": float(np.mean(
                [row["cluster2_p50_gpu_ms"] for row in per_view])),
            "mean_estimated_gpu_saving_ms": float(np.mean(
                [row["estimated_gpu_saving_ms"] for row in per_view])),
        }
        transform_buffer.destroy()

    report = {
        "status": "isolated_asset_lod_sensitivity",
        "scene": args.scene,
        "scale": args.scale,
        "assets": list(assets),
        "manifest": {"path": str(args.manifest), "sha256": sha(args.manifest)},
        "stock": {"path": str(args.stock / "cluster-cuts.json"),
                   "sha256": hashlib.sha256(stock_bytes).hexdigest()},
        "adapter": dict(adapter.info),
        "size": [1280, 720], "reference_size": [2560, 1440],
        "frames": args.frames, "batches": args.batches,
        "eyes": [list(eye) for eye in eyes],
        "rows": rows,
        "limitations": [
            "isolated single-instance calibration, not a mixed-scene result",
            "development assets and fixed eyes only",
            "calibration thresholds must be frozen before held-out scene scoring",
        ],
        "script_sha256": sha(Path(__file__)),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({"status": report["status"], "rows": rows}, indent=2))


if __name__ == "__main__":
    main()

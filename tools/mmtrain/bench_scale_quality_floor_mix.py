#!/usr/bin/env python3
"""Screen a scale-threshold mixed LOD policy on the frozen mixed-scale scene.

This is a research control for the active quality-floor line.  Each instance
is assigned either source geometry or the pinned meshoptimizer cluster-depth-2
cut from its authored scale.  The script measures the resulting extra draw
splits, GPU time, and image metrics; it does not change the renderer or asset
format and does not claim a new LOD algorithm.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import wgpu

from bench_component_gpu import linear_gray_to_srgb, select_adapter
from bench_mixed_scenes import (
    SceneRaster,
    SceneReference,
    SCENES,
    load_asset_buffers,
    scene_instances,
)
from bench_sparse_silhouette_guide import score


DEFAULT_SCENE = "mixed-scale"
DEFAULT_THRESHOLDS = (0.0, 0.55, 0.70, 0.85, 1.00, 1.20)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dense_scale_instances(scene, count):
    """Return a fixed-footprint dense grid with a frozen scale distribution."""
    assets = SCENES[scene][0]
    columns = math.ceil(math.sqrt(count * 18.0 / 13.0))
    rows = math.ceil(count / columns)
    xs = np.linspace(-9.0, 9.0, columns, dtype=np.float32)
    ys = np.linspace(-6.5, 6.5, rows, dtype=np.float32)
    groups = {asset: [] for asset in assets}
    for index in range(count):
        row, column = divmod(index, columns)
        asset = assets[index % len(assets)]
        scale = 0.42 + 0.78 * ((index * 37) % 101) / 100.0
        angle = (index * 0.6180339887498949 % 1.0) * (2.0 * math.pi)
        groups[asset].append((xs[column], ys[row], 0.0, scale,
                              math.cos(angle), math.sin(angle)))
    return {asset: np.asarray(values, dtype=np.float32)
            for asset, values in groups.items()}


def split_plan(device, buffers, groups, threshold, excluded_assets=(), policy=None):
    """Create source/cluster2 draws and return their transform buffers."""
    draws = []
    transform_buffers = []
    scale_caps = {} if policy is None else policy.get("coarse_scale_max_by_asset", {})
    for asset, values in groups.items():
        if asset in scale_caps:
            cap = float(scale_caps[asset])
            near = values[values[:, 3] > cap]
            far = values[values[:, 3] <= cap]
        else:
            near = values if asset in excluded_assets else values[values[:, 3] > threshold]
            far = values[values[:, 3] <= threshold] if asset not in excluded_assets else values[:0]
        for kind, selected in (("source", near), ("cluster2", far)):
            if len(selected) == 0:
                continue
            transforms = device.create_buffer_with_data(
                data=np.ascontiguousarray(selected), usage=wgpu.BufferUsage.VERTEX)
            transform_buffers.append(transforms)
            draws.append((*buffers[asset][kind], transforms, len(selected)))
    return draws, transform_buffers


def source_plan(device, buffers, groups):
    draws = []
    transform_buffers = []
    for asset, values in groups.items():
        transforms = device.create_buffer_with_data(
            data=np.ascontiguousarray(values), usage=wgpu.BufferUsage.VERTEX)
        transform_buffers.append(transforms)
        draws.append((*buffers[asset]["source"], transforms, len(values)))
    return draws, transform_buffers


def run_timed(raster, plan, frames, batches):
    # A short precondition is kept outside the recorded samples.
    raster.run(plan, "msaa4", min(4, frames), False)
    samples = []
    for _ in range(batches):
        timing, _ = raster.run(plan, "msaa4", frames, False)
        samples.extend(float(value) for value in timing["gpuMs"])
    return {
        "gpu_ms_samples": samples,
        "p50_gpu_ms": float(np.median(samples)),
        "p95_gpu_ms": float(np.percentile(samples, 95)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--meshes", type=Path, required=True)
    parser.add_argument("--stock", type=Path, required=True)
    parser.add_argument("--shader-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scene", choices=tuple(SCENES), default=DEFAULT_SCENE)
    parser.add_argument("--frames", type=int, default=16)
    parser.add_argument("--batches", type=int, default=2)
    parser.add_argument("--dense-count", type=int, default=0,
                        help="use the frozen dense grid instead of the 48-instance scene")
    parser.add_argument("--exclude-coarse-assets", nargs="*", default=(),
                        help="exploratory asset exclusions for threshold policy")
    parser.add_argument("--sensitivity-policy", type=Path,
                        help="derived policy JSON; its retained_source_assets are excluded")
    parser.add_argument("--thresholds", type=float, nargs="*",
                        default=list(DEFAULT_THRESHOLDS))
    args = parser.parse_args()
    if args.frames < 2 or args.batches < 1:
        parser.error("frames must be >= 2 and batches must be positive")
    if any(value < 0.0 for value in args.thresholds):
        parser.error("thresholds must be non-negative authored scales")

    manifest_bytes = args.manifest.read_bytes()
    manifest = json.loads(manifest_bytes)
    stock_bytes = (args.stock / "cluster-cuts.json").read_bytes()
    stock = json.loads(stock_bytes)
    if stock["manifest_sha256"] != hashlib.sha256(manifest_bytes).hexdigest():
        raise ValueError("stock cuts do not match the frozen manifest")
    policy = None
    excluded_assets = set(args.exclude_coarse_assets)
    if args.sensitivity_policy is not None:
        policy = json.loads(args.sensitivity_policy.read_text(encoding="utf-8"))
        excluded_assets.update(policy.get("retained_source_assets_all",
                                          policy.get("retained_source_assets", [])))
    adapter = select_adapter("Iris(R) Xe", "D3D12")
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    if args.dense_count:
        if args.dense_count < 1:
            parser.error("dense-count must be positive")
        groups = dense_scale_instances(args.scene, args.dense_count)
        eyes = SCENES[args.scene][2]
    else:
        groups, eyes = scene_instances(args.scene)
    raster = SceneRaster(device, 1280, 720, args.shader_root)
    reference = SceneReference(device, 2560, 1440, 1, False)
    buffers = load_asset_buffers(device, args.meshes, manifest, args.stock, stock)
    source, source_transform_buffers = source_plan(device, buffers, groups)

    # The supersampled full-source render is the fixed reference for every arm.
    reference.camera_at(eyes[0])
    _, high = reference.run(source, "msaa4", 1, True)
    reference_image = linear_gray_to_srgb(
        high.reshape(720, 2, 1280, 2).mean(axis=(1, 3)))

    candidates = {"source": (source, source_transform_buffers)}
    for threshold in args.thresholds:
        candidates[f"mix_le_{threshold:g}"] = split_plan(
            device, buffers, groups, threshold, excluded_assets, policy)
    rows = {}
    for eye_index, eye in enumerate(eyes):
        raster.camera_at(eye)
        # The reference image must follow the same fixed eye as the candidate.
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
                "silhouette_xor_fraction": float(
                    np.mean((image > 0) != (high.reshape(720, 2, 1280, 2).mean(axis=(1, 3)) > 0))),
            }
        rows[str(eye_index)] = {"eye": list(eye), "candidates": eye_rows}

    aggregate = {}
    names = list(candidates)
    for name in names:
        values = [rows[str(index)]["candidates"][name] for index in range(len(eyes))]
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

    report = {
        "status": "scale_quality_floor_mix_screen",
        "scene": args.scene,
        "instance_count": int(sum(len(values) for values in groups.values())),
        "protocol": "mixed-scale source/cluster2 split by authored scale",
        "manifest": {"path": str(args.manifest), "sha256": sha(args.manifest)},
        "stock": {"path": str(args.stock / "cluster-cuts.json"),
                   "sha256": hashlib.sha256(stock_bytes).hexdigest(),
                   "upstream_commit": stock["upstream_commit"]},
        "adapter": dict(adapter.info),
        "size": [1280, 720], "reference_size": [2560, 1440],
        "frames": args.frames, "batches": args.batches,
        "eyes": [list(eye) for eye in eyes],
        "thresholds": list(args.thresholds),
        "excluded_coarse_assets": sorted(excluded_assets),
        "sensitivity_policy": (None if args.sensitivity_policy is None else {
            "path": str(args.sensitivity_policy),
            "sha256": sha(args.sensitivity_policy),
        }),
        "source_reference": "full source, 4x MSAA at 2x resolution, linear-light 2x box",
        "per_eye": rows,
        "aggregate": aggregate,
        "limitations": [
            "development-only reused Khronos assets and fixed mixed-scale views",
            "scale threshold is a conventional HLOD control, not a novelty claim",
            "GPU pass excludes CPU selection, upload, presentation, and power",
            "topology/boundary eligibility of each frozen cluster cut must be audited separately",
        ],
        "script_sha256": sha(Path(__file__)),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({"status": report["status"], "aggregate": aggregate}, indent=2))
    for _, transform_buffers in candidates.values():
        for buffer in transform_buffers:
            buffer.destroy()


if __name__ == "__main__":
    main()

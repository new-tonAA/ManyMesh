#!/usr/bin/env python3
"""Enumerate scene-level joint coarse-cut candidates and report a Pareto screen.

Unlike per-asset marginals, each candidate is rendered as a complete scene.  A
subset names the assets that use cluster2 below ``threshold``; every other
asset stays on the source mesh.  This deliberately measures draw/batching
non-additivity instead of assuming that isolated savings sum.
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


PSNR_FLOOR_DB = -0.10
SSIM_FLOOR = -0.001
FLIP_CEILING = 0.0001
SILHOUETTE_CEILING = 0.0001


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def aggregate_rows(rows):
    return {
        "draws": sorted({row["draws"] for row in rows}),
        "mean_p50_gpu_ms": float(np.mean([row["p50_gpu_ms"] for row in rows])),
        "mean_p95_gpu_ms": float(np.mean([row["p95_gpu_ms"] for row in rows])),
        "mean_psnr_db": float(np.mean([row["quality"]["psnr_db"] for row in rows])),
        "mean_ssim": float(np.mean([row["quality"]["ssim"] for row in rows])),
        "mean_ldr_flip": float(np.mean([row["quality"]["flip"] for row in rows])),
        "mean_silhouette_xor_fraction": float(np.mean(
            [row["silhouette_xor_fraction"] for row in rows])),
    }


def pareto_frontier(rows):
    """Return candidates not dominated in time and all four quality losses."""
    frontier = []
    for name, row in rows.items():
        dominated = False
        for other_name, other in rows.items():
            if name == other_name:
                continue
            no_worse = (
                other["mean_p50_gpu_ms"] <= row["mean_p50_gpu_ms"] and
                other["mean_psnr_db"] >= row["mean_psnr_db"] and
                other["mean_ssim"] >= row["mean_ssim"] and
                other["mean_ldr_flip"] <= row["mean_ldr_flip"] and
                other["mean_silhouette_xor_fraction"] <=
                row["mean_silhouette_xor_fraction"])
            strictly_better = (
                other["mean_p50_gpu_ms"] < row["mean_p50_gpu_ms"] or
                other["mean_psnr_db"] > row["mean_psnr_db"] or
                other["mean_ssim"] > row["mean_ssim"] or
                other["mean_ldr_flip"] < row["mean_ldr_flip"] or
                other["mean_silhouette_xor_fraction"] <
                row["mean_silhouette_xor_fraction"])
            if no_worse and strictly_better:
                dominated = True
                break
        if not dominated:
            frontier.append(name)
    return sorted(frontier)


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
    parser.add_argument("--frames", type=int, default=4)
    parser.add_argument("--batches", type=int, default=1)
    parser.add_argument(
        "--only-subset",
        action="append",
        help="comma-separated coarse asset subset; repeat to confirm selected candidates",
    )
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
    asset_set = set(assets)

    # Keep only the source buffers alive between candidates.  Split buffers are
    # released immediately after their candidate so 2^N enumeration remains
    # bounded by the largest single plan.
    source, source_transform_buffers = source_plan(device, buffers, groups)
    source_rows = []
    for eye in eyes:
        raster.camera_at(eye)
        reference.camera_at(eye)
        _, high = reference.run(source, "msaa4", 1, True)
        ref = linear_gray_to_srgb(high.reshape(720, 2, 1280, 2).mean(axis=(1, 3)))
        timing = run_timed(raster, source, args.frames, args.batches)
        _, image = raster.run(source, "msaa4", 1, True)
        source_rows.append({
            **timing,
            "draws": len(source),
            "quality": score(ref, linear_gray_to_srgb(image)),
            "silhouette_xor_fraction": float(np.mean(
                (image > 0) != (high.reshape(720, 2, 1280, 2).mean(axis=(1, 3)) > 0))),
        })
    source_aggregate = aggregate_rows(source_rows)

    requested = None
    if args.only_subset:
        requested = {tuple(x for x in value.split(",") if x) for value in args.only_subset}
        unknown = sorted({x for subset in requested for x in subset} - asset_set)
        if unknown:
            parser.error("unknown assets in --only-subset: " + ", ".join(unknown))
        requested.add(())
    candidates = {}
    candidate_rows = {}
    subset_count = 1 << len(assets)
    for mask in range(subset_count):
        subset = tuple(asset for i, asset in enumerate(assets) if mask & (1 << i))
        if requested is not None and subset not in requested:
            continue
        name = "source" if not subset else "coarse:" + ",".join(subset)
        plan = source
        transform_buffers = []
        if subset:
            plan, transform_buffers = split_plan(
                device, buffers, groups, args.threshold, asset_set - set(subset))
        rows = []
        for eye in eyes:
            raster.camera_at(eye)
            reference.camera_at(eye)
            _, high = reference.run(source, "msaa4", 1, True)
            ref = linear_gray_to_srgb(high.reshape(720, 2, 1280, 2).mean(axis=(1, 3)))
            timing = run_timed(raster, plan, args.frames, args.batches)
            _, image = raster.run(plan, "msaa4", 1, True)
            rows.append({
                **timing,
                "draws": len(plan),
                "quality": score(ref, linear_gray_to_srgb(image)),
                "silhouette_xor_fraction": float(np.mean(
                    (image > 0) != (high.reshape(720, 2, 1280, 2).mean(axis=(1, 3)) > 0))),
            })
        candidate_rows[name] = aggregate_rows(rows)
        candidates[name] = {
            "coarse_assets": list(subset),
            "source_assets": [asset for asset in assets if asset not in subset],
            "aggregate": candidate_rows[name],
        }
        for buffer in transform_buffers:
            buffer.destroy()

    source_aggregate = candidate_rows["source"]
    for candidate in candidates.values():
        row = candidate["aggregate"]
        candidate["delta"] = {
            "gpu_p50_percent": 100.0 * (row["mean_p50_gpu_ms"] /
                                         source_aggregate["mean_p50_gpu_ms"] - 1.0),
            "psnr_db": row["mean_psnr_db"] - source_aggregate["mean_psnr_db"],
            "ssim": row["mean_ssim"] - source_aggregate["mean_ssim"],
            "ldr_flip": row["mean_ldr_flip"] - source_aggregate["mean_ldr_flip"],
            "silhouette_xor_fraction": row["mean_silhouette_xor_fraction"] -
            source_aggregate["mean_silhouette_xor_fraction"],
        }
        delta = candidate["delta"]
        candidate["quality_pass"] = (
            delta["psnr_db"] >= PSNR_FLOOR_DB and
            delta["ssim"] >= SSIM_FLOOR and
            delta["ldr_flip"] <= FLIP_CEILING and
            delta["silhouette_xor_fraction"] <= SILHOUETTE_CEILING)

    frontier = pareto_frontier({name: value["aggregate"] for name, value in candidates.items()})
    passing = [name for name, value in candidates.items()
               if value["quality_pass"] and name != "source"]
    best = min(passing, key=lambda name: candidates[name]["aggregate"]["mean_p50_gpu_ms"])
    report = {
        "status": "scene_joint_frontier_screen",
        "scene": args.scene,
        "instance_count": int(sum(len(values) for values in groups.values())),
        "asset_order": list(assets),
        "subset_count": subset_count,
        "threshold": args.threshold,
        "manifest": {"path": str(args.manifest), "sha256": sha(args.manifest)},
        "stock": {"path": str(args.stock / "cluster-cuts.json"),
                   "sha256": hashlib.sha256(stock_bytes).hexdigest()},
        "adapter": dict(adapter.info),
        "size": [1280, 720], "reference_size": [2560, 1440],
        "frames": args.frames, "batches": args.batches,
        "eyes": [list(eye) for eye in eyes],
        "protocol": "enumerate every asset subset; subset uses cluster2 below threshold; other assets source",
        "source_reference": "full source, 4x MSAA at 2x resolution, linear-light 2x box",
        "quality_gate": {
            "psnr_delta_db_min": PSNR_FLOOR_DB,
            "ssim_delta_min": SSIM_FLOOR,
            "ldr_flip_delta_max": FLIP_CEILING,
            "silhouette_delta_max": SILHOUETTE_CEILING,
        },
        "source": source_aggregate,
        "candidates": candidates,
        "pareto_frontier": frontier,
        "quality_passing_non_source": passing,
        "best_quality_passing_by_gpu": best if passing else None,
        "limitations": [
            "development-only reused assets and fixed camera eyes",
            "short enumeration screen; any winner requires two long repeats",
            "CPU selection, upload, presentation, power, and mobile tiler costs are excluded",
        ],
        "script_sha256": sha(Path(__file__)),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "subset_count": subset_count,
                      "pareto_frontier": frontier,
                      "quality_passing_non_source": passing,
                      "best_quality_passing_by_gpu": best if passing else None}, indent=2))
    for buffer in source_transform_buffers:
        buffer.destroy()


if __name__ == "__main__":
    main()

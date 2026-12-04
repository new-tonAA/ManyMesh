#!/usr/bin/env python3
"""Capture a multi-view quality/cost receipt on the pinned Iris Xe adapter.

This is a calibration harness for the worst-view quality-floor selector.  It
does not choose a cut and it does not make a mobile claim.  The first candidate
is the per-view reference, and every other mesh is scored against that same
reference at each frozen eye position.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import wgpu
from skimage.metrics import structural_similarity


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmgeo"))
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from bench_quality_curve_gpu import load_ply, sha256  # noqa: E402
from bench_component_gpu import Offscreen, select_adapter  # noqa: E402
from gray_flip import gray_flip  # noqa: E402


DEFAULT_EYES = ((1.3, 0.55, 2.8), (-1.3, 0.55, 2.8), (0.0, 1.4, 2.8))


def metric_row(reference, candidate, label, path, timing):
    difference = reference.astype(np.float64) - candidate.astype(np.float64)
    mse = float(np.mean((difference / 255.0) ** 2))
    ref_coverage = reference > 3
    cand_coverage = candidate > 3
    return {
        "label": label,
        "mesh_sha256": sha256(path),
        "faces": int(timing["faces"]),
        "p50_gpu_ms": float(np.median(timing["gpu_ms_samples"])),
        "p95_gpu_ms": float(np.percentile(timing["gpu_ms_samples"], 95)),
        "p50_submit_and_wait_ms": float(np.median(timing["submit_ms_samples"])),
        "p95_submit_and_wait_ms": float(
            np.percentile(timing["submit_ms_samples"], 95)),
        "submit_ms_samples": [
            float(sample) for sample in timing["submit_ms_samples"]],
        "psnr_db": (float(10.0 * np.log10(1.0 / mse)) if mse else float("inf")),
        "ssim": float(structural_similarity(reference, candidate, data_range=255)),
        "ldr_flip": gray_flip(reference, candidate),
        "silhouette_xor_fraction": float(np.mean(ref_coverage != cand_coverage)),
    }


def summarize(label, path, per_view, all_samples):
    def values(key):
        return [row[key] for row in per_view]

    return {
        "label": label,
        "mesh_sha256": sha256(path),
        "faces": per_view[0]["faces"],
        "p50_gpu_ms": float(np.median(all_samples)),
        "p95_gpu_ms": float(np.percentile(all_samples, 95)),
        "p50_submit_and_wait_ms": float(np.median(
            [sample for row in per_view for sample in row["submit_ms_samples"]])),
        "p95_submit_and_wait_ms": float(np.percentile(
            [sample for row in per_view for sample in row["submit_ms_samples"]], 95)),
        "mean_psnr_db": float(np.mean(values("psnr_db"))),
        "worst_psnr_db": float(np.min(values("psnr_db"))),
        "mean_ssim": float(np.mean(values("ssim"))),
        "worst_ssim": float(np.min(values("ssim"))),
        "mean_ldr_flip": float(np.mean(values("ldr_flip"))),
        "worst_ldr_flip": float(np.max(values("ldr_flip"))),
        "mean_silhouette_xor_fraction": float(np.mean(values("silhouette_xor_fraction"))),
        "worst_silhouette_xor_fraction": float(np.max(values("silhouette_xor_fraction"))),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="append", required=True, metavar="LABEL=PLY")
    parser.add_argument("--eye", action="append", nargs=3, type=float, metavar=("X", "Y", "Z"),
                        help="camera eye; may be repeated (default: three fixed views)")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--asset", default="pirate",
                        help="asset label recorded in the limitations (default: pirate)")
    parser.add_argument("--device", default="Iris(R) Xe")
    parser.add_argument("--backend", default="D3D12")
    parser.add_argument("--size", type=int, default=256)
    parser.add_argument("--frames", type=int, default=16)
    parser.add_argument("--batches", type=int, default=3)
    args = parser.parse_args()
    if args.frames < 2 or args.batches < 1:
        parser.error("frames must be >= 2 and batches must be positive")

    entries = []
    for value in args.candidate:
        label, path = value.split("=", 1)
        entries.append((label, Path(path)))
    eyes = tuple(tuple(eye) for eye in (args.eye or DEFAULT_EYES))
    adapter = select_adapter(args.device, args.backend)
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    meshes = {}
    gpu_buffers = []
    for label, path in entries:
        vertices, indices = load_ply(path)
        vb = device.create_buffer_with_data(data=vertices, usage=wgpu.BufferUsage.VERTEX)
        ib = device.create_buffer_with_data(data=indices, usage=wgpu.BufferUsage.INDEX)
        meshes[label] = (vb, ib, len(indices))
        gpu_buffers.extend((vb, ib))

    per_view = {label: [] for label, _ in entries}
    samples = {label: [] for label, _ in entries}
    for view_index, eye in enumerate(eyes):
        # Offscreen owns the projection uniform.  A fresh instance gives each
        # view an explicit matrix without changing the production renderer.
        offscreen = Offscreen(device, args.size, args.size, 1, False)
        # configure_raster uses the default eye; this calibration harness
        # replaces the uniform contents through the helper's explicit method
        # when available, keeping older harnesses fail-closed.
        if not hasattr(offscreen, "set_eye"):
            raise RuntimeError("bench_component_gpu.Offscreen lacks set_eye support")
        offscreen.set_eye(eye)
        captures = {}
        timings = {}
        for label, path in entries:
            gpu_samples = []
            submit_samples = []
            for _ in range(args.batches):
                result, _ = offscreen.run(meshes[label], "msaa4", args.frames, False)
                gpu_samples.extend(result["gpuMs"])
                submit_samples.append(result["submitAndWaitMs"])
            _, image = offscreen.run(meshes[label], "msaa4", 1, True)
            captures[label] = image
            timings[label] = {"faces": len(load_ply(path)[1]) // 3,
                              "gpu_ms_samples": gpu_samples,
                              "submit_ms_samples": submit_samples}
            samples[label].extend(gpu_samples)
        reference = captures[entries[0][0]]
        for label, path in entries:
            row = metric_row(reference, captures[label], label, path, timings[label])
            row["view_index"] = view_index
            row["eye"] = list(eye)
            per_view[label].append(row)

    baseline_label = entries[0][0]
    baseline_ms = float(np.median(samples[baseline_label]))
    summaries = []
    for label, path in entries:
        row = summarize(label, path, per_view[label], samples[label])
        row["relative_p50_gpu_ms"] = row["p50_gpu_ms"] / baseline_ms
        summaries.append(row)
    report = {
        "status": "hardware_multiview_quality_floor_calibration",
        "adapter": dict(adapter.info),
        "eyes": [list(eye) for eye in eyes],
        "size": [args.size, args.size], "frames": args.frames, "batches": args.batches,
        "reference": baseline_label,
        "per_view": [row for label, _ in entries for row in per_view[label]],
        "summaries": summaries,
        "limitations": [
            f"{args.asset} development asset unless the caller supplies a clean asset set",
            "first candidate is the reference; this is a calibration receipt, not held-out evidence",
            "submit-and-wait includes offscreen command submission and readback, "
            "but not presentation, swapchain, culling, or a complete frame",
            "Iris Xe desktop only; not a phone or power result",
        ],
        "script_sha256": sha256(Path(__file__)),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "adapter": report["adapter"],
                      "summaries": summaries}, indent=2))
    for buffer in gpu_buffers:
        buffer.destroy()


if __name__ == "__main__":
    main()

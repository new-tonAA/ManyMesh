#!/usr/bin/env python3
"""Compare uint32 and uint16 index fetch on the pinned desktop GPU.

This is a research-only representation screen.  It keeps the vertex payload,
topology, shader, camera, lighting, and MSAA fixed; only the index element
width changes.  It does not modify the MMB format or Filament API.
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
from bench_quality_curve_gpu import load_ply  # noqa: E402
from bench_component_gpu import Offscreen, select_adapter  # noqa: E402
from gray_flip import gray_flip  # noqa: E402


DEFAULT_EYES = ((1.3, 0.55, 2.8), (-1.3, 0.55, 2.8), (0.0, 1.4, 2.8))


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class Index16Offscreen(Offscreen):
    def draw_geometry(self, rendering, mesh, msaa):
        positions, indices, count = mesh
        rendering.set_pipeline(self.raster_msaa if msaa else self.raster)
        rendering.set_bind_group(0, self.camera_msaa if msaa else self.camera)
        rendering.set_vertex_buffer(0, positions)
        rendering.set_index_buffer(indices, "uint16")
        rendering.draw_indexed(count, self.instances)


def metric(reference, candidate):
    delta = reference.astype(np.float64) - candidate.astype(np.float64)
    mse = float(np.mean((delta / 255.0) ** 2))
    return {
        "psnr_db": float(10.0 * np.log10(1.0 / mse)) if mse else float("inf"),
        "ssim": float(structural_similarity(reference, candidate, data_range=255)),
        "ldr_flip": float(gray_flip(reference, candidate)),
        "silhouette_xor_fraction": float(
            np.mean((reference > 3) != (candidate > 3))),
    }


def run(offscreen, mesh, frames, batches, capture):
    gpu_samples = []
    submit_samples = []
    image = None
    for batch in range(batches):
        timing, maybe_image = offscreen.run(
            mesh, "msaa4", frames, capture and batch == 0)
        gpu_samples.extend(float(value) for value in timing["gpuMs"])
        submit_samples.append(float(timing["submitAndWaitMs"]))
        if maybe_image is not None:
            image = maybe_image
    return {
        "gpu_ms_samples": gpu_samples,
        "submit_ms_samples": submit_samples,
        "p50_gpu_ms": float(np.median(gpu_samples)),
        "p95_gpu_ms": float(np.percentile(gpu_samples, 95)),
        "p50_submit_and_wait_ms": float(np.median(submit_samples)),
        "p95_submit_and_wait_ms": float(np.percentile(submit_samples, 95)),
        "image": image,
    }


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--asset", default="development")
    parser.add_argument("--device", default="Iris(R) Xe")
    parser.add_argument("--backend", default="D3D12")
    parser.add_argument("--size", type=int, default=256)
    parser.add_argument("--frames", type=int, default=16)
    parser.add_argument("--batches", type=int, default=3)
    parser.add_argument("--columns", type=int, default=1)
    args = parser.parse_args()
    if args.frames < 2 or args.batches < 1 or args.columns < 1:
        parser.error("frames/batches must be positive and columns must be >= 1")

    vertices, indices = load_ply(args.input)
    indices = np.ascontiguousarray(indices, dtype=np.uint32)
    if int(indices.max()) >= 65536:
        raise ValueError("input needs more than 16-bit vertex indices")
    indices16 = np.ascontiguousarray(indices, dtype=np.uint16)
    adapter = select_adapter(args.device, args.backend)
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    control = Offscreen(device, args.size, args.size, args.columns, False)
    candidate = Index16Offscreen(device, args.size, args.size, args.columns, False)
    vb = device.create_buffer_with_data(
        data=np.ascontiguousarray(vertices), usage=wgpu.BufferUsage.VERTEX)
    ib32 = device.create_buffer_with_data(
        data=indices, usage=wgpu.BufferUsage.INDEX)
    ib16 = device.create_buffer_with_data(
        data=indices16, usage=wgpu.BufferUsage.INDEX)
    mesh32 = (vb, ib32, len(indices))
    mesh16 = (vb, ib16, len(indices16))

    views = []
    for eye in DEFAULT_EYES:
        control.set_eye(eye)
        candidate.set_eye(eye)
        control_result = run(control, mesh32, args.frames, args.batches, True)
        candidate_result = run(candidate, mesh16, args.frames, args.batches, True)
        views.append({
            "eye": list(eye),
            "uint32": {key: value for key, value in control_result.items()
                       if key != "image"},
            "uint16": {key: value for key, value in candidate_result.items()
                       if key != "image"},
            "image_metrics": metric(control_result["image"], candidate_result["image"]),
        })

    control_ms = [row["uint32"]["p50_gpu_ms"] for row in views]
    candidate_ms = [row["uint16"]["p50_gpu_ms"] for row in views]
    report = {
        "status": "gpu_index_width_screen",
        "asset": args.asset,
        "input": {"path": str(args.input), "sha256": sha256(args.input)},
        "adapter": dict(adapter.info),
        "size": [args.size, args.size], "frames": args.frames,
        "batches": args.batches, "columns": args.columns,
        "instances": args.columns ** 2,
        "eyes": [list(eye) for eye in DEFAULT_EYES],
        "vertex_count": int(len(vertices)), "face_count": int(len(indices) // 3),
        "index_bytes": {"uint32": int(indices.nbytes), "uint16": int(indices16.nbytes)},
        "summaries": {
            "uint32": {"mean_p50_gpu_ms": float(np.mean(control_ms)),
                       "mean_p50_submit_and_wait_ms": float(np.mean(
                           [row["uint32"]["p50_submit_and_wait_ms"] for row in views]))},
            "uint16": {"mean_p50_gpu_ms": float(np.mean(candidate_ms)),
                       "mean_p50_submit_and_wait_ms": float(np.mean(
                           [row["uint16"]["p50_submit_and_wait_ms"] for row in views]))},
        },
        "delta": {
            "index_bytes_fraction": 1.0 - indices16.nbytes / indices.nbytes,
            "gpu_p50_ms": float(np.mean(candidate_ms) - np.mean(control_ms)),
            "gpu_p50_percent": float((np.mean(candidate_ms) /
                                       np.mean(control_ms) - 1.0) * 100.0),
            "submit_and_wait_ms": float(np.mean(
                [row["uint16"]["p50_submit_and_wait_ms"] -
                 row["uint32"]["p50_submit_and_wait_ms"] for row in views])),
            "psnr_db": float(np.mean([row["image_metrics"]["psnr_db"] for row in views])),
            "ssim": float(np.mean([row["image_metrics"]["ssim"] for row in views])),
            "ldr_flip": float(np.mean([row["image_metrics"]["ldr_flip"] for row in views])),
            "silhouette_xor_fraction": float(np.mean(
                [row["image_metrics"]["silhouette_xor_fraction"] for row in views])),
        },
        "per_view": views,
        "limitations": [
            "research-only uint16 index path; no MMB, Filament, or public API change",
            "all vertices and indices represent the same topology",
            "offscreen Iris Xe/D3D12 pass, not complete frame time or phone power",
        ],
        "script_sha256": sha256(Path(__file__)),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "adapter": report["adapter"],
                      "delta": report["delta"]}, indent=2))
    for buffer in (vb, ib32, ib16):
        buffer.destroy()


if __name__ == "__main__":
    main()

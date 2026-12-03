#!/usr/bin/env python3
"""Measure cut-local vertex-buffer payload upload and draw cost on Iris Xe.

The expanded buffer keeps the compact cut's referenced vertices at the front and
adds unused global slots. This isolates buffer payload/creation cost: it does
not pretend that unused slots are vertex-shaded. The paired draw images must be
identical before any timing result is accepted.
"""

import argparse
import json
from pathlib import Path
import sys
import time

import numpy as np
import wgpu

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmgeo"))
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from bench_quality_curve_gpu import load_ply, sha256  # noqa: E402
from bench_component_gpu import Offscreen, select_adapter  # noqa: E402


def upload_samples(device, compact, expanded, samples, warmup):
    for vertices in (compact, expanded):
        for _ in range(warmup):
            buffer = device.create_buffer_with_data(data=vertices, usage=wgpu.BufferUsage.VERTEX)
            buffer.destroy()
    values = {"compact": [], "expanded": []}
    for sample in range(samples):
        order = (("compact", compact), ("expanded", expanded)) if sample % 2 == 0 else (
                ("expanded", expanded), ("compact", compact))
        for label, vertices in order:
            started = time.perf_counter()
            buffer = device.create_buffer_with_data(data=vertices, usage=wgpu.BufferUsage.VERTEX)
            values[label].append((time.perf_counter() - started) * 1000.0)
            buffer.destroy()
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compact", type=Path, required=True)
    parser.add_argument("--global-vertices", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", default="Iris(R) Xe")
    parser.add_argument("--backend", default="D3D12")
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument("--warmup", type=int, default=5)
    parser.add_argument("--frames", type=int, default=16)
    parser.add_argument("--batches", type=int, default=3)
    parser.add_argument("--draw-repeats", type=int, default=3)
    args = parser.parse_args()
    if (args.samples < 3 or args.warmup < 0 or args.frames < 2 or args.batches < 1
            or args.draw_repeats < 1):
        parser.error("invalid sample, warmup, frame, batch, or draw-repeat count")

    compact, indices = load_ply(args.compact)
    if args.global_vertices < len(compact):
        parser.error("global vertex count cannot be smaller than compact count")
    expanded = np.zeros((args.global_vertices, compact.shape[1]), dtype=compact.dtype)
    expanded[:len(compact)] = compact
    adapter = select_adapter(args.device, args.backend)
    device = adapter.request_device_sync(required_features=["timestamp-query"])

    upload = upload_samples(device, compact, expanded, args.samples, args.warmup)

    compact_vb = device.create_buffer_with_data(data=compact, usage=wgpu.BufferUsage.VERTEX)
    expanded_vb = device.create_buffer_with_data(data=expanded, usage=wgpu.BufferUsage.VERTEX)
    index_buffer = device.create_buffer_with_data(data=indices, usage=wgpu.BufferUsage.INDEX)
    offscreen = Offscreen(device, 256, 256, 1, False)
    meshes = {"compact": (compact_vb, index_buffer, len(indices)),
              "expanded": (expanded_vb, index_buffer, len(indices))}
    draw_samples = {"compact": [], "expanded": []}
    compact_image = expanded_image = None
    for repeat in range(args.draw_repeats):
        order = ("compact", "expanded") if repeat % 2 == 0 else ("expanded", "compact")
        for label in order:
            timing, image = offscreen.run(meshes[label], "msaa4", args.frames, True)
            draw_samples[label].extend(float(value) for value in timing["gpuMs"])
            if label == "compact":
                compact_image = image
            else:
                expanded_image = image
    if not np.array_equal(compact_image, expanded_image):
        raise RuntimeError("expanded payload changed the rendered image")

    def summary(values):
        return {"p50_ms": float(np.median(values)),
                "p95_ms": float(np.percentile(values, 95)),
                "samples_ms": [float(value) for value in values]}

    report = {
        "status": "vertex_payload_upload_screen",
        "adapter": dict(adapter.info),
        "compact": {"path": str(args.compact), "sha256": sha256(args.compact),
                    "vertices": int(len(compact)), "bytes": int(compact.nbytes),
                    "upload": summary(upload["compact"]),
                    "draw_gpu": summary(draw_samples["compact"])},
        "expanded": {"vertices": int(len(expanded)), "bytes": int(expanded.nbytes),
                     "upload": summary(upload["expanded"]),
                     "draw_gpu": summary(draw_samples["expanded"])},
        "faces": int(len(indices) // 3),
        "draw_images_identical": True,
        "frames": args.frames,
        "batches": args.batches,
        "samples": args.samples,
        "warmup": args.warmup,
        "draw_repeats": args.draw_repeats,
        "limitations": [
            "expanded slots are unused and therefore isolate payload creation, not vertex shading",
            "CPU create_buffer_with_data timing is a transfer-call proxy, not a full upload trace",
            "Iris Xe desktop only; no phone, power, or complete-frame claim",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("status", "compact", "expanded",
                                                   "faces", "draw_images_identical")}, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Measure one indexed draw against the same geometry split over many draws."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import wgpu

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from bench_component_gpu import Offscreen, select_adapter  # noqa: E402
from bench_quality_curve_gpu import load_ply  # noqa: E402


DEFAULT_EYES = ((1.3, 0.55, 2.8), (-1.3, 0.55, 2.8), (0.0, 1.4, 2.8))


class MultiDrawOffscreen(Offscreen):
    """Reuse the calibrated raster pipeline but issue one draw per mesh chunk."""

    def draw_geometry(self, rendering, meshes, msaa):
        rendering.set_pipeline(self.raster_msaa if msaa else self.raster)
        rendering.set_bind_group(0, self.camera_msaa if msaa else self.camera)
        for positions, indices, count in meshes:
            rendering.set_vertex_buffer(0, positions)
            rendering.set_index_buffer(indices, "uint32")
            rendering.draw_indexed(count, self.instances)


def load_mesh(device, path):
    vertices, indices = load_ply(path)
    return (device.create_buffer_with_data(data=vertices, usage=wgpu.BufferUsage.VERTEX),
            device.create_buffer_with_data(data=indices, usage=wgpu.BufferUsage.INDEX), len(indices))


def summarize(samples):
    values = np.asarray(samples, dtype=np.float64)
    return {"samples": len(values), "p50_gpu_ms": float(np.median(values)),
            "p95_gpu_ms": float(np.percentile(values, 95)),
            "mean_gpu_ms": float(np.mean(values))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--combined", type=Path, required=True)
    parser.add_argument("--chunk", action="append", type=Path)
    parser.add_argument("--chunk-dir", type=Path,
                        help="directory containing chunk_*.ply files")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", default="Iris(R) Xe")
    parser.add_argument("--backend", default="D3D12")
    parser.add_argument("--size", type=int, default=256)
    parser.add_argument("--frames", type=int, default=16)
    parser.add_argument("--batches", type=int, default=3)
    args = parser.parse_args()
    chunk_paths = list(args.chunk or [])
    if args.chunk_dir is not None:
        chunk_paths.extend(sorted(args.chunk_dir.glob("chunk_*.ply")))
    if not chunk_paths:
        parser.error("provide --chunk or --chunk-dir")
    adapter = select_adapter(args.device, args.backend)
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    combined = load_mesh(device, args.combined)
    chunks = [load_mesh(device, path) for path in chunk_paths]
    samples = {"one_draw": [], "many_draws": []}
    per_view = []
    for view_index, eye in enumerate(DEFAULT_EYES):
        offscreen = MultiDrawOffscreen(device, args.size, args.size, 1, False)
        offscreen.set_eye(eye)
        for label, mesh in (("one_draw", [combined]), ("many_draws", chunks)):
            values = []
            for _ in range(args.batches):
                timing, _ = offscreen.run(mesh, "msaa4", args.frames, False)
                values.extend(timing["gpuMs"])
            samples[label].extend(values)
            per_view.append({"view_index": view_index, "eye": list(eye),
                             "label": label, **summarize(values)})
    baseline = float(np.median(samples["one_draw"]))
    result = {
        "status": "multidraw_gpu_screen",
        "adapter": dict(adapter.info),
        "size": [args.size, args.size], "frames": args.frames,
        "batches": args.batches, "msaa": 4,
        "combined_faces": int(combined[2] // 3), "draw_count_one": 1,
        "draw_count_many": len(chunks),
        "one_draw": summarize(samples["one_draw"]),
        "many_draws": summarize(samples["many_draws"]),
        "many_relative_p50": float(np.median(samples["many_draws"]) / baseline),
        "per_view": per_view,
        "limitations": [
            "offscreen raster pass only; not a complete renderer frame",
            "same assembled geometry split into chunks to isolate draw overhead",
            "Iris Xe desktop measurement, not a phone result",
        ],
    }
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in
                      ("status", "draw_count_one", "draw_count_many", "one_draw",
                       "many_draws", "many_relative_p50")}, indent=2))
    for buffer in [combined, *chunks]:
        buffer[0].destroy()
        buffer[1].destroy()


if __name__ == "__main__":
    main()

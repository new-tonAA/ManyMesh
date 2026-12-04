#!/usr/bin/env python3
"""Run a frozen 2x2 vertex/index-width factor screen on the desktop GPU.

The four arms keep topology, camera, lighting, MSAA, and draw count fixed:
float32/u32, float32/u16, packed-u16/u32, and packed-u16/u16.  This is a
research-only interaction check for the two previously screened bandwidth
controls; it does not modify the MMB format or Filament API.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import wgpu

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmgeo"))
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from bench_component_gpu import Offscreen, select_adapter  # noqa: E402
from bench_packed_vertex_gpu import (  # noqa: E402
    PackedOffscreen,
    encode_u16,
    metric,
    run_candidate,
)
from bench_quality_curve_gpu import load_ply, sha256  # noqa: E402


DEFAULT_EYES = ((1.3, 0.55, 2.8), (-1.3, 0.55, 2.8), (0.0, 1.4, 2.8))


class Index16Offscreen(Offscreen):
    def draw_geometry(self, rendering, mesh, msaa):
        positions, indices, count = mesh
        rendering.set_pipeline(self.raster_msaa if msaa else self.raster)
        rendering.set_bind_group(0, self.camera_msaa if msaa else self.camera)
        rendering.set_vertex_buffer(0, positions)
        rendering.set_index_buffer(indices, "uint16")
        rendering.draw_indexed(count, self.instances)


class PackedIndex16Offscreen(PackedOffscreen):
    def draw_geometry(self, rendering, mesh, msaa):
        positions, indices, count, bind_group, bind_group_msaa = mesh
        rendering.set_pipeline(self.raster_msaa if msaa else self.raster)
        rendering.set_bind_group(0, bind_group_msaa if msaa else bind_group)
        rendering.set_vertex_buffer(0, positions)
        rendering.set_index_buffer(indices, "uint16")
        rendering.draw_indexed(count, self.instances)


def create_packed_bind_groups(device, offscreen, bounds_buffer):
    def create(pipeline):
        return device.create_bind_group(
            layout=pipeline.get_bind_group_layout(0),
            entries=[
                {"binding": 0, "resource": {"buffer": offscreen.camera_uniform}},
                {"binding": 1, "resource": {"buffer": bounds_buffer}},
            ],
        )

    return create(offscreen.raster), create(offscreen.raster_msaa)


def main():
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
        raise ValueError("input needs <= 65535 addressable vertices")
    indices16 = np.ascontiguousarray(indices, dtype=np.uint16)
    packed, bounds, packing = encode_u16(vertices)

    adapter = select_adapter(args.device, args.backend)
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    float32 = Offscreen(device, args.size, args.size, args.columns, False)
    float16_index = Index16Offscreen(device, args.size, args.size, args.columns, False)
    packed32 = PackedOffscreen(device, args.size, args.size, args.columns, False)
    packed32.configure_packed(args.columns)
    packed16 = PackedIndex16Offscreen(device, args.size, args.size, args.columns, False)
    packed16.configure_packed(args.columns)

    float_vb = device.create_buffer_with_data(
        data=np.ascontiguousarray(vertices), usage=wgpu.BufferUsage.VERTEX)
    packed_vb = device.create_buffer_with_data(
        data=np.ascontiguousarray(packed), usage=wgpu.BufferUsage.VERTEX)
    ib32 = device.create_buffer_with_data(data=indices, usage=wgpu.BufferUsage.INDEX)
    ib16 = device.create_buffer_with_data(data=indices16, usage=wgpu.BufferUsage.INDEX)
    bounds_buffer = device.create_buffer_with_data(
        data=bounds, usage=wgpu.BufferUsage.UNIFORM)
    packed_bind, packed_bind_msaa = create_packed_bind_groups(
        device, packed32, bounds_buffer)
    packed16_bind, packed16_bind_msaa = create_packed_bind_groups(
        device, packed16, bounds_buffer)

    meshes = {
        "float32_u32": (float_vb, ib32, len(indices)),
        "float32_u16": (float_vb, ib16, len(indices16)),
        "packed_u16_u32": (packed_vb, ib32, len(indices)),
        "packed_u16_u16": (packed_vb, ib16, len(indices16)),
    }
    packed_meshes = {
        "packed_u16_u32": (packed_vb, ib32, len(indices), packed_bind, packed_bind_msaa),
        "packed_u16_u16": (packed_vb, ib16, len(indices16), packed16_bind, packed16_bind_msaa),
    }
    renderers = {
        "float32_u32": float32,
        "float32_u16": float16_index,
        "packed_u16_u32": packed32,
        "packed_u16_u16": packed16,
    }
    views = []
    for eye in DEFAULT_EYES:
        for renderer in renderers.values():
            renderer.set_eye(eye)
        results = {}
        for label, renderer in renderers.items():
            mesh = packed_meshes.get(label, meshes[label])
            results[label] = run_candidate(
                renderer, mesh, args.frames, args.batches, True)
        reference = results["float32_u32"]["image"]
        row = {"eye": list(eye), "arms": {}}
        for label, result in results.items():
            arm = {key: value for key, value in result.items() if key != "image"}
            arm["image_metrics_vs_float32_u32"] = metric(reference, result["image"])
            row["arms"][label] = arm
        views.append(row)

    means = {}
    for label in renderers:
        p50 = [view["arms"][label]["p50_gpu_ms"] for view in views]
        means[label] = {
            "mean_p50_gpu_ms": float(np.mean(p50)),
            "mean_p50_submit_and_wait_ms": float(np.mean([
                np.median(view["arms"][label]["submit_ms_samples"])
                for view in views])),
            "mean_psnr_db_vs_float32_u32": float(np.mean([
                view["arms"][label]["image_metrics_vs_float32_u32"]["psnr_db"]
                for view in views])),
            "mean_ssim_vs_float32_u32": float(np.mean([
                view["arms"][label]["image_metrics_vs_float32_u32"]["ssim"]
                for view in views])),
            "mean_ldr_flip_vs_float32_u32": float(np.mean([
                view["arms"][label]["image_metrics_vs_float32_u32"]["ldr_flip"]
                for view in views])),
            "mean_silhouette_xor_vs_float32_u32": float(np.mean([
                view["arms"][label]["image_metrics_vs_float32_u32"]["silhouette_xor_fraction"]
                for view in views])),
        }
    base = means["float32_u32"]["mean_p50_gpu_ms"]
    for value in means.values():
        value["gpu_p50_percent_vs_float32_u32"] = (value["mean_p50_gpu_ms"] / base - 1.0) * 100.0

    report = {
        "status": "gpu_vertex_index_factor_screen",
        "asset": args.asset,
        "input": {"path": str(args.input), "sha256": sha256(args.input)},
        "adapter": dict(adapter.info),
        "size": [args.size, args.size], "frames": args.frames,
        "batches": args.batches, "columns": args.columns,
        "instances": args.columns ** 2, "eyes": [list(eye) for eye in DEFAULT_EYES],
        "vertex_count": int(len(vertices)), "face_count": int(len(indices) // 3),
        "bytes": {
            "float32_vertices": int(vertices.nbytes),
            "packed_u16_vertices": int(packed.nbytes),
            "uint32_indices": int(indices.nbytes),
            "uint16_indices": int(indices16.nbytes),
        },
        "packing": packing, "summaries": means, "per_view": views,
        "limitations": [
            "research-only WGPU factor screen; no MMB, Filament, or public API change",
            "offscreen Iris Xe/D3D12 pass, not complete-frame time or phone power",
            "float32_u32 is the image reference, not an original-source quality claim",
        ],
        "script_sha256": sha256(Path(__file__)),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "adapter": report["adapter"],
                      "summaries": means}, indent=2))
    for buffer in (float_vb, packed_vb, ib32, ib16, bounds_buffer):
        buffer.destroy()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Measure GPU-side u16 vertex decode against an identical float32 mesh.

This is a research-only screen.  It keeps topology and positions fixed, stores
position and normal attributes as u16, and reconstructs them in the vertex
shader.  It does not change the MMB format or Filament API.  The first
candidate is the float32 reference; the second is the packed candidate.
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


PACKED_SHADER = """
struct VertexOut {
    @builtin(position) clip: vec4f,
    @location(0) light: f32,
};
struct Bounds {
    low: vec4f,
    scale: vec4f,
};
@group(0) @binding(0) var<uniform> projection: mat4x4f;
@group(0) @binding(1) var<uniform> bounds: Bounds;
override columns: u32 = 1u;

@vertex fn vertex_main(@location(0) qpoint: vec4<u32>,
                       @location(1) qnormal: vec4<u32>,
                       @builtin(instance_index) instance: u32) -> VertexOut {
    let point = bounds.low.xyz + bounds.scale.xyz * vec3f(qpoint.xyz) / 65535.0;
    let normal = normalize(vec3f(qnormal.xyz) / 32767.5 - vec3f(1.0));
    let light = 0.20 + 0.75 * clamp(dot(normal, vec3f(0.36, 0.80, 0.48)), 0.0, 1.0);
    let clip = projection * vec4f(point, 1.0);
    let cell = vec2f(f32(instance % columns), f32(instance / columns));
    let center = (2.0 * cell + 1.0) / f32(columns) - 1.0;
    return VertexOut(vec4f(clip.xy / f32(columns) + center * clip.w, clip.zw), light);
}
@fragment fn fragment_main(in: VertexOut) -> @location(0) vec4f {
    return vec4f(vec3f(in.light), 1.0);
}
"""


def encode_u16(vertices):
    """Return packed vertices, affine bounds, and quantization diagnostics."""
    points = np.asarray(vertices[:, :3], dtype=np.float32)
    normals = np.asarray(vertices[:, 3:6], dtype=np.float32)
    low = points.min(axis=0)
    high = points.max(axis=0)
    scale = np.maximum(high - low, 1e-12)
    qpoints = np.rint((points - low) / scale * 65535.0).clip(0, 65535).astype("<u2")
    normalized = normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    qnormals = np.rint((normalized * 0.5 + 0.5) * 65535.0).clip(0, 65535).astype("<u2")
    packed = np.zeros((len(vertices), 8), dtype="<u2")
    packed[:, :3] = qpoints
    packed[:, 4:7] = qnormals
    decoded_points = low + scale * qpoints.astype(np.float32) / 65535.0
    decoded_normals = qnormals.astype(np.float32) / 32767.5 - 1.0
    decoded_normals /= np.maximum(np.linalg.norm(decoded_normals, axis=1, keepdims=True), 1e-12)
    return packed, np.concatenate((low, [0.0], scale, [0.0])).astype("<f4"), {
        "position_rmse": float(np.sqrt(np.mean((decoded_points - points) ** 2))),
        "normal_rmse": float(np.sqrt(np.mean((decoded_normals - normalized) ** 2))),
        "float32_vertex_bytes": int(len(vertices) * 24),
        "packed_vertex_bytes": int(packed.nbytes),
    }


class PackedOffscreen(Offscreen):
    """Reuse the calibrated Offscreen timing/capture loop with packed input."""

    def configure_packed(self, columns):
        device = self.device
        module = device.create_shader_module(code=PACKED_SHADER)
        buffers = [{
            "array_stride": 16,
            "attributes": [
                {"format": "uint16x4", "offset": 0, "shader_location": 0},
                {"format": "uint16x4", "offset": 8, "shader_location": 1},
            ],
        }]
        kwargs = dict(layout="auto", vertex={"module": module,
                                                "entry_point": "vertex_main",
                                                "constants": {"columns": columns},
                                                "buffers": buffers},
                      fragment={"module": module, "entry_point": "fragment_main",
                                "targets": [{"format": self.output.format}]},
                      depth_stencil={"format": "depth32float", "depth_write_enabled": True,
                                     "depth_compare": "less"},
                      primitive={"topology": "triangle-list", "cull_mode": "none"})
        self.raster = device.create_render_pipeline(**kwargs)
        kwargs["multisample"] = {"count": 4}
        self.raster_msaa = device.create_render_pipeline(**kwargs)
        # The packed path binds the shared camera together with a per-mesh
        # bounds buffer in ``main``.  The original Offscreen camera bind groups
        # cannot be reused because this pipeline has a second binding.

    def draw_geometry(self, rendering, mesh, msaa):
        positions, indices, count, bind_group, bind_group_msaa = mesh
        rendering.set_pipeline(self.raster_msaa if msaa else self.raster)
        rendering.set_bind_group(0, bind_group_msaa if msaa else bind_group)
        rendering.set_vertex_buffer(0, positions)
        rendering.set_index_buffer(indices, "uint32")
        rendering.draw_indexed(count, self.instances)


def metric(reference, candidate):
    delta = reference.astype(np.float64) - candidate.astype(np.float64)
    mse = float(np.mean((delta / 255.0) ** 2))
    return {
        "psnr_db": float(10.0 * np.log10(1.0 / mse)) if mse else float("inf"),
        "ssim": float(structural_similarity(reference, candidate, data_range=255)),
        "ldr_flip": float(gray_flip(reference, candidate)),
        "silhouette_xor_fraction": float(np.mean((reference > 3) != (candidate > 3))),
    }


def run_candidate(offscreen, mesh, frames, batches, capture):
    samples = []
    submit = []
    image = None
    for _ in range(batches):
        timing, maybe_image = offscreen.run(mesh, "msaa4", frames, capture and image is None)
        samples.extend(timing["gpuMs"])
        submit.append(timing["submitAndWaitMs"])
        if maybe_image is not None:
            image = maybe_image
    return {
        "gpu_ms_samples": [float(value) for value in samples],
        "submit_ms_samples": [float(value) for value in submit],
        "p50_gpu_ms": float(np.median(samples)),
        "p95_gpu_ms": float(np.percentile(samples, 95)),
        "image": image,
    }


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
    parser.add_argument("--columns", type=int, default=1,
                        help="instances per axis; columns=100 renders 10,000 instances")
    args = parser.parse_args()
    if args.frames < 2 or args.batches < 1 or args.columns < 1:
        parser.error("frames/batches must be positive and columns must be >= 1")

    vertices, indices = load_ply(args.input)
    packed, bounds, diagnostics = encode_u16(vertices)
    adapter = select_adapter(args.device, args.backend)
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    float_offscreen = Offscreen(device, args.size, args.size, args.columns, False)
    packed_offscreen = PackedOffscreen(device, args.size, args.size, args.columns, False)
    packed_offscreen.configure_packed(args.columns)

    float_vb = device.create_buffer_with_data(data=np.ascontiguousarray(vertices),
                                              usage=wgpu.BufferUsage.VERTEX)
    packed_vb = device.create_buffer_with_data(data=packed, usage=wgpu.BufferUsage.VERTEX)
    ib = device.create_buffer_with_data(data=np.ascontiguousarray(indices),
                                        usage=wgpu.BufferUsage.INDEX)
    bounds_buffer = device.create_buffer_with_data(
        data=bounds, usage=wgpu.BufferUsage.UNIFORM)
    def create_bind_group(pipeline):
        return device.create_bind_group(
        layout=pipeline.get_bind_group_layout(0),
        entries=[
            {"binding": 0, "resource": {"buffer": packed_offscreen.camera_uniform}},
            {"binding": 1, "resource": {"buffer": bounds_buffer}},
        ])
    bind_group = create_bind_group(packed_offscreen.raster)
    bind_group_msaa = create_bind_group(packed_offscreen.raster_msaa)
    float_mesh = (float_vb, ib, len(indices))
    packed_mesh = (packed_vb, ib, len(indices), bind_group, bind_group_msaa)
    views = []
    for eye in DEFAULT_EYES:
        float_offscreen.set_eye(eye)
        packed_offscreen.set_eye(eye)
        float_result = run_candidate(float_offscreen, float_mesh, args.frames, args.batches, True)
        packed_result = run_candidate(packed_offscreen, packed_mesh, args.frames, args.batches, True)
        image_metrics = metric(float_result["image"], packed_result["image"])
        views.append({"eye": list(eye), "float32": {
            key: value for key, value in float_result.items() if key != "image"},
            "packed_u16": {
                key: value for key, value in packed_result.items() if key != "image"},
            "image_metrics": image_metrics})

    float_ms = [row["float32"]["p50_gpu_ms"] for row in views]
    packed_ms = [row["packed_u16"]["p50_gpu_ms"] for row in views]
    report = {
        "status": "gpu_packed_vertex_decode_screen",
        "asset": args.asset,
        "input": {"path": str(args.input), "sha256": sha256(args.input)},
        "adapter": dict(adapter.info),
        "size": [args.size, args.size], "frames": args.frames, "batches": args.batches,
        "columns": args.columns, "instances": args.columns ** 2,
        "eyes": [list(eye) for eye in DEFAULT_EYES],
        "diagnostics": diagnostics,
        "summaries": {
            "float32": {"mean_p50_gpu_ms": float(np.mean(float_ms)),
                        "mean_upload_vertex_bytes": diagnostics["float32_vertex_bytes"]},
            "packed_u16": {"mean_p50_gpu_ms": float(np.mean(packed_ms)),
                           "mean_upload_vertex_bytes": diagnostics["packed_vertex_bytes"]},
        },
        "delta": {
            "vertex_bytes_fraction": 1.0 - diagnostics["packed_vertex_bytes"] /
            diagnostics["float32_vertex_bytes"],
            "gpu_p50_ms": float(np.mean(packed_ms) - np.mean(float_ms)),
            "gpu_p50_percent": float((np.mean(packed_ms) / np.mean(float_ms) - 1.0) * 100.0),
            "psnr_db": float(np.mean([row["image_metrics"]["psnr_db"] for row in views])),
            "ssim": float(np.mean([row["image_metrics"]["ssim"] for row in views])),
            "ldr_flip": float(np.mean([row["image_metrics"]["ldr_flip"] for row in views])),
            "silhouette_xor_fraction": float(np.mean(
                [row["image_metrics"]["silhouette_xor_fraction"] for row in views])),
        },
        "per_view": views,
        "limitations": [
            "research-only shader; no MMB, Filament, or production API change",
            "global affine bounds rather than the rate-adaptive cluster sidecar",
            "offscreen Iris Xe/D3D12 pass, not complete frame time or phone power",
            "the float32 candidate is the image reference, not an original-source quality claim",
        ],
        "script_sha256": sha256(Path(__file__)),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "adapter": report["adapter"],
                      "delta": report["delta"]}, indent=2))
    for buffer in (float_vb, packed_vb, ib, bounds_buffer):
        buffer.destroy()


if __name__ == "__main__":
    main()

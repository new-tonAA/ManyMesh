#!/usr/bin/env python3
"""Capture D3D12 front/back-facing masks for pinned ManyMesh parity geometry."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import binary_erosion

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
import probe_cpu_msaa_surrogate_fidelity as fidelity

from bench_component_gpu import Offscreen, select_adapter
from bench_contour_priority_aa import upload
from bench_cluster_dag_multicut_final_msaa import camera_matrix


SIZE = 640
SHADER = r"""
struct VertexOut {
    @builtin(position) clip: vec4f,
    @location(0) light: f32,
};
@group(0) @binding(0) var<uniform> projection: mat4x4f;
override columns: u32 = 1u;
@vertex fn vertex_main(@location(0) point: vec3f, @location(1) normal: vec3f,
                       @builtin(instance_index) instance: u32) -> VertexOut {
    let light = 0.20 + 0.75 * clamp(dot(normal, vec3f(0.36, 0.80, 0.48)), 0.0, 1.0);
    let clip = projection * vec4f(point, 1.0);
    let cell = vec2f(f32(instance % columns), f32(instance / columns));
    let center = (2.0 * cell + 1.0) / f32(columns) - 1.0;
    return VertexOut(vec4f(clip.xy / f32(columns) + center * clip.w, clip.zw), light);
}
@fragment fn fragment_main(in: VertexOut, @builtin(front_facing) front: bool)
    -> @location(0) vec4f {
    if (front) { return vec4f(0.0, 1.0, 0.0, 1.0); }
    return vec4f(1.0, 0.0, 0.0, 1.0);
}
"""


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def make_pipeline(device, raster):
    import wgpu

    module = device.create_shader_module(code=SHADER)
    return device.create_render_pipeline(
        layout="auto",
        vertex={"module": module, "entry_point": "vertex_main",
                "constants": {"columns": 1}, "buffers": [{
                    "array_stride": 24, "attributes": [
                        {"format": "float32x3", "offset": 0, "shader_location": 0},
                        {"format": "float32x3", "offset": 12, "shader_location": 1}]}]},
        fragment={"module": module, "entry_point": "fragment_main",
                  "targets": [{"format": raster.output.format}]},
        depth_stencil={"format": "depth32float", "depth_write_enabled": True,
                       "depth_compare": "less"},
        primitive={"topology": "triangle-list", "cull_mode": "none"})


def draw(device, raster, pipeline, mesh, basis):
    import wgpu

    uniform = camera_matrix(raster, basis)
    camera = device.create_bind_group(
        layout=pipeline.get_bind_group_layout(0),
        entries=[{"binding": 0, "resource": {"buffer": uniform}}])
    encoder = device.create_command_encoder()
    rendering = encoder.begin_render_pass(
        color_attachments=[{"view": raster.output_view, "load_op": "clear",
                            "store_op": "store", "clear_value": (0, 0, 0, 1)}],
        depth_stencil_attachment={"view": raster.depth, "depth_load_op": "clear",
                                  "depth_store_op": "discard", "depth_clear_value": 1.0})
    rendering.set_pipeline(pipeline)
    rendering.set_bind_group(0, camera)
    rendering.set_vertex_buffer(0, mesh[0])
    rendering.set_index_buffer(mesh[1], "uint32")
    rendering.draw_indexed(mesh[2])
    rendering.end()
    device.queue.submit([encoder.finish()])
    payload = device.queue.read_texture(
        {"texture": raster.output},
        {"bytes_per_row": 4 * SIZE, "rows_per_image": SIZE},
        (SIZE, SIZE, 1))
    image = np.frombuffer(payload, dtype=np.uint8).reshape(SIZE, SIZE, 4).copy()
    uniform.destroy()
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    import wgpu

    common = fidelity.load_inputs(args.source, args.geometry, args.prior_receipt)
    positions, faces, source_positions, source_faces, bases, source_path, geometry_path, prior_path = common
    adapter = select_adapter("Intel(R) Iris(R) Xe Graphics", "D3D12")
    if adapter.info.get("adapter_type") != "IntegratedGPU" or \
            adapter.info.get("backend_type") != "D3D12":
        raise RuntimeError(f"Refusing non-Iris-Xe adapter: {dict(adapter.info)}")
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    raster = Offscreen(device, SIZE, SIZE, 1, False)
    pipeline = make_pipeline(device, raster)
    source_mesh = upload(device, source_positions, source_faces)
    candidate_mesh = upload(device, positions, faces)
    captures = {"source": [], "candidate": []}
    rows = []
    structure = np.ones((5, 5), dtype=bool)
    for arm, mesh in (("source", source_mesh), ("candidate", candidate_mesh)):
        for view_index, basis in zip(fidelity.VIEW_INDICES, bases, strict=True):
            image = draw(device, raster, pipeline, mesh, basis)
            captures[arm].append(image)
            front = (image[..., 1] > 127) & (image[..., 0] < 127)
            back = (image[..., 0] > 127) & (image[..., 1] < 127)
            visible = front | back
            interior = binary_erosion(visible, structure=structure, border_value=0)
            rows.append({
                "arm": arm,
                "view_index": view_index,
                "visible_pixels": int(np.count_nonzero(visible)),
                "front_pixels": int(np.count_nonzero(front)),
                "back_pixels": int(np.count_nonzero(back)),
                "back_fraction_visible": float(np.count_nonzero(back) /
                                                 max(np.count_nonzero(visible), 1)),
                "interior_pixels": int(np.count_nonzero(interior)),
                "back_fraction_interior": float(np.count_nonzero(back & interior) /
                                                 max(np.count_nonzero(interior), 1)),
            })
    for buffer in (*source_mesh[:2], *candidate_mesh[:2]):
        buffer.destroy()
    captures = {key: np.stack(value) for key, value in captures.items()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    archive = args.out.with_suffix(".npz")
    np.savez_compressed(archive, **captures)
    result = {
        "status": "d3d12_backface_capture_complete",
        "source_sha256": digest(source_path),
        "geometry_sha256": digest(geometry_path),
        "prior_receipt_sha256": digest(prior_path),
        "protocol_sha256": digest(args.protocol),
        "script_sha256": digest(Path(__file__)),
        "archive_sha256": digest(archive),
        "archive_bytes": archive.stat().st_size,
        "adapter": dict(adapter.info),
        "wgpu_version": importlib.metadata.version("wgpu"),
        "resolution": [SIZE, SIZE],
        "cull_mode": "none",
        "front_color_rgba8": [0, 255, 0, 255],
        "back_color_rgba8": [255, 0, 0, 255],
        "view_indices": list(fidelity.VIEW_INDICES),
        "rows": rows,
    }
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "rows": rows,
                      "adapter": dict(adapter.info), "out": str(args.out)}))


if __name__ == "__main__":
    main()

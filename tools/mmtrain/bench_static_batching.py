"""Measure static scene batching without changing geometry or shading.

The control keeps the mixed-scene source/cluster meshes and transforms fixed.
The candidate bakes each instance transform into one interleaved vertex/index
buffer, reducing one indexed draw per asset group to one indexed draw.  This is
an engineering control, not a novelty claim; quality must remain identical.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import wgpu

from bench_mixed_scenes import (SCENES, SceneRaster, SceneReference, gpu_mesh,
                                load_asset_buffers, run_view, scene_instances,
                                sha)
from bench_component_gpu import load_export, select_adapter
from bench_sparse_silhouette_guide import score
from bench_silhouette_guide_fusion import PINNED


BATCH_SHADER = """
struct VertexOutput {
    @builtin(position) position: vec4f,
    @location(0) light: f32,
};
@group(0) @binding(0) var<uniform> view_projection: mat4x4f;
@vertex fn vertex_main(@location(0) position: vec3f, @location(1) normal: vec3f)
    -> VertexOutput {
    let light = 0.20 + 0.75 * clamp(dot(normal, vec3f(0.36, 0.80, 0.48)), 0.0, 1.0);
    return VertexOutput(view_projection * vec4f(position, 1.0), light);
}
@fragment fn fragment_main(in: VertexOutput) -> @location(0) vec4f {
    return vec4f(vec3f(in.light), 1.0);
}
"""


class BatchRaster(SceneRaster):
    def configure_raster(self, columns):
        # Keep the original per-asset pipelines available for the control.
        from bench_mixed_scenes import SceneGeometry
        SceneGeometry.configure_raster(self, columns)
        module = self.device.create_shader_module(code=BATCH_SHADER)
        buffers = [{"array_stride": 24, "step_mode": "vertex", "attributes": [
            {"format": "float32x3", "offset": 0, "shader_location": 0},
            {"format": "float32x3", "offset": 12, "shader_location": 1}]}]
        self.batch_pipelines = {}
        self.batch_groups = {}
        for samples in (1, 4):
            pipeline = self.device.create_render_pipeline(
                layout="auto",
                vertex={"module": module, "entry_point": "vertex_main", "buffers": buffers},
                fragment={"module": module, "entry_point": "fragment_main",
                          "targets": [{"format": self.output.format}]},
                depth_stencil={"format": "depth32float", "depth_write_enabled": True,
                               "depth_compare": "less"},
                primitive={"topology": "triangle-list", "cull_mode": "none"},
                multisample={"count": samples})
            group = self.device.create_bind_group(
                layout=pipeline.get_bind_group_layout(0),
                entries=[{"binding": 0, "resource": {"buffer": self.projection}}])
            self.batch_pipelines[samples] = pipeline
            self.batch_groups[samples] = group

    def draw_geometry(self, rendering, draws, msaa):
        if self.batch_mode:
            positions, indices, count = draws[0]
            samples = 4 if msaa else 1
            rendering.set_pipeline(self.batch_pipelines[samples])
            rendering.set_bind_group(0, self.batch_groups[samples])
            rendering.set_vertex_buffer(0, positions)
            rendering.set_index_buffer(indices, "uint32")
            rendering.draw_indexed(count)
            return
        from bench_mixed_scenes import SceneGeometry
        SceneGeometry.draw_geometry(self, rendering, draws, msaa)


def bake_mesh(device, cpu_meshes, groups, kind):
    vertices_out = []
    indices_out = []
    vertex_offset = 0
    for asset, transforms in groups.items():
        vertices, indices = cpu_meshes[asset][kind]
        positions = vertices[:, :3]
        normals = vertices[:, 3:]
        for tx, ty, tz, scale, cs, sn in transforms:
            p = positions.copy()
            n = normals.copy()
            px = cs * p[:, 0] + sn * p[:, 2]
            pz = cs * p[:, 2] - sn * p[:, 0]
            nx = cs * n[:, 0] + sn * n[:, 2]
            nz = cs * n[:, 2] - sn * n[:, 0]
            p[:, 0], p[:, 1], p[:, 2] = scale * px + tx, scale * p[:, 1] + ty, scale * pz + tz
            n[:, 0], n[:, 2] = nx, nz
            vertices_out.append(np.column_stack((p, n)).astype(np.float32, copy=False))
            indices_out.append(indices + vertex_offset)
            vertex_offset += len(vertices)
    vertices = np.ascontiguousarray(np.concatenate(vertices_out), dtype=np.float32)
    indices = np.ascontiguousarray(np.concatenate(indices_out), dtype=np.uint32)
    return gpu_mesh(device, vertices, indices)


def load_cpu_meshes(root, manifest, cuts_root, cuts, device):
    cpu = {}
    gpu = load_asset_buffers(device, root, manifest, cuts_root, cuts)
    for asset, spec in manifest["assets"].items():
        rows = {}
        for kind in ("source", "qem", "parts"):
            vertices, indices = load_export(root / asset / f"{kind}.ply", spec["exports"][kind])
            rows[kind] = (vertices.reshape(-1, 6), indices)
        source_vertices = rows["source"][0]
        for depth in (1, 2):
            info = cuts["assets"][asset]["cuts"][f"cluster{depth}"]
            index_path = cuts_root / asset / f"cluster-depth{depth}.npy"
            rows[f"cluster{depth}"] = (source_vertices,
                                        np.load(index_path, allow_pickle=False))
        cpu[asset] = rows
    return cpu, gpu


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--meshes", type=Path, required=True)
    parser.add_argument("--stock", type=Path, required=True)
    parser.add_argument("--shader-root", type=Path, required=True)
    parser.add_argument("--source-lists", type=Path, nargs="+", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scene", choices=tuple(SCENES), default="display-wall")
    parser.add_argument("--first-view", action="store_true")
    parser.add_argument("--frames", type=int, default=16)
    parser.add_argument("--batches", type=int, default=3)
    args = parser.parse_args()
    if any(sha((args.shader_root / name).read_bytes()) != expected
           for name, expected in PINNED.items()):
        raise ValueError("Changed Bevy input")

    manifest_data = json.loads(args.manifest.read_text(encoding="utf-8"))
    cuts_data = (args.stock / "cluster-cuts.json").read_bytes()
    cuts = json.loads(cuts_data)
    if cuts["manifest_sha256"] != sha(args.manifest.read_bytes()):
        raise ValueError("Stock cuts do not match the frozen manifest")
    adapter = select_adapter("Iris(R) Xe", "D3D12")
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    width, height = 1280, 720
    control = SceneRaster(device, width, height, args.shader_root)
    candidate = BatchRaster(device, width, height, args.shader_root)
    candidate.batch_mode = True
    reference = SceneReference(device, 2 * width, 2 * height, 1, False)
    cpu, buffers = load_cpu_meshes(args.meshes, manifest_data, args.stock, cuts, device)
    groups, eyes = scene_instances(args.scene)
    transforms = {k: device.create_buffer_with_data(data=v, usage=wgpu.BufferUsage.VERTEX)
                  for k, v in groups.items()}
    control_plans = {kind: [(*buffers[k][kind], transforms[k], len(group))
                            for k, group in groups.items()]
                    for kind in ("source", "qem", "parts", "cluster1", "cluster2")}
    batch_plans = {kind: [bake_mesh(device, cpu, groups, kind)]
                   for kind in ("source", "qem", "parts", "cluster1", "cluster2")}
    settings = (("source-msaa4", "source", "msaa4"),
                ("cluster2-msaa4", "cluster2", "msaa4"))
    report = {"scene": args.scene, "views": [], "adapter": dict(adapter.info),
              "manifest_sha256": sha(args.manifest.read_bytes()),
              "stock_manifest_sha256": sha(cuts_data), "frames_per_batch": args.frames,
              "batches": args.batches, "settings": settings,
              "candidate": "one static indexed draw with baked instance transforms",
              "scripts": {name: sha(Path(__file__).with_name(name).read_bytes())
                          for name in (Path(__file__).name, "bench_mixed_scenes.py",
                                       "bench_component_gpu.py")}}
    for i, eye in enumerate(eyes[:1] if args.first_view else eyes):
        control.camera_at(eye)
        candidate.camera_at(eye)
        reference.camera_at(eye)
        _, high = reference.run(control_plans["source"], "msaa4", 1, True)
        ref = high.reshape(height, 2, width, 2).mean(axis=(1, 3))
        row = {"eye": eye, "control": {}, "candidate": {}}
        for label, raster, plans in (("control", control, control_plans),
                                     ("candidate", candidate, batch_plans)):
            values = {}
            for mode, kind, option in settings:
                raster.batch_mode = label == "candidate"
                for _ in range(8):
                    raster.run(plans[kind], option, 1, False)
                samples = []
                for batch in range(args.batches):
                    timing, _ = raster.run(plans[kind], option, args.frames, False)
                    samples.extend(timing["gpuMs"])
                timing, image = raster.run(plans[kind], option, 1, True)
                values[mode] = {"gpu_ms": samples,
                               "image_sha256": hashlib.sha256(image.tobytes()).hexdigest(),
                               "quality": score(
                                   __import__("bench_component_gpu").linear_gray_to_srgb(ref),
                                   __import__("bench_component_gpu").linear_gray_to_srgb(image))}
            row[label] = values
        row["draws"] = {"control": len(control_plans["source"]), "candidate": 1}
        report["views"].append(row)
        print(i, {label: {mode: round(float(np.median(data["gpu_ms"])), 4)
                         for mode, data in values.items()}
                  for label, values in (("control", row["control"]),
                                        ("candidate", row["candidate"]))}, flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

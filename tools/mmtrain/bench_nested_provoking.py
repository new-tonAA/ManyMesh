"""Iris Xe flat-normal benchmark with fixed cache order and matched attributes."""
import argparse
import json
from pathlib import Path
import time

from screen_nested_provoking import HERE, check, digest, meshes, np, require, streams
from provoking_inputs import GPU, PARENTS, ROOT, packed_flat, read_ply
from bench_component_gpu import (Offscreen, RASTER_SHADER, linear_gray_to_srgb, projection_matrix,
                                 select_adapter)
from PIL import Image
import wgpu

PROTOCOL = HERE/"NESTED_PROVOKING_GPU_20261220.md"
SCREEN = HERE/"nested_provoking_raw_20261220.json"
ARMS = "GDRNEP"
SECOND = ARMS[3:]+ARMS[:3]
ORDERS = (ARMS, ARMS[::-1], SECOND, SECOND[::-1])
FLAT = RASTER_SHADER.replace("@location(0) light:", "@location(0) @interpolate(flat) light:")
PULL = """
enable primitive_index;
@group(0) @binding(0) var<uniform> projection: mat4x4f;
@group(0) @binding(1) var<storage, read> normals: array<f32>;
override columns: u32 = 1u;
@vertex fn vertex_main(@location(0) point: vec3f, @builtin(instance_index) instance: u32)
    -> @builtin(position) vec4f {
    let clip = projection * vec4f(point, 1.0);
    let cell = vec2f(f32(instance % columns), f32(instance / columns));
    let center = (2.0 * cell + 1.0) / f32(columns) - 1.0;
    return vec4f(clip.xy / f32(columns) + center * clip.w, clip.zw);
}
@fragment fn fragment_main(@builtin(primitive_index) face: u32) -> @location(0) vec4f {
    let i = face * 3u;
    let normal = vec3f(normals[i], normals[i+1u], normals[i+2u]);
    let light = 0.20 + 0.75 * clamp(dot(normal, vec3f(0.36, 0.80, 0.48)), 0.0, 1.0);
    return vec4f(vec3f(light), 1.0);
}
"""


class Raster(Offscreen):
    def configure_raster(self, columns):
        self.camera_uniform = self.device.create_buffer_with_data(
                data=projection_matrix(self.width, self.height),
                usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
        self.pipes = {}
        for pull, code in ((False, FLAT), (True, PULL)):
            shader = self.device.create_shader_module(code=code)
            attrs = [{"format": "float32x3", "offset": 0, "shader_location": 0}]
            if not pull:
                attrs.append({"format": "float32x3", "offset": 12, "shader_location": 1})
            self.pipes[pull] = self.device.create_render_pipeline(
                layout="auto", vertex={"module": shader, "entry_point": "vertex_main",
                "constants": {"columns": columns},
                "buffers": [{"array_stride": 12 if pull else 24, "attributes": attrs}]},
                fragment={"module": shader, "entry_point": "fragment_main",
                          "targets": [{"format": self.output.format}]},
                depth_stencil={"format": "depth32float", "depth_write_enabled": True,
                               "depth_compare": "less"},
                primitive={"topology": "triangle-list", "cull_mode": "none"},
                multisample={"count": 4})

    def upload(self, v, idx, normal=None):
        buffers = []
        for arr, usage in zip((v, idx, normal), (wgpu.BufferUsage.VERTEX, wgpu.BufferUsage.INDEX,
                                                wgpu.BufferUsage.STORAGE)):
            if arr is not None:
                buffers.append(self.device.create_buffer_with_data(data=arr, usage=usage))
        pipe = self.pipes[normal is not None]
        entries = [{"binding": 0, "resource": {"buffer": self.camera_uniform}}]
        if normal is not None:
            entries.append({"binding": 1, "resource": {"buffer": buffers[2]}})
        group = self.device.create_bind_group(layout=pipe.get_bind_group_layout(0), entries=entries)
        return buffers, pipe, group, idx.size

    def draw_geometry(self, rendering, mesh, msaa):
        buffers, pipe, group, n = mesh
        require(msaa, "expected 4x MSAA")
        rendering.set_pipeline(pipe)
        rendering.set_bind_group(0, group)
        rendering.set_vertex_buffer(0, buffers[0])
        rendering.set_index_buffer(buffers[1], "uint32")
        rendering.draw_indexed(n, self.instances)


def prepare(source, vertices, cache):
    sv, sf = read_ply(source)
    sv = sv.astype(float)
    center = (sv.max(axis=0)+sv.min(axis=0))/2
    scale = 1.3/np.ptp(sv, axis=0).max()
    faces = np.asarray(cache["faces"], dtype=np.uint32).reshape(-1, 3)
    flat, idx = packed_flat(vertices.astype(float), faces, center, scale)
    p = np.ascontiguousarray((vertices.astype(float)-center)*scale, dtype=np.float32)
    normal = np.ascontiguousarray(flat[::3, 3:])
    require(np.array_equal(flat[:, :3], p[faces].reshape(-1, 3)), "position rounding")
    data = dict(source=packed_flat(sv, sf, center, scale), E=(flat, idx), P=(p, faces, normal))
    for mode, f, slots, table, _, _ in streams(cache):
        check(f, slots, table)
        key = {"upstream": "G", "routing": "R", "global": "global", "nested": "N"}[mode]
        buf = np.zeros((len(table), 6), dtype=np.float32)
        buf[:, :3] = p[table]
        buf[:len(normal), 3:] = normal
        data[key] = buf, np.asarray(slots, dtype=np.uint32)
    require(all(np.array_equal(a, b) for a, b in zip(data.pop("global"), data["G"])),
            "global baseline differs")
    data["D"] = data["G"]
    return data


def trials(folder):
    require(digest(GPU) == "986dcd414a54ad0fd9ea33f2e79a521f73dd4ac28ef316e4bc06a12717075509"
            and digest(SCREEN) == "d86f47a459871f736c5d632e2f013f8775989a1b9d4708db2edd6921ee728aa6"
            and digest(PARENTS) == "c9ca1ed2f7611bb5d3674cbda954d551e36cd6e53fd638dd7a823c8110ae8c1f",
            "protocol changed")
    screen = json.loads(SCREEN.read_text())
    require(digest(HERE/"nested_provoking.py") == screen["scripts"]["nested_provoking"],
            "solver changed")
    history = {r["name"]: r for r in json.loads(PARENTS.read_text())["rows"] if r["columns"] == 1}
    for name, paths, v, up in meshes(folder):
        yield name, paths, v, up["cache"], history[name]


def capture(gpu, trial, columns, folder):
    name, paths, v, cache, old = trial
    start = time.perf_counter()
    data = prepare(paths["source"], v, cache)
    built = time.perf_counter()
    meshes = {k: gpu.upload(*arr) for k, arr in data.items()}
    ready = time.perf_counter()
    sizes = {k: sum(x.nbytes for x in arr) for k, arr in data.items()}
    require(sizes["G"] == sizes["R"] == sizes["N"], "unequal provoking budget")
    views = []
    try:
        for vi, prev in enumerate(old["views"][:3]):
            gpu.set_eye(prev["eye"])
            row = dict(eye=prev["eye"], times=[], png={})
            for j, order in enumerate(ORDERS):
                sweep = {}
                for key in (["source"] if j == 0 else [])+list(order):
                    duration, gray = gpu.run(meshes[key], "msaa4", 1 if key == "source" else 16, j == 0)
                    if key != "source":
                        sweep[key] = duration["gpuMs"]
                    if j == 0:
                        png = folder/f"{vi}_{key}.png"
                        rgba = np.empty((512, 512, 4), dtype=np.uint8)
                        rgba[..., :3] = linear_gray_to_srgb(gray)[..., None]
                        rgba[..., 3] = 255
                        Image.fromarray(rgba).save(png)
                        row["png"][key] = digest(png)
                row["times"].append(sweep)
            views.append(row)
    finally:
        for buffers, *_ in meshes.values():
            for b in buffers:
                b.destroy()
    return dict(name=name, columns=columns, adapter=old["adapter"], views=views, sizes=sizes,
                prepare_s=built-start, upload_s=ready-built, capture_s=time.perf_counter()-ready,
                script=digest(Path(__file__)), screen=digest(SCREEN), protocol=digest(PROTOCOL))


def manifest(root, rows):
    lookup = {}
    lines = []
    for row in rows:
        label = row["name"]+"-"+str(row["columns"])
        prefix = (root.resolve()/label).relative_to(ROOT).as_posix()
        for i, view in enumerate(row["views"]):
            for arm in ARMS:
                pair = view["png"]["source"], view["png"][arm]
                if pair not in lookup:
                    key = f"{label}-{i}-{arm}"
                    lookup[pair] = key
                    lines.append(f"{key}\t{prefix}/{i}_source.png\t{prefix}/{i}_{arm}.png")
    return lookup, "\n".join(lines)+"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True)
    adapter = select_adapter("Iris(R) Xe", "D3D12")
    device = adapter.request_device_sync(required_features=["timestamp-query", "primitive-index"])
    rows = []
    try:
        renderers = {c: Raster(device, 512, 512, c, False) for c in (1, 8)}
        for trial in trials(args.folder):
            require(dict(adapter.info) == trial[-1]["adapter"], "different device")
            for c, gpu in renderers.items():
                folder = args.out/(trial[0]+"-"+str(c))
                record = folder/"capture.json"
                if not record.exists():
                    folder.mkdir()
                    row = capture(gpu, trial, c, folder)
                    record.write_text(json.dumps(row, allow_nan=False))
                row = json.loads(record.read_text())
                require(row["script"] == digest(Path(__file__)) and row["protocol"] == digest(PROTOCOL)
                        and row["name"] == trial[0] and row["columns"] == c, "capture mismatch")
                print(row["name"], c, round(row["capture_s"], 2),
                      [len(set(v["png"][k] for k in ARMS)) for v in row["views"]], flush=True)
                rows.append(row)
        lookup, lines = manifest(args.out, rows)
        with (args.out/"pairs.tsv").open("x", encoding="utf-8") as out:
            out.write(lines)
        print("unique pairs", len(lookup))
    finally:
        device.destroy()


if __name__ == "__main__":
    main()

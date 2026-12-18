#!/usr/bin/env python3
"""Matched D3D12 transfer screen for ManyMesh vs meshoptimizer on an independent asset."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmgeo"))
sys.path.insert(0, str(ROOT / "out/image-quality-deps"))
from bench_component_gpu import Offscreen, linear_gray_to_srgb, select_adapter  # noqa: E402
import flip_evaluator  # noqa: E402


def mesh_data(path):
    if path.suffix.lower() == ".obj":
        vertices, faces = [], []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            fields = line.split()
            if not fields:
                continue
            if fields[0] == "v":
                vertices.append([float(x) for x in fields[1:4]])
            elif fields[0] == "f":
                face = []
                for token in fields[1:]:
                    index = int(token.split("/", 1)[0])
                    face.append(index - 1 if index > 0 else len(vertices) + index)
                if len(face) != 3:
                    raise ValueError(f"non-triangle face in {path}")
                faces.append(face)
        return np.asarray(vertices, dtype=np.float64), np.asarray(faces, dtype=np.int64)
    payload = path.read_bytes()
    marker = b"end_header\n"
    offset = payload.find(marker)
    if offset < 0:
        raise ValueError(f"missing PLY header terminator: {path}")
    header = payload[:offset].decode("ascii")
    binary = payload[offset + len(marker):]
    lines = header.splitlines()
    vertex_line = next(i for i, row in enumerate(lines) if row.startswith("element vertex"))
    face_line = next(i for i, row in enumerate(lines) if row.startswith("element face"))
    vertex_count = int(lines[vertex_line].split()[2])
    face_count = int(lines[face_line].split()[2])
    vertex_properties = lines[vertex_line + 1:face_line]
    if any(not row.startswith("property float ") for row in vertex_properties):
        raise ValueError(f"unsupported non-float PLY vertex property: {path}")
    floats_per_vertex = len(vertex_properties)
    vertex_bytes = vertex_count * floats_per_vertex * 4
    face_properties = lines[face_line + 1:]
    face_stride = 13 + 4 * sum(row in {
        "property uint material_id", "property uint submesh_id"} for row in face_properties)
    if len(binary) != vertex_bytes + face_count * face_stride:
        raise ValueError(f"unsupported PLY payload size: {path}")
    vertices = np.frombuffer(binary, dtype="<f4", count=vertex_count * floats_per_vertex)
    vertices = vertices.reshape(vertex_count, floats_per_vertex)[:, :3].astype(np.float64)
    face_dtype = np.dtype([("count", "u1"), ("index", "<u4", (3,))] +
                          ([ ("material", "<u4") ] if face_stride >= 17 else []) +
                          ([ ("submesh", "<u4") ] if face_stride >= 21 else []))
    face_rows = np.frombuffer(binary, dtype=face_dtype, offset=vertex_bytes, count=face_count)
    if np.any(face_rows["count"] != 3):
        raise ValueError(f"non-triangle face in {path}")
    return vertices, face_rows["index"].astype(np.int64)


def packed_flat(vertices, faces, center, scale):
    triangles = vertices[faces]
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    if np.any(lengths <= 1e-18):
        raise ValueError("degenerate triangle in render input")
    normals /= lengths[:, None]
    positions = ((triangles - center) * scale).astype(np.float32).reshape(-1, 3)
    repeated_normals = np.repeat(normals.astype(np.float32), 3, axis=0)
    packed = np.ascontiguousarray(np.column_stack((positions, repeated_normals)), dtype=np.float32)
    indices = np.arange(len(packed), dtype=np.uint32)
    return packed, indices


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--manymesh", type=Path, required=True)
    p.add_argument("--meshopt", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--asset-label", default="unspecified asset")
    p.add_argument("--size", type=int, default=512)
    p.add_argument("--frames", type=int, default=32)
    a = p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    source_v, source_f = mesh_data(a.source)
    manymesh_v, manymesh_f = mesh_data(a.manymesh)
    meshopt_v, meshopt_f = mesh_data(a.meshopt)
    bounds = np.vstack((source_v.min(axis=0), source_v.max(axis=0)))
    center = (bounds[0] + bounds[1]) * 0.5
    scale = 1.3 / float(np.max(bounds[1] - bounds[0]))
    arms = {
        "source": packed_flat(source_v, source_f, center, scale),
        "manymesh": packed_flat(manymesh_v, manymesh_f, center, scale),
        "meshoptimizer": packed_flat(meshopt_v, meshopt_f, center, scale),
    }
    adapter = select_adapter("Iris(R) Xe", "D3D12")
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    gpu = Offscreen(device, a.size, a.size, 1, False)
    buffers = {}
    for name, (verts, inds) in arms.items():
        buffers[name] = (
            device.create_buffer_with_data(data=verts, usage=__import__("wgpu").BufferUsage.VERTEX),
            device.create_buffer_with_data(data=inds, usage=__import__("wgpu").BufferUsage.INDEX),
            len(inds),
        )
    # Frozen view-sphere expansion: retain the original three eyes and add a
    # deterministic 21-point Fibonacci sphere at the same camera radius.
    views = [(1.3, 0.55, 2.8), (-1.3, 0.55, 2.8), (0.0, 1.4, 2.8)]
    radius = 3.15
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(21):
        y = 1.0 - 2.0 * (i + 0.5) / 21.0
        radial = math.sqrt(1.0 - y * y)
        phi = golden_angle * i
        views.append((radius * radial * math.cos(phi), radius * y,
                      radius * radial * math.sin(phi)))
    result = {"status": "running", "asset": a.asset_label,
              "adapter": dict(adapter.info), "renderer": "repository bench_component_gpu Offscreen, D3D12, 4x MSAA",
              "size": [a.size, a.size], "views": [], "face_counts": {k: int(len(v[1]) // 3) for k, v in arms.items()},
              "normal_policy": "flat face normals on all arms", "frames_per_timing_sweep": a.frames,
              "source_sha256": hashlib.sha256(a.source.read_bytes()).hexdigest(),
              "manymesh_sha256": hashlib.sha256(a.manymesh.read_bytes()).hexdigest(),
              "meshoptimizer_sha256": hashlib.sha256(a.meshopt.read_bytes()).hexdigest()}
    a.out.mkdir(parents=True)
    try:
        for vi, eye in enumerate(views):
            gpu.set_eye(eye)
            images, timings = {}, {}
            for name in arms:
                _, gray = gpu.run(buffers[name], "msaa4", a.frames, True)
                srgb = linear_gray_to_srgb(gray)
                rgba = np.empty((a.size, a.size, 4), dtype=np.uint8)
                rgba[..., :3] = srgb[..., None]
                rgba[..., 3] = 255
                Image.fromarray(rgba).save(a.out / f"{vi}_{name}.png")
                images[name] = np.repeat(srgb[..., None], 3, axis=2)
            for sweep in (tuple(arms), tuple(reversed(arms))):
                row = {}
                for name in sweep:
                    timing, _ = gpu.run(buffers[name], "msaa4", a.frames, False)
                    row[name] = {"gpuMs_p50": float(np.median(timing["gpuMs"])),
                                 "gpuMs_p95": float(np.quantile(timing["gpuMs"], .95))}
                timings.setdefault("sweeps", []).append(row)
            ref = images["source"].astype(np.float64) / 255.0
            scored = {}
            for name in ("manymesh", "meshoptimizer"):
                im = images[name].astype(np.float64) / 255.0
                mse = float(np.mean((ref - im) ** 2))
                # Renderer clears to black; flat shading's foreground value is nonzero.
                mask_ref, mask_im = np.any(images["source"] > 0, axis=2), np.any(images[name] > 0, axis=2)
                _, flip, _ = flip_evaluator.evaluate(ref, im, "LDR", inputsRGB=True,
                                                     applyMagma=False, parameters={"ppd": 67.0})
                scored[name] = {"psnr_db": None if mse == 0 else float(-10 * np.log10(mse)),
                                "ssim": float(structural_similarity(ref, im, channel_axis=2,
                                                                    data_range=1.0, gaussian_weights=True,
                                                                    use_sample_covariance=False)),
                                "ldr_flip": float(flip),
                                "silhouette_xor": float(np.mean(mask_ref != mask_im))}
            result["views"].append({"eye": eye, "quality_vs_source": scored, **timings,
                                   "image_sha256": {n: hashlib.sha256((a.out / f"{vi}_{n}.png").read_bytes()).hexdigest() for n in arms}})
        result["status"] = "capture_complete"
        (a.out / "capture.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"status": result["status"], "face_counts": result["face_counts"],
                          "output": str(a.out)}, indent=2))
    finally:
        for vertex, index, _ in buffers.values():
            vertex.destroy()
            index.destroy()
        device.destroy()


if __name__ == "__main__":
    main()

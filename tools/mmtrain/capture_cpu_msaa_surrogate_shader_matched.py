#!/usr/bin/env python3
"""Render the exact flat-face shader equation through Mitsuba primary rays."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from probe_cpu_msaa_surrogate_fidelity import (HIGH_SIZE, LIGHT, SIZE, digest,
    load_inputs)


def write_shader_colored_ply(path, positions, faces):
    triangles = positions[faces].astype(np.float64)
    normals = np.cross(triangles[:, 1] - triangles[:, 0],
                       triangles[:, 2] - triangles[:, 0])
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    if np.any(lengths <= 0):
        raise ValueError("Degenerate face in shader-colored mesh")
    normals /= lengths
    values = 0.20 + 0.75 * np.maximum(normals @ LIGHT, 0.0)
    colors = np.repeat(values[:, None], 3, axis=1).reshape(-1)
    corner_positions = triangles.reshape(-1, 3)
    corner_faces = np.arange(len(corner_positions), dtype=np.int32).reshape(-1, 3)
    with Path(path).open("w", encoding="ascii", newline="\n") as stream:
        stream.write(f"ply\nformat ascii 1.0\nelement vertex {len(corner_positions)}\n"
                     "property float x\nproperty float y\nproperty float z\n"
                     "property float red\nproperty float green\n"
                     "property float blue\n"
                     f"element face {len(corner_faces)}\nproperty list uchar int vertex_indices\n"
                     "end_header\n")
        records = np.column_stack((corner_positions, colors.reshape(-1, 1),
                                   colors.reshape(-1, 1), colors.reshape(-1, 1)))
        np.savetxt(stream, records, fmt="%.9g")
        np.savetxt(stream, corner_faces, fmt="3 %d %d %d")
    return values


def sensor(mi, basis, width, height, offset_x, offset_y):
    basis = np.asarray(basis, dtype=np.float64)
    scale = np.linalg.norm(basis[:, 0])
    distance = 3.2
    transform = mi.ScalarTransform4f().look_at(
        origin=(-distance * basis[:, 2] / scale**2).tolist(), target=[0., 0., 0.],
        up=(-basis[:, 1] / scale).tolist())
    return mi.load_dict({
        "type": "perspective", "to_world": transform, "fov_axis": "x",
        "fov": float(np.degrees(2 * np.arctan(1 / (0.9 * distance)))),
        "near_clip": 0.05, "far_clip": 25.0,
        "principal_point_offset_x": float(offset_x),
        "principal_point_offset_y": float(offset_y),
        "film": {"type": "hdrfilm", "width": width, "height": height,
                 "pixel_format": "rgb", "sample_border": True,
                 "rfilter": {"type": "box"}},
        "sampler": {"type": "stratified", "sample_count": 1,
                    "jitter": False},
    })


def load_emissive_scene(mi, path):
    return mi.load_dict({
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 1},
        "shape": {"type": "ply", "filename": str(path), "face_normals": True,
                  "emitter": {"type": "area",
                              "radiance": {"type": "mesh_attribute",
                                           "name": "vertex_color"},
                              # Keep the only emitter in the distribution so
                              # Mitsuba accepts the scene. max_depth=1 records
                              # emission at the primary camera hit only.
                              "sampling_weight": 1.0}},
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--pattern-receipt", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    pattern = json.loads(args.pattern_receipt.read_text(encoding="utf-8"))
    if pattern.get("status") != "sample_positions_measured":
        raise ValueError("Measured D3D12 sample positions are required")
    offsets = {(row["axis"], row["sample_index"]): row["subpixel_coordinate_px"]
               for row in pattern["rows"]}
    common = load_inputs(args.source, args.geometry, args.prior_receipt)
    positions, faces, source_positions, source_faces, bases, source_path, geometry_path, prior_path = common
    with np.load(geometry_path, allow_pickle=False) as arrays:
        positions = arrays["cut_02286_baseline_fit"].astype(np.float32)
        faces = arrays["cut_02286_baseline_faces"].astype(np.uint32)

    import mitsuba as mi
    mi.set_variant("llvm_ad_rgb")
    captures = {"cpu_source": [], "cpu_candidate": []}
    with tempfile.TemporaryDirectory(prefix="mm-flat-shader-parity-") as temp:
        temp = Path(temp)
        source_path_ply, candidate_path_ply = temp / "source.ply", temp / "candidate.ply"
        source_values = write_shader_colored_ply(source_path_ply, source_positions, source_faces)
        candidate_values = write_shader_colored_ply(candidate_path_ply, positions, faces)
        source_scene = load_emissive_scene(mi, source_path_ply)
        candidate_scene = load_emissive_scene(mi, candidate_path_ply)
        for view_index, basis in enumerate(bases):
            source_accum = np.zeros((HIGH_SIZE, HIGH_SIZE), dtype=np.float64)
            candidate_accum = np.zeros((SIZE, SIZE), dtype=np.float64)
            for sample in range(4):
                sx, sy = offsets[("x", sample)], offsets[("y", sample)]
                hs = sensor(mi, basis, HIGH_SIZE, HIGH_SIZE,
                            (sx - 0.5) / HIGH_SIZE, (sy - 0.5) / HIGH_SIZE)
                ls = sensor(mi, basis, SIZE, SIZE,
                            (sx - 0.5) / SIZE, (sy - 0.5) / SIZE)
                source = mi.render(source_scene, sensor=hs,
                                   seed=20261127 + view_index * 4 + sample).numpy()[..., 0]
                candidate = mi.render(candidate_scene, sensor=ls,
                                      seed=20261127 + view_index * 4 + sample).numpy()[..., 0]
                source_accum += np.asarray(source, dtype=np.float64) / 4.0
                candidate_accum += np.asarray(candidate, dtype=np.float64) / 4.0
            source_resolved = source_accum.reshape(SIZE, 2, SIZE, 2).mean(axis=(1, 3))
            captures["cpu_source"].append(source_resolved.astype(np.float32))
            captures["cpu_candidate"].append(candidate_accum.astype(np.float32))
    captures = {key: np.stack(value) for key, value in captures.items()}
    if any(not np.all(np.isfinite(images)) or float(np.max(images)) <= 0.0
           for images in captures.values()):
        raise RuntimeError("Primary-emitter capture is empty or non-finite; refusing to write a valid capture receipt")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    archive = args.out.with_suffix(".npz")
    np.savez_compressed(archive, **captures)
    result = {
        "status": "capture_complete",
        "backend": "Mitsuba primary-ray capture with exact GPU flat-face radiance as per-face emission",
        "source_sha256": digest(source_path), "geometry_sha256": digest(geometry_path),
        "prior_receipt_sha256": digest(prior_path),
        "pattern_receipt_sha256": digest(args.pattern_receipt),
        "protocol_sha256": digest(args.protocol),
        "script_sha256": digest(Path(__file__)),
        "capture_archive_sha256": digest(archive),
        "capture_archive_bytes": archive.stat().st_size,
        "sample_mode": "four fixed 1-spp captures at measured D3D12 offsets, averaged",
        "lighting": "emissive per-face value 0.20 + 0.75 * max(dot(face_normal, L), 0); no BSDF or shadow rays",
        "source_face_color_range": [float(source_values.min()), float(source_values.max())],
        "candidate_face_color_range": [float(candidate_values.min()), float(candidate_values.max())],
        "view_indices": [0, 4, 8, 12, 16, 20],
        "resolution": [SIZE, SIZE], "source_reference_resolution": [HIGH_SIZE, HIGH_SIZE],
        "package_versions": {name: importlib.metadata.version(name)
                             for name in ("mitsuba", "drjit", "numpy")},
        "captures": sorted(captures),
        "limits": ["post-hoc renderer parity diagnostic", "reused views",
                   "not gradient or geometry-optimization validation"],
    }
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "source_faces": len(source_faces),
                      "candidate_faces": len(faces), "archive_bytes": result["capture_archive_bytes"]}))


if __name__ == "__main__":
    main()

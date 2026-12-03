#!/usr/bin/env python3
"""Rewrite a binary renderer PLY with area-weighted vertex normals."""

import argparse
import hashlib
from pathlib import Path

import numpy as np

from bench_quality_curve_gpu import load_ply


HEADER = """ply
format binary_little_endian 1.0
element vertex {vertices}
property float x
property float y
property float z
property float nx
property float ny
property float nz
property float s
property float t
element face {faces}
property list uchar int vertex_indices
property uint material_id
property uint submesh_id
end_header
"""


def write_with_normals(path, vertices, indices):
    positions = np.asarray(vertices, dtype=np.float32)[:, :3]
    faces = np.asarray(indices, dtype=np.uint32).reshape(-1, 3)
    normals = np.zeros_like(positions, dtype=np.float64)
    points = positions[faces]
    area_normals = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    for corner in range(3):
        np.add.at(normals, faces[:, corner], area_normals)
    lengths = np.linalg.norm(normals, axis=1)
    normals[lengths > 1e-12] /= lengths[lengths > 1e-12, None]
    packed = np.zeros((len(positions), 8), dtype="<f4")
    packed[:, :3] = positions
    packed[:, 3:6] = normals.astype(np.float32)
    records = np.empty(len(faces), dtype=np.dtype([
        ("count", "u1"), ("index", "<u4", (3,)),
        ("material", "<u4"), ("submesh", "<u4"),
    ]))
    records["count"] = 3
    records["index"] = faces
    records["material"] = 0
    records["submesh"] = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(HEADER.format(vertices=len(packed), faces=len(faces)).encode("ascii")
                     + packed.tobytes() + records.tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    vertices, indices = load_ply(args.input)
    write_with_normals(args.output, vertices, indices)
    print({"vertices": int(len(vertices)), "faces": int(len(indices) // 3),
           "sha256": hashlib.sha256(args.output.read_bytes()).hexdigest()})


if __name__ == "__main__":
    main()

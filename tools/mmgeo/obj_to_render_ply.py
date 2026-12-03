#!/usr/bin/env python3
"""Convert a triangle OBJ into the renderer's binary position/normal PLY."""

import argparse
import hashlib
from pathlib import Path

import numpy as np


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


def read_obj(path):
    vertices = []
    faces = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "v" and len(fields) >= 4:
            vertices.append(tuple(float(value) for value in fields[1:4]))
        elif fields[0] == "f" and len(fields) >= 4:
            polygon = []
            for token in fields[1:]:
                index = int(token.split("/", 1)[0])
                polygon.append(index - 1 if index > 0 else len(vertices) + index)
            for first in range(1, len(polygon) - 1):
                faces.append((polygon[0], polygon[first], polygon[first + 1]))
    points = np.asarray(vertices, dtype=np.float32)
    triangles = np.asarray(faces, dtype=np.int64)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0:
        raise ValueError(f"OBJ has no vertices: {path}")
    if triangles.ndim != 2 or triangles.shape[1] != 3 or len(triangles) == 0:
        raise ValueError(f"OBJ has no triangular faces: {path}")
    if triangles.min() < 0 or triangles.max() >= len(points):
        raise ValueError("OBJ face index out of range")
    normals = np.zeros_like(points, dtype=np.float64)
    for a, b, c in triangles:
        normal = np.cross(points[b] - points[a], points[c] - points[a]).astype(np.float64)
        normals[a] += normal
        normals[b] += normal
        normals[c] += normal
    lengths = np.linalg.norm(normals, axis=1)
    normals[lengths > 1e-12] /= lengths[lengths > 1e-12, None]
    vertices_with_normals = np.zeros((len(points), 8), dtype="<f4")
    vertices_with_normals[:, :3] = points
    vertices_with_normals[:, 3:6] = normals.astype(np.float32)
    return vertices_with_normals, triangles.astype(np.uint32)


def write_ply(path, vertices, faces):
    records = np.empty(len(faces), dtype=np.dtype([
        ("count", "u1"), ("index", "<u4", (3,)),
        ("material", "<u4"), ("submesh", "<u4"),
    ]))
    records["count"] = 3
    records["index"] = faces
    records["material"] = 0
    records["submesh"] = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(HEADER.format(vertices=len(vertices), faces=len(faces)).encode("ascii")
                     + vertices.tobytes() + records.tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    vertices, faces = read_obj(args.input)
    write_ply(args.output, vertices, faces)
    print({"vertices": len(vertices), "faces": len(faces),
           "sha256": hashlib.sha256(args.output.read_bytes()).hexdigest()})


if __name__ == "__main__":
    main()

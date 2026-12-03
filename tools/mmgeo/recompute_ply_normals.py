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


def load_positions_and_indices(path):
    """Read either position-only or position/normal renderer PLY files."""
    raw = path.read_bytes()
    marker = b"end_header"
    marker_at = raw.find(marker)
    if marker_at < 0:
        raise ValueError(f"missing PLY header: {path}")
    end = marker_at + len(marker)
    if raw[end:end + 2] == b"\r\n":
        end += 2
    elif raw[end:end + 1] in (b"\n", b"\r"):
        end += 1
    else:
        raise ValueError(f"missing PLY header line ending: {path}")
    lines = raw[:marker_at].decode("ascii").splitlines()
    vertex_index = next(i for i, line in enumerate(lines)
                        if line.startswith("element vertex"))
    face_index = next(i for i, line in enumerate(lines)
                      if line.startswith("element face"))
    vertex_count = int(lines[vertex_index].split()[2])
    face_count = int(lines[face_index].split()[2])
    vertex_properties = sum(line.startswith("property float")
                            for line in lines[vertex_index + 1:face_index])
    face_extra_uints = sum(line.startswith("property uint")
                           for line in lines[face_index + 1:])
    if b"format binary_little_endian 1.0" not in raw[:marker_at]:
        raise ValueError("only binary little-endian PLY is supported")
    if vertex_properties < 3:
        raise ValueError(f"expected at least position properties: {path}")
    vertex_data = np.frombuffer(raw, dtype="<f4", count=vertex_count * vertex_properties,
                                offset=end).reshape(vertex_count, vertex_properties)
    face_offset = end + vertex_count * vertex_properties * 4
    record = np.dtype([("count", "u1"), ("index", "<u4", (3,)),
                       ("extra", "<u4", (face_extra_uints,))])
    faces = np.frombuffer(raw, dtype=record, count=face_count, offset=face_offset)
    if not np.all(faces["count"] == 3):
        raise ValueError(f"non-triangle face in {path}")
    return np.ascontiguousarray(vertex_data[:, :3]), np.ascontiguousarray(faces["index"]).ravel()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        vertices, indices = load_ply(args.input)
    except ValueError as error:
        if "position and normal properties" not in str(error):
            raise
        vertices, indices = load_positions_and_indices(args.input)
    write_with_normals(args.output, vertices, indices)
    print({"vertices": int(len(vertices)), "faces": int(len(indices) // 3),
           "sha256": hashlib.sha256(args.output.read_bytes()).hexdigest()})


if __name__ == "__main__":
    main()

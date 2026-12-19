#!/usr/bin/env python3
"""Compare welded position boundary edges between binary triangle PLY meshes.

This is a research-only audit for meshes exported by ``mmgeo``.  glTF and OBJ
exports commonly duplicate vertices at attribute seams, so the comparison
welds exact float32 positions before counting edge incidence.  It does not
prove self-intersection safety or material/normal continuity.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import numpy as np


def read_ply(path: Path) -> tuple[np.ndarray, np.ndarray]:
    payload = path.read_bytes()
    marker = b"end_header\n"
    offset = payload.find(marker)
    if offset < 0:
        raise ValueError(f"missing binary PLY header terminator: {path}")
    header = payload[:offset].decode("ascii")
    binary = payload[offset + len(marker):]
    vertex_count = next(
        int(row.split()[2]) for row in header.splitlines()
        if row.startswith("element vertex")
    )
    face_count = next(
        int(row.split()[2]) for row in header.splitlines()
        if row.startswith("element face")
    )
    # mmgeo's render PLY currently stores xyz + normal + uv (8 float32
    # properties).  Keep the reader generic so source and candidate exports
    # with different attribute counts can still be audited by position.
    vertex_property_rows = [row for row in header.splitlines()
                            if row.startswith("property float ")]
    vertex_stride = 4 * len(vertex_property_rows)
    if vertex_stride < 12:
        raise ValueError(f"missing xyz vertex properties: {path}")
    vertex_bytes = vertex_count * vertex_stride
    # mmgeo appends two uint32 face attributes (material and submesh) after
    # the standard count+three-index record.  Accept either the minimal PLY
    # emitted by the holdout extractor or that mmgeo form.
    face_property_rows = [row for row in header.splitlines()
                          if row.startswith("property ")]
    face_stride = 13
    if any(row == "property uint material_id" for row in face_property_rows):
        face_stride += 4
    if any(row == "property uint submesh_id" for row in face_property_rows):
        face_stride += 4
    face_bytes = face_count * face_stride
    if len(binary) != vertex_bytes + face_bytes:
        raise ValueError(f"unexpected PLY payload size for {path}")
    vertices = np.frombuffer(binary, dtype="<f4",
                             count=vertex_count * len(vertex_property_rows))
    vertices = vertices.reshape(vertex_count, len(vertex_property_rows))[:, :3].copy()
    record_dtype = np.dtype([("count", "u1"), ("index", "<u4", (3,))]
                            + ([('material', '<u4')] if face_stride >= 17 else [])
                            + ([('submesh', '<u4')] if face_stride >= 21 else []))
    records = np.frombuffer(binary, dtype=record_dtype, offset=vertex_bytes,
                            count=face_count)
    if np.any(records["count"] != 3):
        raise ValueError(f"non-triangle face in {path}")
    return vertices, records["index"].copy()


def welded_ids(vertices: np.ndarray) -> np.ndarray:
    # Exact float32 equality is intentional: mmgeo keeps locked boundary
    # positions unchanged, and approximate welding could hide a crack.
    raw = np.ascontiguousarray(vertices).view("u1").reshape(len(vertices), -1)
    _, inverse = np.unique(raw, axis=0, return_inverse=True)
    return inverse


def boundary(vertices: np.ndarray, faces: np.ndarray) -> set[tuple[bytes, bytes]]:
    # Use the welded position's raw float32 bytes as the cross-mesh key.  The
    # Vertex ids are intentionally not part of the key: duplicated attribute
    # corners at one position must weld, and the ids have no meaning across
    # two independently exported PLY files.
    canonical = np.asarray([bytes(row) for row in
                            np.ascontiguousarray(vertices).view("u1").reshape(-1, 12)],
                           dtype=object)
    edges = np.concatenate((canonical[faces[:, [0, 1]]],
                            canonical[faces[:, [1, 2]]],
                            canonical[faces[:, [2, 0]]]))
    counts: dict[tuple[bytes, bytes], int] = defaultdict(int)
    for edge in edges:
        key = (min(edge[0], edge[1]), max(edge[0], edge[1]))
        counts[key] += 1
    return {edge for edge, count in counts.items() if count == 1}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    source_vertices, source_faces = read_ply(args.source)
    source_edges = boundary(source_vertices, source_faces)
    rows = []
    for candidate_path in args.candidate:
        candidate_vertices, candidate_faces = read_ply(candidate_path)
        candidate_edges = boundary(candidate_vertices, candidate_faces)
        missing = source_edges - candidate_edges
        extra = candidate_edges - source_edges
        rows.append({
            "candidate": str(candidate_path),
            "candidate_sha256": digest(candidate_path),
            "source_triangles": int(len(source_faces)),
            "candidate_triangles": int(len(candidate_faces)),
            "source_welded_boundary_edges": int(len(source_edges)),
            "candidate_welded_boundary_edges": int(len(candidate_edges)),
            "missing_boundary_edges": int(len(missing)),
            "extra_boundary_edges": int(len(extra)),
            "boundary_edges_match_source": not missing and not extra,
        })
    receipt = {
        "schema": 1,
        "source": str(args.source),
        "source_sha256": digest(args.source),
        "source_triangles": int(len(source_faces)),
        "source_welded_boundary_edges": int(len(source_edges)),
        "position_welding": "exact float32 xyz bit equality",
        "candidates": rows,
        "limitations": [
            "Does not test self-intersections, normals, materials, or image quality.",
            "Boundary comparison is by welded position, not source vertex identity.",
        ],
    }
    text = json.dumps(receipt, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(text, end="")


if __name__ == "__main__":
    main()

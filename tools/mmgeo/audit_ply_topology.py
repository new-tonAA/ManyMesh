#!/usr/bin/env python3
"""Audit welded topology and source-boundary preservation for binary triangle PLYs."""

from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from mmtrain.audit_ply_boundary_contract import boundary, read_ply, welded_ids  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit_mesh(path: Path, source_boundary: set[tuple[bytes, bytes]]) -> dict[str, object]:
    positions, faces = read_ply(path)
    canonical = welded_ids(positions)
    welded_faces = canonical[faces]
    unique_faces = np.sort(welded_faces, axis=1)
    duplicate_faces = len(unique_faces) - len(np.unique(unique_faces, axis=0))
    repeated_vertex_faces = int(np.count_nonzero(
        (welded_faces[:, 0] == welded_faces[:, 1]) |
        (welded_faces[:, 1] == welded_faces[:, 2]) |
        (welded_faces[:, 2] == welded_faces[:, 0])))

    triangles = positions[faces].astype(np.float64)
    double_areas = np.linalg.norm(
        np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]),
        axis=1)
    edges: dict[tuple[int, int], list[tuple[int, int]]] = defaultdict(list)
    for a, b, c in welded_faces.tolist():
        for start, end in ((a, b), (b, c), (c, a)):
            edges[(min(start, end), max(start, end))].append((start, end))

    boundary_edges = boundary(positions, faces)
    missing = source_boundary - boundary_edges
    extra = boundary_edges - source_boundary
    result: dict[str, object] = {
        "path": str(path),
        "sha256": sha256(path),
        "faces": int(len(faces)),
        "export_vertices": int(len(positions)),
        "welded_vertices": int(len(np.unique(canonical))),
        "duplicate_geometric_faces": int(duplicate_faces),
        "faces_with_repeated_welded_vertex": repeated_vertex_faces,
        "zero_area_faces": int(np.count_nonzero(double_areas == 0)),
        "nonmanifold_edges": int(sum(len(incidences) > 2 for incidences in edges.values())),
        "inconsistently_oriented_edges": int(sum(
            len(incidences) == 2 and incidences[0] == incidences[1]
            for incidences in edges.values())),
        "boundary_edges": len(boundary_edges),
        "source_boundary_edges": len(source_boundary),
        "missing_source_boundary_edges": len(missing),
        "extra_boundary_edges": len(extra),
        "boundary_match_source": not missing and not extra,
        "min_double_area": float(double_areas.min()),
    }
    result["topology_status"] = "pass" if all((
        duplicate_faces == 0,
        repeated_vertex_faces == 0,
        result["zero_area_faces"] == 0,
        result["nonmanifold_edges"] == 0,
        result["inconsistently_oriented_edges"] == 0,
        result["boundary_match_source"],
    )) else "fail"
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    source_positions, source_faces = read_ply(args.source)
    source_boundary = boundary(source_positions, source_faces)
    receipt = {
        "schema": 1,
        "method": "exact float32 xyz welding; duplicate, degenerate, nonmanifold, edge-orientation, and source-boundary checks",
        "limitations": [
            "does not detect self-intersections",
            "does not establish semantic or perceptual correctness",
        ],
        "source": {
            "path": str(args.source),
            "sha256": sha256(args.source),
            "faces": int(len(source_faces)),
            "boundary_edges": len(source_boundary),
        },
        "candidates": [audit_mesh(path, source_boundary) for path in args.candidate],
    }
    output = json.dumps(receipt, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8", newline="\n")
    print(output, end="")


if __name__ == "__main__":
    main()

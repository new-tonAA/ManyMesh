#!/usr/bin/env python3
"""Enumerate one-step legal parent coarsenings of a saved MMLG cut.

This is an offline geometry probe.  It never changes the hierarchy: for each
selected internal node whose direct children are all selected, it replaces
those children with the parent and exports one candidate PLY.  The output is
intended for the existing multi-view hardware harness, not as a production
cut-selection implementation.
"""

import argparse
import collections
import json
from pathlib import Path
import sys
import struct

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_mixed_group_cut_geometry import (  # noqa: E402
    node_triangles,
    read_mmb,
    sha256,
    topology_summary,
    write_ply,
)


def source_path_from_graph(graph, explicit):
    if explicit is not None:
        return explicit
    value = str(graph["source"])
    if value.startswith("/mnt/e/"):
        return ROOT / value[len("/mnt/e/"):]
    return Path(value)


def read_source_ply(path):
    """Read the source vertex attributes used by an MMLG export."""
    with path.open("rb") as stream:
        header = []
        while True:
            line = stream.readline()
            if not line:
                raise ValueError(f"unterminated PLY header: {path}")
            text = line.decode("ascii").strip()
            header.append(text)
            if text == "end_header":
                break
        if "format binary_little_endian 1.0" not in header:
            raise ValueError(f"expected binary little-endian PLY: {path}")
        vertex_count = next(int(row.split()[2]) for row in header
                            if row.startswith("element vertex "))
        props = []
        in_vertex = False
        for row in header:
            if row.startswith("element "):
                in_vertex = row.startswith("element vertex ")
            elif in_vertex and row.startswith("property "):
                fields = row.split()
                props.append((fields[1], fields[2]))
        expected = [("float", name) for name in ("x", "y", "z", "nx", "ny", "nz")]
        with_uv = expected + [("float", "s"), ("float", "t")]
        if props not in (expected, with_uv):
            raise ValueError(f"unsupported source PLY schema: {props}")
        width = len(props)
        raw = stream.read(vertex_count * width * 4)
        if len(raw) != vertex_count * width * 4:
            raise ValueError("truncated source PLY vertices")
        values = np.frombuffer(raw, dtype="<f4").reshape(vertex_count, width)
        result = []
        for row in values:
            uv = tuple(float(value) for value in row[6:8]) if width == 8 else (0.0, 0.0)
            result.append((tuple(float(value) for value in row[:3]),
                           tuple(float(value) for value in row[3:6]), uv))
        return result


def parse_obj_import_order_relaxed(path):
    """Match the repository import order while allowing multiple materials."""
    positions = [None]
    uvs = [None]
    normals = [None]
    object_name = "default"
    material_name = "default"
    raw_faces = []

    def resolve_index(raw, count):
        index = int(raw)
        return index if index > 0 else count + index

    with Path(path).open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            parts = line.split()
            if not parts:
                continue
            kind = parts[0]
            if kind == "v":
                positions.append(tuple(struct.unpack("<f", struct.pack("<f", float(value)))[0]
                                     for value in parts[1:4]))
            elif kind == "vt":
                values = tuple(float(value) for value in parts[1:3])
                uvs.append(tuple(struct.unpack("<f", struct.pack("<f", value))[0]
                                 for value in values))
            elif kind == "vn":
                normals.append(tuple(struct.unpack("<f", struct.pack("<f", float(value)))[0]
                                     for value in parts[1:4]))
            elif kind == "o":
                object_name = parts[1] if len(parts) > 1 else "default"
            elif kind == "usemtl":
                material_name = parts[1] if len(parts) > 1 else "default"
            elif kind == "f":
                corners = []
                for token in parts[1:]:
                    fields = token.split("/")
                    vi = resolve_index(fields[0], len(positions))
                    ti = resolve_index(fields[1], len(uvs)) if len(fields) > 1 and fields[1] else 0
                    ni = resolve_index(fields[2], len(normals)) if len(fields) > 2 and fields[2] else 0
                    corners.append((vi, ti, ni))
                if len(corners) < 3:
                    raise ValueError(f"face has fewer than three corners in {path}")
                raw_faces.append((object_name, material_name, corners))

    mesh_keys = []
    seen_meshes = set()
    for obj, material, _ in raw_faces:
        key = (obj, material)
        if key not in seen_meshes:
            seen_meshes.add(key)
            mesh_keys.append(key)
    mesh_ids = {key: index for index, key in enumerate(mesh_keys)}
    vertex_map = {}
    source_vertices = []
    source_triangles = []
    for obj, material, corners in raw_faces:
        mesh_key = (obj, material)
        mapped = []
        for vi, ti, ni in corners:
            position = positions[vi]
            uv = uvs[ti] if ti else (0.0, 0.0)
            normal = normals[ni] if ni else (0.0, 0.0, 0.0)
            signature = (mesh_key, struct.pack("<8f", *(position + normal + uv)))
            source_index = vertex_map.get(signature)
            if source_index is None:
                source_index = len(source_vertices)
                vertex_map[signature] = source_index
                source_vertices.append((position, normal, uv))
            mapped.append(source_index)
        source_triangles.extend((mesh_ids[mesh_key], (mapped[0], mapped[index], mapped[index + 1]))
                                for index in range(1, len(mapped) - 1))
    return source_vertices, source_triangles


def is_descendant(node_id, ancestor, parents):
    while node_id != 0xFFFFFFFF:
        if node_id == ancestor:
            return True
        node_id = parents[node_id]
    return False


def cut_triangles(selected, mmb, source_vertices):
    triangles = []
    for node_id in sorted(selected):
        triangles.extend(node_triangles(mmb["nodes"][node_id], source_vertices, mmb))
    return triangles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--mmb", type=Path, required=True)
    parser.add_argument("--source-obj", type=Path)
    parser.add_argument("--source-ply", type=Path)
    parser.add_argument("--source-ply-output", type=Path,
                        help="also export the exact imported source mesh as a PLY")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    graph = json.loads(args.graph.read_text(encoding="utf-8"))
    nodes = {int(row["id"]): row for row in graph["dag"]}
    selected = {int(value) for value in graph["selectedNodes"]}
    parents = {node_id: int(row["parent"]) for node_id, row in nodes.items()}
    if args.source_obj is not None and args.source_ply is not None:
        raise ValueError("choose only one of --source-obj and --source-ply")
    source_path = source_path_from_graph(graph, args.source_obj or args.source_ply)
    if not source_path.is_file():
        raise FileNotFoundError(source_path)
    if args.source_ply is not None:
        source_vertices = read_source_ply(source_path)
        source_triangles = None
    else:
        source_vertices, source_triangles = parse_obj_import_order_relaxed(source_path)
    if args.source_ply_output is not None:
        if source_triangles is None:
            raise ValueError("--source-ply-output requires --source-obj")
        source_geometry = []
        for material, indices in source_triangles:
            source_geometry.append((material, 0, tuple(
                source_vertices[index][0] + source_vertices[index][1] + source_vertices[index][2]
                for index in indices)))
        write_ply(args.source_ply_output, source_geometry)

    collapsible = []
    for node_id, node in nodes.items():
        children = {int(child) for child in node.get("children", [])}
        if children and children.issubset(selected):
            collapsible.append((node_id, sorted(children)))
    if not collapsible:
        raise ValueError("the selected cut has no one-step parent coarsening")

    needed = set(selected)
    needed.update(node_id for node_id, _ in collapsible)
    mmb = read_mmb(args.mmb, needed)
    args.out.mkdir(parents=True, exist_ok=True)

    baseline_triangles = cut_triangles(selected, mmb, source_vertices)
    baseline_raw_topology = topology_summary(baseline_triangles)
    baseline_topology = dict(baseline_raw_topology)
    baseline_topology.pop("boundaryCounter", None)
    manifest = {
        "status": "legal_parent_coarsening_probe",
        "method": "replace one selected child set by its selected parent",
        "inputs": {
            "graph": {"path": str(args.graph), "sha256": sha256(args.graph)},
            "mmb": {"path": str(args.mmb), "sha256": sha256(args.mmb)},
            "source": {"path": str(source_path), "sha256": sha256(source_path)},
            "script": {"path": str(Path(__file__)), "sha256": sha256(Path(__file__))},
        },
        "selected_nodes": sorted(selected),
        "baseline": {
            "triangles": len(baseline_triangles),
            "topology": baseline_topology,
        },
        "candidates": [],
        "limitations": [
            "one-step local alternatives only; no combinations are composed",
            "offline export for the existing hardware harness, not a runtime method",
            "quality and GPU cost must be supplied by a separate paired capture",
        ],
    }
    for node_id, children in collapsible:
        candidate_nodes = set(selected)
        candidate_nodes.difference_update(children)
        candidate_nodes.add(node_id)
        triangles = cut_triangles(candidate_nodes, mmb, source_vertices)
        raw_topology = topology_summary(triangles)
        boundary_match = raw_topology["boundaryCounter"] == baseline_raw_topology["boundaryCounter"]
        topology = dict(raw_topology)
        topology.pop("boundaryCounter", None)
        name = f"parent_{node_id:04d}"
        path = args.out / f"{name}.ply"
        vertices, faces = write_ply(path, triangles)
        row = {
            "label": name,
            "parent": node_id,
            "children": children,
            "selected_nodes": sorted(candidate_nodes),
            "triangles": len(triangles),
            "triangle_delta": len(triangles) - len(baseline_triangles),
            "vertices": vertices,
            "faces": faces,
            "topology": topology,
            "boundary_match": boundary_match,
            "ply": str(path),
            "ply_sha256": sha256(path),
            "legal_one_step": boundary_match and all(
                not (other != node_id and is_descendant(other, node_id, parents))
                for other in candidate_nodes
            ),
        }
        if not row["legal_one_step"]:
            raise ValueError(f"candidate {node_id} overlaps an ancestor/descendant")
        manifest["candidates"].append(row)

    manifest["candidate_count"] = len(manifest["candidates"])
    output = args.out / "manifest.json"
    output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": manifest["status"],
                      "candidate_count": len(manifest["candidates"]),
                      "baseline_triangles": len(baseline_triangles),
                      "output": str(output)}, indent=2))


if __name__ == "__main__":
    main()

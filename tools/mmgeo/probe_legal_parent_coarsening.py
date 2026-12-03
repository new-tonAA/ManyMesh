#!/usr/bin/env python3
"""Enumerate one-step legal parent coarsenings of a saved MMLG cut.

This is an offline geometry probe.  It never changes the hierarchy: for each
selected internal node whose direct children are all selected, it replaces
those children with the parent and exports one candidate PLY.  The output is
intended for the existing multi-view hardware harness, not as a production
cut-selection implementation.
"""

import argparse
import json
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_mixed_group_cut_geometry import (  # noqa: E402
    node_triangles,
    parse_obj_import_order,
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
    else:
        source_vertices, _source_triangles, _mesh_keys = parse_obj_import_order(source_path)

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

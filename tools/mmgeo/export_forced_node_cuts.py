#!/usr/bin/env python3
"""Export the legal one-node neighborhood around a saved DAG cut.

For every node, replace the stored frontier inside that node's subtree with
the node itself (or refine the stored node along the path to it).  Each output
is a complete legal cut, so the generated meshes can be scored as whole-scene
controls.  This is an offline diagnostic; it does not change the hierarchy or
claim that whole-scene losses are additive per node.
"""

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_mixed_group_cut_geometry import (  # noqa: E402
    node_triangles,
    read_mmb,
    sha256,
    topology_summary,
    write_ply,
)
from probe_legal_parent_coarsening import parse_obj_import_order_relaxed  # noqa: E402


UINT32_MAX = (1 << 32) - 1


def is_descendant(node_id, ancestor, parents):
    while node_id != UINT32_MAX:
        if node_id == ancestor:
            return True
        node_id = parents[node_id]
    return False


def forced_cut(nodes, roots, stored, forced):
    """Return the stored cut with one node forced into its subtree."""
    parents = {node_id: int(node["parent"]) for node_id, node in nodes.items()}
    path = set()
    cursor = forced
    while cursor != UINT32_MAX:
        path.add(cursor)
        cursor = parents[cursor]

    result = set()

    def stored_subtree(node_id):
        result.update(selected for selected in stored
                      if is_descendant(selected, node_id, parents))

    def visit(node_id):
        if node_id == forced:
            result.add(node_id)
            return
        if node_id not in path:
            stored_subtree(node_id)
            return
        children = [int(child) for child in nodes[node_id].get("children", [])]
        if not children:
            raise ValueError(f"forced node {forced} is not reachable from root {node_id}")
        for child in children:
            if child in path:
                visit(child)
            else:
                stored_subtree(child)

    for root in roots:
        if root in path:
            visit(root)
        else:
            stored_subtree(root)
    return result


def validate_cut(selected, nodes, roots):
    parents = {node_id: int(node["parent"]) for node_id, node in nodes.items()}
    if not selected:
        raise ValueError("empty cut")
    for node_id in selected:
        if any(other != node_id and is_descendant(other, node_id, parents)
               for other in selected):
            raise ValueError(f"cut contains ancestor/descendant pair at {node_id}")
    covered = set()
    for root in roots:
        root_selected = [node_id for node_id in selected
                         if is_descendant(node_id, root, parents)]
        if not root_selected:
            raise ValueError(f"root {root} has no selected frontier")
        covered.update(root_selected)
    if covered != selected:
        raise ValueError("selected node lies outside the declared roots")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--mmb", type=Path, required=True)
    parser.add_argument("--source-obj", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    graph = json.loads(args.graph.read_text(encoding="utf-8"))
    nodes = {int(row["id"]): row for row in graph["dag"]}
    roots = [int(value) for value in graph["roots"]]
    stored = {int(value) for value in graph["selectedNodes"]}
    validate_cut(stored, nodes, roots)
    source_vertices, _source_triangles = parse_obj_import_order_relaxed(args.source_obj)
    mmb = read_mmb(args.mmb, nodes)
    args.out.mkdir(parents=True, exist_ok=True)

    baseline_triangles = []
    for node_id in sorted(stored):
        baseline_triangles.extend(node_triangles(mmb["nodes"][node_id], source_vertices, mmb))
    baseline_topology = topology_summary(baseline_triangles)
    baseline_topology.pop("boundaryCounter", None)
    manifest = {
        "status": "forced_node_cut_neighborhood",
        "method": "replace the stored frontier in one node subtree by that node",
        "inputs": {
            "graph": {"path": str(args.graph), "sha256": sha256(args.graph)},
            "mmb": {"path": str(args.mmb), "sha256": sha256(args.mmb)},
            "source": {"path": str(args.source_obj), "sha256": sha256(args.source_obj)},
            "script": {"path": str(Path(__file__)), "sha256": sha256(Path(__file__))},
        },
        "stored_nodes": sorted(stored),
        "baseline": {"triangles": len(baseline_triangles), "topology": baseline_topology},
        "candidates": [],
        "limitations": [
            "whole-scene quality is measured for each legal cut; losses are not treated as additive per node",
            "single-node neighborhood only; combinations and new hierarchy construction are not tested",
            "hardware scoring must be supplied by the paired multi-view harness",
        ],
    }
    for forced in sorted(nodes):
        selected = forced_cut(nodes, roots, stored, forced)
        validate_cut(selected, nodes, roots)
        triangles = []
        for node_id in sorted(selected):
            triangles.extend(node_triangles(mmb["nodes"][node_id], source_vertices, mmb))
        topology = topology_summary(triangles)
        boundary_match = topology["boundaryCounter"] == topology_summary(baseline_triangles)["boundaryCounter"]
        topology.pop("boundaryCounter", None)
        label = f"forced_{forced:04d}"
        path = args.out / f"{label}.ply"
        vertices, faces = write_ply(path, triangles)
        row = {
            "label": label,
            "forced_node": forced,
            "selected_nodes": sorted(selected),
            "triangles": len(triangles),
            "triangle_delta": len(triangles) - len(baseline_triangles),
            "vertices": vertices,
            "faces": faces,
            "topology": topology,
            "boundary_match": boundary_match,
            "legal": True,
            "ply": str(path),
            "ply_sha256": sha256(path),
        }
        manifest["candidates"].append(row)

    manifest["candidate_count"] = len(manifest["candidates"])
    output = args.out / "manifest.json"
    output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": manifest["status"],
                      "candidate_count": manifest["candidate_count"],
                      "baseline_triangles": len(baseline_triangles),
                      "output": str(output)}, indent=2))


if __name__ == "__main__":
    main()

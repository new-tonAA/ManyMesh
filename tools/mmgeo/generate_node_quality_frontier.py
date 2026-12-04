#!/usr/bin/env python3
"""Materialize one legal cut for every node in a saved ManyMesh DAG.

The quality-cost selector needs a measured value for each node.  A node cannot
be scored in isolation: replacing it changes the cut for the whole asset.  This
helper therefore starts from the graph's stored cut and makes the smallest
legal replacement that contains one requested node.  The resulting PLYs can be
passed to the existing multi-view hardware scorer.

This is an offline measurement helper.  It does not change the DAG, MMB format,
or renderer API.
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
    write_ply,
)
from probe_legal_parent_coarsening import parse_obj_import_order_relaxed  # noqa: E402
from recompute_ply_normals import (  # noqa: E402
    load_positions_and_indices,
    write_with_normals,
)


UINT32_MAX = (1 << 32) - 1


def is_descendant(node_id, ancestor, parents):
    """Return whether node_id is ancestor's node or a descendant of it."""
    while node_id != UINT32_MAX:
        if node_id == ancestor:
            return True
        node_id = parents[node_id]
    return False


def validate_cut(selected, nodes, roots):
    selected = set(selected)
    if not selected:
        raise ValueError("selected cut is empty")
    if any(node_id not in nodes for node_id in selected):
        raise ValueError("selected cut contains an unknown node")
    parents = {node_id: int(node["parent"]) for node_id, node in nodes.items()}
    for node_id in selected:
        if any(other != node_id and is_descendant(other, node_id, parents)
               for other in selected):
            raise ValueError(f"selected cut contains ancestor/descendant pair at {node_id}")
    for root in roots:
        if not any(is_descendant(node_id, root, parents) for node_id in selected):
            raise ValueError(f"selected cut does not cover root {root}")


def cut_containing(target, stored, nodes, roots):
    """Return the nearest legal cut derived from stored that contains target.

    If a stored node covers target, refine only the path to target and retain
    sibling children.  If target is coarser than stored nodes, replace all
    stored descendants below target with target.  Parent pointers are single
    valued in the saved DAG, so this construction is deterministic.
    """
    parents = {node_id: int(node["parent"]) for node_id, node in nodes.items()}
    result = set(stored)
    if target in result:
        validate_cut(result, nodes, roots)
        return result

    covering = parents[target]
    while covering != UINT32_MAX and covering not in result:
        covering = parents[covering]

    if covering != UINT32_MAX:
        path = [target]
        current = target
        while current != covering:
            current = parents[current]
            path.append(current)
        path.reverse()
        result.remove(covering)
        for parent, child_on_path in zip(path, path[1:]):
            result.update(child for child in nodes[parent].get("children", [])
                          if int(child) != child_on_path)
        result.add(target)
    else:
        # target is coarser than the stored cut (usually a root or upper-level
        # node), so one node replaces all stored nodes in its subtree.
        result.difference_update([node_id for node_id in result
                                  if is_descendant(node_id, target, parents)])
        result.add(target)

    validate_cut(result, nodes, roots)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--mmb", type=Path, required=True)
    parser.add_argument("--source-obj", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--node", type=int, action="append",
                        help="only materialize these node IDs (repeatable)")
    args = parser.parse_args()

    graph = json.loads(args.graph.read_text(encoding="utf-8"))
    nodes = {int(node["id"]): node for node in graph["dag"]}
    roots = [int(root) for root in graph["roots"]]
    stored = {int(node_id) for node_id in graph["selectedNodes"]}
    validate_cut(stored, nodes, roots)
    targets = sorted(set(args.node if args.node is not None else nodes))
    if any(target not in nodes for target in targets):
        raise ValueError("requested node is not present in graph")

    source_vertices, _ = parse_obj_import_order_relaxed(args.source_obj)
    all_node_ids = set(nodes)
    mmb = read_mmb(args.mmb, all_node_ids)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    entries = []
    for target in targets:
        selected = sorted(cut_containing(target, stored, nodes, roots))
        triangles = []
        for node_id in selected:
            triangles.extend(node_triangles(mmb["nodes"][node_id], source_vertices, mmb))
        output = args.output_dir / f"node_{target:04d}.ply"
        vertices, faces = write_ply(output, triangles)
        # OBJ inputs used by the DAG builder may not carry vertex normals.  The
        # renderer scorer is intentionally lighting-aware, so normalize every
        # frontier mesh with the same area-weighted normal pass used by the
        # existing hardware screens.
        positions, indices = load_positions_and_indices(output)
        write_with_normals(output, positions, indices)
        entries.append({
            "targetNode": target,
            "selectedNodes": selected,
            "faces": faces,
            "vertices": vertices,
            "mesh": {"path": str(output), "sha256": sha256(output)},
        })

    receipt = {
        "status": "legal_node_quality_frontier_materialized",
        "method": "stored-cut replacement along one parent path",
        "graph": {"path": str(args.graph), "sha256": sha256(args.graph)},
        "mmb": {"path": str(args.mmb), "sha256": sha256(args.mmb)},
        "sourceObj": {"path": str(args.source_obj), "sha256": sha256(args.source_obj)},
        "storedNodes": sorted(stored),
        "roots": roots,
        "entries": entries,
    }
    receipt_path = args.output_dir / "frontier_receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "nodes": len(entries),
                      "receipt": str(receipt_path)}, indent=2))


if __name__ == "__main__":
    main()

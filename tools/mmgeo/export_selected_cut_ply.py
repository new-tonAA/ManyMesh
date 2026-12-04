#!/usr/bin/env python3
"""Export one legal selected-node cut from a saved ManyMesh DAG.

This is an offline companion to ``select_quality_cost_cut.py``.  It does not
modify the graph or the runtime format; it only materializes the node IDs
chosen by the selector so the existing image and hardware harnesses can score
the choice.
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


UINT32_MAX = (1 << 32) - 1


def is_descendant(node_id, ancestor, parents):
    while node_id != UINT32_MAX:
        if node_id == ancestor:
            return True
        node_id = parents[node_id]
    return False


def validate_cut(selected, nodes, roots):
    parents = {node_id: int(node["parent"]) for node_id, node in nodes.items()}
    selected = set(selected)
    if not selected:
        raise ValueError("selected cut is empty")
    if any(node_id not in nodes for node_id in selected):
        raise ValueError("selected cut contains an unknown node")
    for node_id in selected:
        if any(other != node_id and is_descendant(other, node_id, parents)
               for other in selected):
            raise ValueError(f"selected cut contains ancestor/descendant pair at {node_id}")
    for root in roots:
        if not any(is_descendant(node_id, root, parents) for node_id in selected):
            raise ValueError(f"selected cut does not cover root {root}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--mmb", type=Path, required=True)
    parser.add_argument("--source-obj", type=Path, required=True)
    parser.add_argument("--selected-json", type=Path,
                        help="selector JSON; uses its selected.selectedNodes field")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    graph = json.loads(args.graph.read_text(encoding="utf-8"))
    nodes = {int(node["id"]): node for node in graph["dag"]}
    if args.selected_json is None:
        selected = [int(node_id) for node_id in graph["selectedNodes"]]
        selection_source = "graph.selectedNodes"
    else:
        selector = json.loads(args.selected_json.read_text(encoding="utf-8"))
        selected = [int(node_id) for node_id in selector["selected"]["selectedNodes"]]
        selection_source = str(args.selected_json)
    validate_cut(selected, nodes, [int(root) for root in graph["roots"]])

    source_vertices, _ = parse_obj_import_order_relaxed(args.source_obj)
    mmb = read_mmb(args.mmb, selected)
    triangles = []
    for node_id in sorted(selected):
        triangles.extend(node_triangles(mmb["nodes"][node_id], source_vertices, mmb))
    vertex_count, face_count = write_ply(args.output, triangles)
    receipt = {
        "status": "selected_cut_ply_exported",
        "selectionSource": selection_source,
        "selectedNodes": sorted(selected),
        "faces": face_count,
        "vertices": vertex_count,
        "inputs": {
            "graph": {"path": str(args.graph), "sha256": sha256(args.graph)},
            "mmb": {"path": str(args.mmb), "sha256": sha256(args.mmb)},
            "sourceObj": {"path": str(args.source_obj), "sha256": sha256(args.source_obj)},
        },
        "output": {"path": str(args.output), "sha256": sha256(args.output)},
    }
    receipt_path = args.output.with_suffix(args.output.suffix + ".json")
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()

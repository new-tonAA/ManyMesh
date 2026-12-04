#!/usr/bin/env python3
"""Export each node in a saved legal cut as one renderer-ready PLY chunk.

This is an offline measurement helper for draw-count experiments. It does not modify a DAG or
the runtime format; the graph's selected nodes remain the source of truth.
"""

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_mixed_group_cut_geometry import node_triangles, read_mmb, sha256, write_ply  # noqa: E402
from probe_legal_parent_coarsening import parse_obj_import_order_relaxed  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--mmb", type=Path, required=True)
    parser.add_argument("--source-obj", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    graph = json.loads(args.graph.read_text(encoding="utf-8"))
    selected = sorted(int(node_id) for node_id in graph["selectedNodes"])
    source_vertices, _ = parse_obj_import_order_relaxed(args.source_obj)
    mmb = read_mmb(args.mmb, selected)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    entries = []
    for index, node_id in enumerate(selected):
        path = args.output_dir / f"chunk_{index:03d}.ply"
        vertices, faces = write_ply(path, node_triangles(mmb["nodes"][node_id], source_vertices, mmb))
        entries.append({"node": node_id, "vertices": vertices, "faces": faces,
                        "sha256": sha256(path)})
    receipt = {
        "status": "selected_node_chunks_exported",
        "selectedNodes": selected,
        "entries": entries,
        "graph": {"path": str(args.graph), "sha256": sha256(args.graph)},
        "mmb": {"path": str(args.mmb), "sha256": sha256(args.mmb)},
        "sourceObj": {"path": str(args.source_obj), "sha256": sha256(args.source_obj)},
        "script": {"path": str(Path(__file__)), "sha256": sha256(Path(__file__))},
    }
    (args.output_dir / "chunks.json").write_text(json.dumps(receipt, indent=2) + "\n",
            encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "draws": len(entries),
                      "faces": sum(row["faces"] for row in entries)}, indent=2))


if __name__ == "__main__":
    main()

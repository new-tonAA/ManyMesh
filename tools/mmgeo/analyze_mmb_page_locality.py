#!/usr/bin/env python3
"""Screen lossless node-order changes for ManyMesh streaming locality.

This is deliberately a read-only analysis.  It parses the public v7 MMB
layout, simulates the existing fixed-size page planner, and compares the
current node order with level-major and subtree-local orders.  Geometry and
quality are unchanged; only the hypothetical byte/page layout is measured.
"""

import argparse
import json
import struct
from pathlib import Path


HEADER = struct.Struct("<6I Q I")
NODE_HEADER = 184
GENERATED_VERTEX_BYTES = {4: 24, 5: 36, 6: 36, 7: 40}


def read_graph(path):
    blob = path.read_bytes()
    if len(blob) < HEADER.size:
        raise ValueError(f"truncated MMB: {path}")
    magic, version, node_count, root_count, leaf_count, level_count, base_triangles, vertex_count = \
        HEADER.unpack_from(blob)
    if magic != 0x474C4D4D or version not in GENERATED_VERTEX_BYTES:
        raise ValueError(f"expected MMB v4-v7: {path} (magic={magic:x}, version={version})")
    cursor = HEADER.size
    roots = list(struct.unpack_from(f"<{root_count}I", blob, cursor))
    cursor += 4 * root_count
    cursor += 4 * leaf_count
    generated_count, = struct.unpack_from("<I", blob, cursor)
    cursor += 4 + generated_count * GENERATED_VERTEX_BYTES[version]
    position_count, = struct.unpack_from("<I", blob, cursor)
    cursor += 4 + position_count * 4
    offsets = list(struct.unpack_from(f"<{node_count + 1}Q", blob, cursor))
    cursor += 8 * (node_count + 1)
    if offsets[0] != cursor or offsets[-1] != len(blob):
        raise ValueError(f"invalid offset table: {path}")

    nodes = []
    for node_id in range(node_count):
        start, end = offsets[node_id], offsets[node_id + 1]
        level, parent, _material, _submesh, child_count, index_count = struct.unpack_from(
            "<6I", blob, start)
        accumulated_error, = struct.unpack_from("<f", blob, start + 32)
        children_start = start + NODE_HEADER
        children = list(struct.unpack_from(f"<{child_count}I", blob, children_start))
        expected = NODE_HEADER + 4 * (child_count + index_count)
        if expected != end - start:
            raise ValueError(f"node record size mismatch {path} node {node_id}")
        nodes.append({"id": node_id, "level": level, "parent": parent,
                      "children": children, "error": float(accumulated_error),
                      "bytes": end - start})
    result = {"path": str(path), "bytes": len(blob), "nodes": nodes, "roots": roots,
              "level_count": level_count, "base_triangles": base_triangles,
              "vertex_count": vertex_count}
    graph_json = path.with_suffix(".json")
    if graph_json.exists():
        payload = json.loads(graph_json.read_text(encoding="utf-8"))
        selected = payload.get("selectedNodes")
        if isinstance(selected, list) and selected:
            result["stored_cut"] = [int(node_id) for node_id in selected]
    return result


def order_ids(graph, strategy):
    nodes = graph["nodes"]
    if strategy == "current":
        return list(range(len(nodes)))
    if strategy == "level":
        return sorted(range(len(nodes)), key=lambda i: (nodes[i]["level"], i))
    if strategy != "subtree":
        raise ValueError(strategy)
    result, seen = [], set()

    def visit(node_id):
        if node_id in seen:
            return
        seen.add(node_id)
        result.append(node_id)
        for child in nodes[node_id]["children"]:
            visit(child)

    for root in graph["roots"]:
        visit(root)
    for node in nodes:
        visit(node["id"])
    return result


def pages_for_order(graph, order, max_page_bytes):
    nodes = graph["nodes"]
    page_of = {}
    page_bytes = []
    current = 0
    for new_id, old_id in enumerate(order):
        size = nodes[old_id]["bytes"]
        if current and current + size > max_page_bytes:
            page_bytes.append(current)
            current = 0
        page_of[old_id] = len(page_bytes)
        current += size
    if current or not page_bytes:
        page_bytes.append(current)
    return page_of, page_bytes


def cut_for_error(graph, threshold):
    nodes = graph["nodes"]
    cut, visiting = set(), set()

    def visit(node_id):
        if node_id in cut:
            return
        if node_id in visiting:
            raise ValueError(f"cycle at node {node_id}")
        visiting.add(node_id)
        node = nodes[node_id]
        if node["error"] <= threshold or not node["children"]:
            cut.add(node_id)
        else:
            for child in node["children"]:
                visit(child)
        visiting.remove(node_id)

    for root in graph["roots"]:
        visit(root)
    return cut


def evaluate(graph, page_size, strategy, thresholds):
    order = order_ids(graph, strategy)
    page_of, page_bytes = pages_for_order(graph, order, page_size)
    rows = []
    for threshold in thresholds:
        cut = cut_for_error(graph, threshold)
        pages = sorted({page_of[node_id] for node_id in cut})
        rows.append({"threshold": threshold, "nodes": len(cut), "pages": len(pages),
                     "fetched_bytes": sum(page_bytes[i] for i in pages)})
    if "stored_cut" in graph:
        pages = sorted({page_of[node_id] for node_id in graph["stored_cut"]})
        rows.append({"cut": "stored", "nodes": len(graph["stored_cut"]),
                     "pages": len(pages),
                     "fetched_bytes": sum(page_bytes[i] for i in pages)})
    return {"strategy": strategy, "page_size": page_size, "page_count": len(page_bytes),
            "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--page-size", nargs="+", type=int, default=[4096, 16384, 65536])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    graphs = []
    for path in args.paths:
        graph = read_graph(path)
        errors = sorted({node["error"] for node in graph["nodes"]})
        # Include all stored-error transitions; these are the exact cuts the
        # scalar selector can produce on the serialized hierarchy.
        graph["strategies"] = {
            str(size): [evaluate(graph, size, strategy, errors)
                        for strategy in ("current", "level", "subtree")]
            for size in args.page_size
        }
        graphs.append(graph)
    payload = {"protocol": "tools/mmgeo/analyze_mmb_page_locality.py",
               "graphs": graphs,
               "limitations": [
                   "simulates byte ranges from the serialized node records",
                   "uses stored accumulated-error cuts, not rendered camera paths",
                   "does not rewrite or load a production MMB file",
                   "development graphs only; no mobile or network measurement",
               ]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    for graph in graphs:
        print(graph["path"], "nodes", len(graph["nodes"]), "bytes", graph["bytes"])


if __name__ == "__main__":
    main()

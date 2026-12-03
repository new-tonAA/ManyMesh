#!/usr/bin/env python3
"""Enumerate a legal LOD cut frontier with triangle and vertex work.

This is a geometry-only preflight for tile-based cost-aware selection.  It
uses the serialized MMB indices to count unique canonical positions in each
legal accumulated-error cut, alongside triangle count.  A row is useful only
if it is not dominated in projected error, triangle work, and vertex work.
No GPU timing or mobile claim follows from this proxy.
"""

import argparse
import hashlib
import json
import struct
from pathlib import Path


HEADER = struct.Struct("<6I Q I")
NODE_HEADER = 184
UINT32_MAX = (1 << 32) - 1


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_inputs(mmb_path, graph_path):
    blob = mmb_path.read_bytes()
    if len(blob) < HEADER.size:
        raise ValueError(f"truncated MMB: {mmb_path}")
    magic, version, node_count, root_count, leaf_count, _levels, _base, vertex_count = \
        HEADER.unpack_from(blob)
    if magic != 0x474C4D4D or version not in (4, 5, 6, 7):
        raise ValueError(f"expected MMB v4-v7: {mmb_path}")
    cursor = HEADER.size
    roots = list(struct.unpack_from(f"<{root_count}I", blob, cursor))
    cursor += 4 * root_count + 4 * leaf_count
    generated_count, = struct.unpack_from("<I", blob, cursor)
    cursor += 4
    generated_stride = {4: 24, 5: 36, 6: 36, 7: 40}[version]
    cursor += generated_count * generated_stride
    position_count, = struct.unpack_from("<I", blob, cursor)
    cursor += 4
    positions = struct.unpack_from(f"<{position_count}I", blob, cursor)
    cursor += 4 * position_count
    offsets = struct.unpack_from(f"<{node_count + 1}Q", blob, cursor)
    cursor += 8 * (node_count + 1)
    if offsets[0] != cursor or offsets[-1] != len(blob):
        raise ValueError("invalid MMB offset table")
    nodes = []
    for node_id in range(node_count):
        start, end = offsets[node_id], offsets[node_id + 1]
        level, parent, _material, _submesh, child_count, index_count = struct.unpack_from(
            "<6I", blob, start)
        error, = struct.unpack_from("<f", blob, start + 32)
        children_start = start + NODE_HEADER
        children = list(struct.unpack_from(f"<{child_count}I", blob, children_start))
        index_start = children_start + 4 * child_count
        indices = struct.unpack_from(f"<{index_count}I", blob, index_start)
        if end != index_start + 4 * index_count:
            raise ValueError(f"node {node_id} record size mismatch")
        if any(index >= len(positions) for index in indices):
            raise ValueError(f"node {node_id} index exceeds position table")
        nodes.append({"id": node_id, "parent": parent, "children": children,
                      "error": float(error), "jsonError": float(error),
                      "tri": index_count // 3,
                      "positions": frozenset(positions[index] for index in indices)})
    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    json_nodes = {int(node["id"]): node for node in graph["dag"]}
    if set(json_nodes) != set(range(node_count)):
        raise ValueError("MMB and JSON node sets differ")
    for node in nodes:
        if node["children"] != list(json_nodes[node["id"]].get("children", [])):
            raise ValueError(f"MMB/JSON child mismatch at node {node['id']}")
        node["error"] = float(json_nodes[node["id"]].get("accumulatedError", node["error"]))
    return nodes, roots, graph


def cut_for_threshold(nodes, roots, threshold):
    cut = []

    def visit(node_id):
        node = nodes[node_id]
        if node["error"] <= threshold or not node["children"]:
            cut.append(node_id)
        else:
            for child in node["children"]:
                visit(child)

    for root in roots:
        visit(root)
    return sorted(cut)


def evaluate(nodes, roots, threshold):
    cut = cut_for_threshold(nodes, roots, threshold)
    positions = set()
    triangles = 0
    for node_id in cut:
        triangles += nodes[node_id]["tri"]
        positions.update(nodes[node_id]["positions"])
    return {"threshold": threshold, "worstError": max(
        (nodes[node_id]["error"] for node_id in cut), default=0.0),
        "triangles": triangles, "uniqueVertices": len(positions),
        "selectedNodes": cut}


def dominated(row, other):
    no_worse = all(other[key] <= row[key]
                   for key in ("worstError", "triangles", "uniqueVertices"))
    strict = any(other[key] < row[key]
                 for key in ("worstError", "triangles", "uniqueVertices"))
    return no_worse and strict


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mmb", type=Path)
    parser.add_argument("--graph", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    graph_path = args.graph or args.mmb.with_suffix(".json")
    nodes, roots, graph = read_inputs(args.mmb, graph_path)
    thresholds = sorted({node["error"] for node in nodes})
    rows = [evaluate(nodes, roots, threshold) for threshold in thresholds]
    stored = sorted(int(node_id) for node_id in graph.get("selectedNodes", []))
    stored_row = next((row for row in rows if row["selectedNodes"] == stored), None)
    if stored_row is None:
        raise ValueError("stored selection is not an accumulated-error cut")
    frontier = [row for row in rows if not any(
        other is not row and dominated(row, other) for other in rows)]
    report = {
        "status": "cut_vertex_bin_frontier",
        "scope": "legal single-parent accumulated-error cuts with exact MMB unique-position counts",
        "decision": "candidate_only_if_stored_cut_is_strictly_dominated",
        "limitations": [
            "uniqueVertices counts canonical positions per cut, not post-transform cache misses",
            "triangle count is a binning-work proxy, not a hardware counter",
            "error is serialized accumulated error, not rendered FLIP, SSIM, or silhouette",
            "development hierarchy only; no held-out, complete-frame, or mobile result",
        ],
        "thresholdsEnumerated": len(rows),
        "frontierSize": len(frontier),
        "storedSelection": stored_row,
        "storedDominated": any(dominated(stored_row, row) for row in rows),
        "frontier": sorted(frontier, key=lambda row: (
            row["worstError"], row["triangles"], row["uniqueVertices"])),
        "inputs": {"mmb": {"path": str(args.mmb), "sha256": sha256(args.mmb)},
                   "graph": {"path": str(graph_path), "sha256": sha256(graph_path)},
                   "script": {"path": str(Path(__file__)),
                              "sha256": sha256(Path(__file__))}},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"thresholds": len(rows), "frontier": len(frontier),
                      "stored": {key: stored_row[key] for key in
                                 ("worstError", "triangles", "uniqueVertices")},
                      "storedDominated": report["storedDominated"]}, indent=2))


if __name__ == "__main__":
    main()

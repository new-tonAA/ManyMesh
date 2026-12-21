#!/usr/bin/env python3
"""Measure the primal graph induced by exact per-pixel node raster support."""

from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
GRAPH = ROOT / "out/cvr-dp-monkey-20261214/position-default/lod_graph.json"
MMB = ROOT / "out/cvr-dp-monkey-20261214/position-default/lod_graph.mmb"
SOURCE = ROOT / "out/cvr-dp-monkey-20261214/monkey-positions.obj"
PROTOCOL = ROOT / "tools/mmtrain/CUT_RASTER_SEPARATOR_SCOPE_PROTOCOL_20261221.md"
OUT = ROOT / "out/cut-raster-separator-scope-20261221.json"
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from cut_visibility_dp_actual_graph import (  # noqa: E402
    load_obj_face_use_order_positions, raster_nodes, read_mmb, sha256,
)


def primal_graph(document: dict, scopes: list[tuple[int, ...]]) -> tuple[dict[int, set[int]], int]:
    nodes = {int(row["id"]): row for row in document["dag"]}
    adjacency = {node_id: set() for node_id in nodes}
    for node_id, row in nodes.items():
        for child in row.get("children", []):
            child = int(child)
            adjacency[node_id].add(child)
            adjacency[child].add(node_id)
    unique_scopes = sorted(set(scope for scope in scopes if len(scope) > 1))
    for scope in unique_scopes:
        for left, right in itertools.combinations(scope, 2):
            adjacency[left].add(right)
            adjacency[right].add(left)
    return adjacency, len(unique_scopes)


def choose_min_degree(adjacency: dict[int, set[int]], nodes: dict[int, dict]) -> int:
    return min(adjacency, key=lambda x: (len(adjacency[x]), x))


def choose_min_fill(adjacency: dict[int, set[int]], nodes: dict[int, dict]) -> int:
    def key(node_id: int) -> tuple[int, int, int]:
        neighbors = sorted(adjacency[node_id])
        missing = sum(1 for i, a in enumerate(neighbors)
                      for b in neighbors[i + 1:] if b not in adjacency[a])
        return missing, len(neighbors), node_id
    return min(adjacency, key=key)


def choose_fill_triangle_tie(adjacency: dict[int, set[int]],
                             nodes: dict[int, dict]) -> int:
    def key(node_id: int) -> tuple[int, int, int, int]:
        neighbors = sorted(adjacency[node_id])
        missing = sum(1 for i, a in enumerate(neighbors)
                      for b in neighbors[i + 1:] if b not in adjacency[a])
        return missing, len(neighbors), int(nodes[node_id].get("tri", 0)), node_id
    return min(adjacency, key=key)


def eliminate(original: dict[int, set[int]], nodes: dict[int, dict], chooser) -> dict:
    adjacency = {node: set(neighbors) for node, neighbors in original.items()}
    max_bag = 0
    max_node = None
    max_scope = 0
    fill_edges = 0
    start = time.perf_counter()
    while adjacency:
        node = chooser(adjacency, nodes)
        neighbors = sorted(adjacency[node])
        for i, a in enumerate(neighbors):
            for b in neighbors[i + 1:]:
                if b not in adjacency[a]:
                    adjacency[a].add(b)
                    adjacency[b].add(a)
                    fill_edges += 1
        bag = len(neighbors) + 1
        if bag > max_bag:
            max_bag, max_node, max_scope = bag, node, len(neighbors)
        for neighbor in neighbors:
            adjacency[neighbor].discard(node)
        del adjacency[node]
    elapsed = time.perf_counter() - start
    return {
        "ordering": chooser.__name__, "inducedWidth": max(0, max_bag - 1),
        "maximumBagSize": max_bag, "maximumBagNode": max_node,
        "maximumSeparatorSize": max_scope, "fillEdges": fill_edges,
        "maximumBinaryTableEntries": 1 << max_bag,
        "maximumBytesAt8BytesPerEntry": (1 << max_bag) * 8,
        "seconds": elapsed,
    }


def main() -> None:
    if OUT.exists():
        raise FileExistsError(f"refusing to overwrite {OUT}")
    document = json.loads(GRAPH.read_text(encoding="utf-8"))
    raw = MMB.read_bytes()
    node_count = int.from_bytes(raw[8:12], "little")
    mmb = read_mmb(MMB, range(node_count))
    positions = load_obj_face_use_order_positions(SOURCE)
    positions += [tuple(row[0]) for row in mmb["generated"]]
    masks, bounds = raster_nodes(mmb, positions, 48, 48,
                                 sorted(int(row["id"]) for row in document["dag"]))
    pixel_scopes = [[] for _ in range(48 * 48)]
    for node_id, pixel_map in masks.items():
        for pixel, sample_mask in pixel_map.items():
            if sample_mask:
                pixel_scopes[pixel].append(node_id)
    scopes = [tuple(sorted(row)) for row in pixel_scopes]
    adjacency, unique_scope_count = primal_graph(document, scopes)
    nodes = {int(row["id"]): row for row in document["dag"]}
    scope_histogram: dict[int, int] = {}
    for scope in scopes:
        scope_histogram[len(scope)] = scope_histogram.get(len(scope), 0) + 1
    results = [eliminate(adjacency, nodes, method) for method in
               (choose_min_degree, choose_min_fill, choose_fill_triangle_tie)]
    over_width = all(row["inducedWidth"] > 24 for row in results)
    over_bytes = any(row["maximumBytesAt8BytesPerEntry"] > 8 * (1 << 30)
                     for row in results)
    decision = ("close separator representation under frozen stop rule"
                if over_width or over_bytes else
                "width screen passes; this only permits a tiny exact-factor prototype")
    report = {
        "schema": "manymesh.cut-raster-separator-scope.v1",
        "protocolSha256": sha256(PROTOCOL), "scriptSha256": sha256(Path(__file__)),
        "graphSha256": sha256(GRAPH), "mmbSha256": sha256(MMB),
        "sourceSha256": sha256(SOURCE), "nodeCount": len(nodes),
        "resolution": [48, 48], "samplesPerPixel": 4,
        "parentChildAndRasterFactorEdgeCount": sum(map(len, adjacency.values())) // 2,
        "uniqueNontrivialPixelScopes": unique_scope_count,
        "pixelScopeSizeHistogram": {str(k): v for k, v in sorted(scope_histogram.items())},
        "rasterBounds": bounds,
        "scopeModel": "flat opaque coverage; a factor contains every node with at least one covered fixed MSAA sample",
        "results": results, "decision": decision,
    }
    with OUT.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")
    print(json.dumps({k: report[k] for k in
                      ("nodeCount", "parentChildAndRasterFactorEdgeCount",
                       "uniqueNontrivialPixelScopes", "pixelScopeSizeHistogram",
                       "results", "decision", "scriptSha256")},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

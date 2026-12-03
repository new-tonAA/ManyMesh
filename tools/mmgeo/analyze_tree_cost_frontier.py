#!/usr/bin/env python3
"""Enumerate a legal tree-cut error/cost frontier using only saved geometry.

This is a preflight for the cost-aware cut hypothesis.  It is deliberately a
proxy: the tile term is a projected bounding-sphere fan-out estimate, not a
GPU counter, and the error term is the graph's stored geometric error rather
than rendered FLIP or silhouette error.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path


UINT32_MAX = (1 << 32) - 1


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def source_bounds(path):
    points = []
    with path.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if line.startswith("v "):
                fields = line.split()
                if len(fields) >= 4:
                    points.append(tuple(float(value) for value in fields[1:4]))
    if not points:
        raise ValueError(f"no OBJ vertex positions in {path}")
    low = tuple(min(point[axis] for point in points) for axis in range(3))
    high = tuple(max(point[axis] for point in points) for axis in range(3))
    center = tuple((low[axis] + high[axis]) * 0.5 for axis in range(3))
    extent = tuple(high[axis] - low[axis] for axis in range(3))
    return center, extent


def validate_forest(nodes, roots):
    if len(nodes) != len(set(nodes)):
        raise ValueError("duplicate node ids")
    if len(roots) != len(set(roots)) or any(root not in nodes for root in roots):
        raise ValueError("invalid roots")
    for node_id, node in nodes.items():
        children = node.get("children", [])
        parent = node.get("parent", UINT32_MAX)
        if parent == UINT32_MAX:
            if node_id not in roots:
                raise ValueError(f"parentless node {node_id} is not a root")
        elif parent not in nodes or node_id not in nodes[parent].get("children", []):
            raise ValueError(f"invalid parent relation for {node_id}")
        for child in children:
            if child not in nodes or nodes[child].get("parent", UINT32_MAX) != node_id:
                raise ValueError(f"invalid child relation {node_id}->{child}")
        if children and node["tri"] >= sum(nodes[child]["tri"] for child in children):
            raise ValueError(f"parent {node_id} does not reduce triangles")
    visited = set()
    stack = list(roots)
    while stack:
        node_id = stack.pop()
        if node_id in visited:
            raise ValueError("cycle or shared node in forest")
        visited.add(node_id)
        stack.extend(nodes[node_id].get("children", []))
    if visited != set(nodes):
        raise ValueError("unreachable node in forest")


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", type=Path,
                        default=root / "out/target-budget-oracle-20261116/pirate-g8/lod_graph.json")
    parser.add_argument("--mesh", type=Path,
                        default=root / "out/codex-siggraph-homepage/third_party/meshoptimizer/demo/pirate.obj")
    parser.add_argument("--screen", type=int, nargs=2, default=(1920, 1080), metavar=("W", "H"))
    parser.add_argument("--fov-y", type=float, default=45.0)
    parser.add_argument("--tile", type=int, default=16)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.tile <= 0 or any(value <= 0 for value in args.screen):
        parser.error("screen and tile dimensions must be positive")

    graph = json.loads(args.graph.read_text(encoding="utf-8"))
    nodes = {node["id"]: node for node in graph["dag"]}
    validate_forest(nodes, graph["roots"])
    center, extent = source_bounds(args.mesh)
    width, height = args.screen
    tan_half = math.tan(math.radians(args.fov_y) * 0.5)
    aspect = width / height
    distance = max(extent[1] * 0.5 / tan_half,
                   extent[0] * 0.5 / (tan_half * aspect)) * 1.05 + extent[2] * 0.5
    eye_z = center[2] + max(distance, 1e-3)
    near = max(distance * 0.01, 1e-4)
    focal = height / (2.0 * tan_half)

    projected_error = {}
    for node_id, node in nodes.items():
        sphere = node["bounds"]
        depth = eye_z - sphere["center"][2] - sphere["radius"]
        projected_error[node_id] = node["accumulatedError"] / max(depth, near) * focal

    def cut_at_threshold(threshold):
        cut = []

        def visit(node_id):
            node = nodes[node_id]
            if node.get("children") and projected_error[node_id] > threshold:
                for child in node["children"]:
                    visit(child)
            else:
                cut.append(node_id)

        for tree_root in graph["roots"]:
            visit(tree_root)
        return cut

    def fanout(node_id):
        sphere = nodes[node_id]["bounds"]
        depth = max(eye_z - sphere["center"][2], near)
        cx = width * 0.5 + (sphere["center"][0] - center[0]) * focal / depth
        cy = height * 0.5 - (sphere["center"][1] - center[1]) * focal / depth
        radius = sphere["radius"] * focal / depth
        x0 = max(0, int(math.floor((cx - radius) / args.tile)))
        x1 = min((width - 1) // args.tile, int(math.floor((cx + radius) / args.tile)))
        y0 = max(0, int(math.floor((cy - radius) / args.tile)))
        y1 = min((height - 1) // args.tile, int(math.floor((cy + radius) / args.tile)))
        if x1 < x0 or y1 < y0:
            return 0
        return (x1 - x0 + 1) * (y1 - y0 + 1)

    thresholds = sorted(set(projected_error.values()))
    rows = []
    for threshold in thresholds:
        cut = cut_at_threshold(threshold)
        rows.append({
            "thresholdPx": threshold,
            "worstErrorPx": max((projected_error[node_id] for node_id in cut), default=0.0),
            "triangles": sum(nodes[node_id]["tri"] for node_id in cut),
            "nodes": len(cut),
            "tileFanout": sum(fanout(node_id) for node_id in cut),
            "selectedNodes": sorted(cut),
        })

    # A row is dominated when another legal cut is no worse in all three
    # proxy dimensions and strictly better in at least one.
    frontier = []
    for row in rows:
        if not any(
                other is not row
                and other["worstErrorPx"] <= row["worstErrorPx"]
                and other["triangles"] <= row["triangles"]
                and other["tileFanout"] <= row["tileFanout"]
                and (other["worstErrorPx"] < row["worstErrorPx"]
                     or other["triangles"] < row["triangles"]
                     or other["tileFanout"] < row["tileFanout"])
                for other in rows):
            frontier.append(row)

    selected = set(graph["selectedNodes"])
    stored = next((row for row in rows if set(row["selectedNodes"]) == selected), None)
    if stored is None:
        raise ValueError("stored selection is not a legal threshold cut")
    report = {
        "scope": "legal single-parent cuts with projected geometric error and tile fan-out proxies",
        "limitations": [
            "tileFanout is a projected bounding-sphere estimate, not a hardware counter",
            "error is stored geometric error, not rendered FLIP, SSIM, or silhouette error",
            "single auto-framed camera; no frustum culling, CPU selection, bytes, or complete frame time",
            "development asset only; no held-out or mobile conclusion",
        ],
        "camera": {"screen": [width, height], "fovYDegrees": args.fov_y,
                   "tile": args.tile, "eyeZ": eye_z, "near": near},
        "thresholdsEnumerated": len(rows),
        "storedSelection": stored,
        "paretoFrontier": sorted(frontier, key=lambda row: (
            row["worstErrorPx"], row["triangles"], row["tileFanout"])),
        "inputs": {"graph": {"path": str(args.graph), "sha256": sha256(args.graph)},
                   "mesh": {"path": str(args.mesh), "sha256": sha256(args.mesh)},
                   "script": {"path": str(Path(__file__)), "sha256": sha256(Path(__file__))}},
    }
    output = args.output or args.graph.with_name("tree_cost_frontier.json")
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"thresholds": len(rows), "frontier": len(frontier),
                      "stored": {key: stored[key] for key in
                                 ("worstErrorPx", "triangles", "nodes", "tileFanout")},
                      "output": str(output)}, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Select a legal LOD-tree cut under a quality ceiling and arbitrary costs.

The solver is intentionally renderer-independent.  A node may be selected
when its measured quality loss is below the ceiling, or it may be replaced by
its children.  The cheaper legal option is retained.  The cost table can later
come from GPU timing, vertex bandwidth, bytes, or tile counters; the default
uses graph fields only and is a proxy unit test.
The optional multi-view mode uses a hard per-view quality floor.  A node is
admissible only when every supplied calibration view stays below its floor;
this prevents a low mean error from hiding a catastrophic view-specific
regression.  It is deliberately conservative and still requires measured
receipts before it can support a performance claim.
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
        raise ValueError(f"no OBJ vertices in {path}")
    low = tuple(min(point[axis] for point in points) for axis in range(3))
    high = tuple(max(point[axis] for point in points) for axis in range(3))
    center = tuple((low[axis] + high[axis]) * 0.5 for axis in range(3))
    extent = tuple(high[axis] - low[axis] for axis in range(3))
    return center, extent


def validate(nodes, roots):
    if len(nodes) != len(set(nodes)) or len(roots) != len(set(roots)):
        raise ValueError("duplicate node or root")
    if any(root not in nodes for root in roots):
        raise ValueError("missing root")
    for node_id, node in nodes.items():
        children = node.get("children", [])
        parent = node.get("parent", UINT32_MAX)
        if parent == UINT32_MAX:
            if node_id not in roots:
                raise ValueError(f"parentless non-root node {node_id}")
        elif parent not in nodes or node_id not in nodes[parent].get("children", []):
            raise ValueError(f"invalid parent for {node_id}")
        for child in children:
            if child not in nodes or nodes[child].get("parent", UINT32_MAX) != node_id:
                raise ValueError(f"invalid child relation {node_id}->{child}")
        if children and node["tri"] >= sum(nodes[child]["tri"] for child in children):
            raise ValueError(f"parent {node_id} does not reduce triangles")


def projected_errors(graph, mesh, screen, fov_y):
    center, extent = source_bounds(mesh)
    width, height = screen
    tan_half = math.tan(math.radians(fov_y) * 0.5)
    aspect = width / height
    distance = max(extent[1] * 0.5 / tan_half,
                   extent[0] * 0.5 / (tan_half * aspect)) * 1.05 + extent[2] * 0.5
    eye_z = center[2] + max(distance, 1e-3)
    near = max(distance * 0.01, 1e-4)
    focal = height / (2.0 * tan_half)
    result = {}
    for node in graph["dag"]:
        sphere = node["bounds"]
        depth = eye_z - sphere["center"][2] - sphere["radius"]
        result[node["id"]] = node["accumulatedError"] / max(depth, near) * focal
    return result


def load_values(path, key, nodes):
    if path is None:
        return {node_id: float(nodes[node_id][key]) for node_id in nodes}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict) and "values" in payload:
        payload = payload["values"]
    values = {int(node_id): float(value) for node_id, value in payload.items()}
    if set(values) != set(nodes):
        raise ValueError(f"{key} receipt does not cover exactly the graph nodes")
    return values


def load_multiview_quality(path, nodes):
    """Load per-node quality vectors and per-view floors.

    The JSON shape is::

        {"views": {"front": {"0": 0.1, ...}, ...},
         "floors": {"front": 1.0, ...}}

    Floors are optional in the receipt and can be supplied separately with
    ``--quality-floor-json``.  A scalar ``values`` map remains supported by
    the legacy path in ``main``.
    """
    payload = json.loads(path.read_text(encoding="utf-8"))
    views = payload.get("views") if isinstance(payload, dict) else None
    if not isinstance(views, dict) or not views:
        raise ValueError("multi-view quality JSON needs a non-empty 'views' object")
    result = {}
    for view, values in views.items():
        if not isinstance(values, dict):
            raise ValueError(f"quality view {view!r} must be an object")
        converted = {int(node_id): float(value) for node_id, value in values.items()}
        if set(converted) != set(nodes):
            raise ValueError(f"quality view {view!r} does not cover exactly the graph nodes")
        if any(not math.isfinite(value) or value < 0 for value in converted.values()):
            raise ValueError(f"quality view {view!r} contains invalid values")
        result[str(view)] = converted
    embedded_floors = payload.get("floors", {})
    if embedded_floors and set(embedded_floors) != set(result):
        raise ValueError("embedded quality floors must cover exactly the quality views")
    return result, {str(view): float(value) for view, value in embedded_floors.items()}


def load_floors(path, embedded, views):
    if path is None:
        floors = embedded
    else:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict) and "floors" in payload:
            payload = payload["floors"]
        floors = {str(view): float(value) for view, value in payload.items()}
    if set(floors) != set(views):
        raise ValueError("quality floors must cover exactly the quality views")
    if any(not math.isfinite(value) or value < 0 for value in floors.values()):
        raise ValueError("quality floors must be finite and non-negative")
    return floors


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", type=Path,
                        default=root / "out/target-budget-oracle-20261116/pirate-g8/lod_graph.json")
    parser.add_argument("--mesh", type=Path,
                        default=root / "out/codex-siggraph-homepage/third_party/meshoptimizer/demo/pirate.obj")
    parser.add_argument("--quality-json", type=Path,
                        help="JSON mapping node id to quality, or multi-view {views,floors}")
    parser.add_argument("--quality-floor-json", type=Path,
                        help="JSON mapping view name to its hard multi-view quality floor")
    parser.add_argument("--cost-json", type=Path,
                        help="JSON mapping node id to measured cost")
    parser.add_argument("--max-quality", type=float,
                        help="quality ceiling; defaults to the stored selection's worst error")
    parser.add_argument("--screen", type=int, nargs=2, default=(1920, 1080), metavar=("W", "H"))
    parser.add_argument("--fov-y", type=float, default=45.0)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    graph = json.loads(args.graph.read_text(encoding="utf-8"))
    nodes = {node["id"]: node for node in graph["dag"]}
    validate(nodes, graph["roots"])
    multiview = None
    floors = None
    if args.quality_json is not None:
        try:
            quality_payload = json.loads(args.quality_json.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            quality_payload = None
        if isinstance(quality_payload, dict) and "views" in quality_payload:
            multiview, embedded_floors = load_multiview_quality(args.quality_json, nodes)
            floors = load_floors(args.quality_floor_json, embedded_floors, multiview)
            quality = None
            quality_source = str(args.quality_json)
        elif args.quality_floor_json is not None:
            raise ValueError("--quality-floor-json requires multi-view quality JSON")
        else:
            quality = load_values(args.quality_json, "quality", nodes)
            quality_source = str(args.quality_json)
    elif args.quality_floor_json is not None:
        raise ValueError("--quality-floor-json requires --quality-json")
    else:
        quality = projected_errors(graph, args.mesh, args.screen, args.fov_y)
        quality_source = "projected accumulatedError proxy"
    costs = load_values(args.cost_json, "tri", nodes)
    if quality is not None and any(not math.isfinite(value) or value < 0 for value in quality.values()):
        raise ValueError("quality values must be finite and non-negative")
    if any(not math.isfinite(value) or value < 0 for value in costs.values()):
        raise ValueError("cost values must be finite and non-negative")

    stored = set(graph["selectedNodes"])
    if multiview is not None:
        if args.max_quality is not None:
            raise ValueError("--max-quality cannot be combined with multi-view floors")
        stored_quality = {view: max((values[node_id] for node_id in stored), default=0.0)
                          for view, values in multiview.items()}
        thresholds = [floors]
    else:
        stored_quality = max((quality[node_id] for node_id in stored), default=0.0)
        max_quality = stored_quality if args.max_quality is None else args.max_quality
        thresholds = sorted({value for value in quality.values() if value <= max_quality})
        if not thresholds:
            raise ValueError("quality ceiling admits no node")

    def solve_node(node_id, threshold):
        node = nodes[node_id]
        children = node.get("children", [])
        parent_option = None
        if multiview is None:
            parent_admissible = quality[node_id] <= threshold
        else:
            parent_admissible = all(multiview[view][node_id] <= threshold[view] for view in multiview)
        if parent_admissible:
            parent_option = (costs[node_id], [node_id])
        if children:
            try:
                child_cost = 0.0
                child_nodes = []
                for child in children:
                    cost, selected = solve_node(child, threshold)
                    child_cost += cost
                    child_nodes.extend(selected)
            except ValueError:
                child_option = None
            else:
                child_option = (child_cost, child_nodes)
            if child_option is not None and (parent_option is None or child_option[0] < parent_option[0]):
                return child_option
        if parent_option is None:
            raise ValueError(f"quality ceiling cannot be met under node {node_id}")
        return parent_option

    options = []
    for threshold in thresholds:
        total_cost = 0.0
        selected = []
        for tree_root in graph["roots"]:
            cost, nodes_for_root = solve_node(tree_root, threshold)
            total_cost += cost
            selected.extend(nodes_for_root)
        options.append({"qualityCeiling": threshold, "cost": total_cost,
                        "triangles": sum(nodes[node_id]["tri"] for node_id in selected),
                        "selectedNodes": sorted(selected)})
    best = min(options, key=lambda row: (row["cost"], row["triangles"],
                                         json.dumps(row["qualityCeiling"], sort_keys=True)))
    selected_quality = ({view: max((values[node_id] for node_id in best["selectedNodes"]), default=0.0)
                         for view, values in multiview.items()}
                       if multiview is not None
                       else max((quality[node_id] for node_id in best["selectedNodes"]), default=0.0))
    result = {
        "status": "quality_cost_cut_selected",
        "method": "recursive legal-cut dynamic program over quality thresholds",
        "qualitySource": quality_source,
        "costSource": str(args.cost_json) if args.cost_json else "node.tri proxy",
        "maxQuality": None if multiview is not None else max_quality,
        "multiViewQualityFloor": floors,
        "storedQuality": stored_quality,
        "selectedQuality": selected_quality,
        "selectionMode": "worst-view hard floor" if multiview is not None else "scalar ceiling",
        "thresholdsEvaluated": len(options),
        "storedSelection": {"quality": stored_quality,
                            "cost": sum(costs[node_id] for node_id in stored),
                            "triangles": sum(nodes[node_id]["tri"] for node_id in stored)},
        "selected": {key: best[key] for key in ("qualityCeiling", "cost", "triangles", "selectedNodes")},
        "matchesStoredSelection": set(best["selectedNodes"]) == stored,
        "limitations": [
            "proxy mode uses geometric error and triangle cost, not rendered quality or hardware cost",
            "measured receipts must be generated on held-out calibration views before any claim",
            "the solver preserves the saved single-parent hierarchy and cannot invent new topology",
        ],
        "inputs": {"graph": {"path": str(args.graph), "sha256": sha256(args.graph)},
                   "mesh": {"path": str(args.mesh), "sha256": sha256(args.mesh)},
                   "script": {"path": str(Path(__file__)), "sha256": sha256(Path(__file__))}},
    }
    output = args.output or args.graph.with_name("quality_cost_cut.json")
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "thresholds": len(options),
                      "selected": result["selected"],
                      "matchesStoredSelection": result["matchesStoredSelection"],
                      "output": str(output)}, indent=2))


if __name__ == "__main__":
    main()

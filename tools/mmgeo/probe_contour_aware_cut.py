#!/usr/bin/env python3
"""Choose a legal fixed-DAG cut with a contour-weighted screen-space proxy.

This is an offline hypothesis probe.  It does not alter the serialized graph or
claim that a sum of node losses is an exact image metric.  Each node receives a
deterministic proxy loss from its accumulated geometric error, projected area,
and the fraction of its projected area whose normals are grazing one of the
frozen calibration views.  A dynamic program then chooses a legal cut at an
exact triangle budget.  The resulting mesh must be rescored by the paired
hardware harness before any quality or performance claim.
"""

import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_mixed_group_cut_geometry import (  # noqa: E402
    node_triangles,
    read_mmb,
    sha256,
    write_ply,
)
from probe_legal_parent_coarsening import read_source_ply  # noqa: E402


UINT32_MAX = (1 << 32) - 1


def normalize(vector):
    length = float(np.linalg.norm(vector))
    return vector / length if length > 1e-12 else np.zeros(3, dtype=np.float64)


def camera_basis(eye, target):
    forward = normalize(target - eye)
    up = np.array((0.0, 1.0, 0.0), dtype=np.float64)
    if abs(float(np.dot(forward, up))) > 0.98:
        up = np.array((0.0, 0.0, 1.0), dtype=np.float64)
    right = normalize(np.cross(forward, up))
    camera_up = normalize(np.cross(right, forward))
    return eye, right, camera_up, forward


def node_proxy_loss(triangles, accumulated_error, cameras, width, height, fov_y,
                    contour_weight):
    """Return a conservative multi-view proxy; zero-error leaves cost zero."""
    if accumulated_error <= 0.0 or not triangles:
        return 0.0, 0.0, 0.0
    focal = height / (2.0 * math.tan(math.radians(fov_y) * 0.5))
    view_terms = []
    contour_terms = []
    projected_terms = []
    for eye, right, camera_up, forward in cameras:
        projected_area = 0.0
        grazing_area = 0.0
        depths = []
        for _material, _submesh, vertices in triangles:
            points = np.asarray([vertex[:3] for vertex in vertices], dtype=np.float64)
            normal = np.cross(points[1] - points[0], points[2] - points[0])
            world_area = 0.5 * float(np.linalg.norm(normal))
            if world_area <= 1e-12:
                continue
            unit_normal = normal / (2.0 * world_area)
            relative = points - eye
            depth = relative @ forward
            if np.all(depth <= 1e-6):
                continue
            safe_depth = np.maximum(depth, 1e-6)
            px = width * 0.5 + (relative @ right) * focal / safe_depth
            py = height * 0.5 - (relative @ camera_up) * focal / safe_depth
            screen_area = abs(float(
                (px[1] - px[0]) * (py[2] - py[0]) -
                (py[1] - py[0]) * (px[2] - px[0]))) * 0.5
            if screen_area <= 0.0:
                continue
            centroid = points.mean(axis=0)
            to_eye = normalize(eye - centroid)
            grazing = max(0.0, 1.0 - abs(float(np.dot(unit_normal, to_eye))) / 0.35)
            projected_area += screen_area
            grazing_area += screen_area * grazing
            depths.append(float(np.mean(safe_depth)))
        if projected_area <= 0.0 or not depths:
            view_terms.append(0.0)
            contour_terms.append(0.0)
            projected_terms.append(0.0)
            continue
        contour_fraction = grazing_area / projected_area
        projected_error = accumulated_error / max(min(depths), 1e-4) * focal
        area_fraction = min(projected_area / float(width * height), 1.0)
        view_terms.append(projected_error * area_fraction *
                          (1.0 + contour_weight * contour_fraction))
        contour_terms.append(contour_fraction)
        projected_terms.append(area_fraction)
    if not view_terms:
        return 0.0, 0.0, 0.0
    return (float(sum(view_terms)), float(sum(contour_terms) / len(contour_terms)),
            float(sum(projected_terms) / len(projected_terms)))


def prune_options(options):
    """Keep the lowest-loss option for each exact triangle count."""
    result = {}
    for triangles, (loss, selected) in options.items():
        old = result.get(triangles)
        if old is None or loss < old[0] - 1e-15:
            result[triangles] = (loss, selected)
    return result


def combine(left, right, budget):
    result = {}
    for left_tri, (left_loss, left_selected) in left.items():
        for right_tri, (right_loss, right_selected) in right.items():
            total = left_tri + right_tri
            if total > budget:
                continue
            candidate = (left_loss + right_loss, left_selected + right_selected)
            old = result.get(total)
            if old is None or candidate[0] < old[0] - 1e-15:
                result[total] = candidate
    return result


def validate_cut(selected, nodes, roots):
    parents = {node_id: int(row["parent"]) for node_id, row in nodes.items()}

    def descendant(node_id, ancestor):
        while node_id != UINT32_MAX:
            if node_id == ancestor:
                return True
            node_id = parents[node_id]
        return False

    selected = set(selected)
    for node_id in selected:
        if any(other != node_id and descendant(other, node_id) for other in selected):
            raise ValueError("cut contains an ancestor/descendant pair")
    covered = set()
    for root in roots:
        members = {node_id for node_id in selected if descendant(node_id, root)}
        if not members:
            raise ValueError(f"root {root} has no selected frontier")
        covered.update(members)
    if covered != selected:
        raise ValueError("selected node lies outside graph roots")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--mmb", type=Path, required=True)
    parser.add_argument("--source-ply", type=Path, required=True)
    parser.add_argument("--target-faces", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--contour-weight", type=float, default=4.0)
    parser.add_argument("--screen", type=int, nargs=2, default=(256, 256))
    parser.add_argument("--fov-y", type=float, default=45.0)
    parser.add_argument("--eye", type=float, nargs=3, action="append",
                        help="camera eye; may be repeated (default: three fixed views)")
    args = parser.parse_args()
    if args.target_faces <= 0 or args.contour_weight < 0:
        parser.error("target faces must be positive and contour weight non-negative")

    graph = json.loads(args.graph.read_text(encoding="utf-8"))
    nodes = {int(row["id"]): row for row in graph["dag"]}
    roots = [int(value) for value in graph["roots"]]
    source_vertices = read_source_ply(args.source_ply)
    mmb = read_mmb(args.mmb, nodes)
    center = np.mean(np.asarray([vertex[0] for vertex in source_vertices]), axis=0)
    eyes = args.eye or [(1.3, 0.55, 2.8), (-1.3, 0.55, 2.8), (0.0, 1.4, 2.8)]
    cameras = [camera_basis(np.asarray(eye, dtype=np.float64), center) for eye in eyes]
    width, height = args.screen
    losses = {}
    diagnostics = {}
    for node_id, node in nodes.items():
        triangles = node_triangles(mmb["nodes"][node_id], source_vertices, mmb)
        loss, contour, projected = node_proxy_loss(
            triangles, float(node["accumulatedError"]), cameras, width, height,
            args.fov_y, args.contour_weight)
        losses[node_id] = loss
        diagnostics[node_id] = {"proxy_loss": loss, "contour_fraction": contour,
                                "projected_area_fraction": projected}

    memo = {}

    def solve(node_id):
        if node_id in memo:
            return memo[node_id]
        node = nodes[node_id]
        options = {}
        if int(node["tri"]) <= args.target_faces:
            options[int(node["tri"])] = (losses[node_id], (node_id,))
        children = [int(child) for child in node.get("children", [])]
        if children:
            combined = {0: (0.0, ())}
            for child in children:
                combined = combine(combined, solve(child), args.target_faces)
            options = prune_options({**options, **combined})
        memo[node_id] = options
        return options

    total = {0: (0.0, ())}
    for root in roots:
        total = combine(total, solve(root), args.target_faces)
    if args.target_faces not in total:
        eligible = max(total) if total else 0
        raise SystemExit(f"no exact cut at {args.target_faces}; closest eligible budget {eligible}")
    loss, selected = total[args.target_faces]
    selected = tuple(sorted(selected))
    validate_cut(selected, nodes, roots)
    triangles = []
    for node_id in selected:
        triangles.extend(node_triangles(mmb["nodes"][node_id], source_vertices, mmb))
    if len(triangles) != args.target_faces:
        raise AssertionError("selected cut triangle count disagrees with DP budget")
    args.out.mkdir(parents=True, exist_ok=False)
    selected_path = args.out / "selected.ply"
    vertices, faces = write_ply(selected_path, triangles)
    receipt = {
        "status": "contour_aware_cut_geometry_complete",
        "method": "exact-budget legal-cut DP with projected grazing-normal proxy",
        "target_faces": args.target_faces,
        "selected_nodes": list(selected),
        "proxy_loss": loss,
        "contour_weight": args.contour_weight,
        "screen": [width, height],
        "fov_y": args.fov_y,
        "eyes": [list(eye) for eye in eyes],
        "faces": faces,
        "vertices": vertices,
        "graph": {"path": str(args.graph), "sha256": sha256(args.graph)},
        "mmb": {"path": str(args.mmb), "sha256": sha256(args.mmb)},
        "source_ply": {"path": str(args.source_ply), "sha256": sha256(args.source_ply)},
        "script": {"path": str(Path(__file__)), "sha256": sha256(Path(__file__))},
        "node_diagnostics": diagnostics,
        "limitations": [
            "proxy losses are not additive image metrics and ignore occlusion interactions",
            "normal grazing is a contour heuristic, not a silhouette raster measurement",
            "hardware quality and complete cost must be measured by the paired harness",
            "single asset and calibration views only; no held-out claim",
        ],
    }
    (args.out / "geometry_receipt.json").write_text(
        json.dumps(receipt, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "faces": faces,
                      "vertices": vertices, "proxy_loss": loss,
                      "selected_nodes": len(selected),
                      "output": str(selected_path)}, indent=2))


if __name__ == "__main__":
    main()

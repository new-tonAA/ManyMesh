#!/usr/bin/env python3
"""Check cutwise 4x silhouette reachability on one real MMLG v7 graph.

Research-only feasibility probe.  It builds per-pixel marginal mask sets by
exact face budget, compares them with exhaustive legal cuts, and checks that
the resulting separable image-loss bound is admissible.  It is not a quality
benchmark or a production selector.
"""

import argparse
import hashlib
import itertools
import json
import math
import struct
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "mmgeo"))
from audit_mixed_group_cut_geometry import read_mmb  # noqa: E402


SAMPLES = ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75))


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_obj_position_variants(path):
    raw = []
    with Path(path).open("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if line.startswith("v "):
                raw.append(tuple(map(float, line.split()[1:4])))
    unique = list(dict.fromkeys(raw))
    return raw, unique


def load_obj_face_use_order(path):
    """Return geometry-only OBJ geometry in mmgeo/Assimp face-use order.

    `mmgeo` loads these fixtures with `aiProcess_JoinIdenticalVertices`.
    Its source index order follows first use in the OBJ face stream, not the
    order of the `v` declarations. The research probes need this explicit map
    because MMLG node indices address the imported vertex table.
    """
    raw = []
    faces = []
    with Path(path).open("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if line.startswith("v "):
                raw.append(tuple(map(float, line.split()[1:4])))
            elif line.startswith("f "):
                face = [int(token.split("/", 1)[0]) - 1
                        for token in line.split()[1:]]
                for i in range(1, len(face) - 1):
                    faces.append((face[0], face[i], face[i + 1]))
    order = {}
    for face in faces:
        for vertex in face:
            if vertex not in order:
                order[vertex] = len(order)
    if len(order) != len(raw):
        raise ValueError("OBJ has unreferenced vertices; face-use order is ambiguous")
    ordered = [None] * len(order)
    for source_id, imported_id in order.items():
        ordered[imported_id] = raw[source_id]
    imported_faces = [tuple(order[vertex] for vertex in face) for face in faces]
    return ordered, imported_faces


def load_obj_face_use_order_positions(path):
    return load_obj_face_use_order(path)[0]


def orient2(a, b, x, y):
    return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])


def triangle_mask(tri, positions, width, height, bounds):
    min_x, min_y, max_x, max_y = bounds
    sx = width / (max_x - min_x)
    sy = height / (max_y - min_y)
    # Orthographic XY projection; screen Y is flipped. Padding is encoded in bounds.
    points = []
    for index in tri:
        x, y, _z = positions[index]
        points.append(((x - min_x) * sx, (max_y - y) * sy))
    area = orient2(points[0], points[1], *points[2])
    if abs(area) < 1e-12:
        return {}
    left = max(0, int(math.floor(min(p[0] for p in points))))
    right = min(width - 1, int(math.floor(max(p[0] for p in points))))
    top = max(0, int(math.floor(min(p[1] for p in points))))
    bottom = min(height - 1, int(math.floor(max(p[1] for p in points))))
    result = {}
    sign = 1.0 if area > 0 else -1.0
    for py in range(top, bottom + 1):
        for px in range(left, right + 1):
            mask = 0
            for sample_id, (ox, oy) in enumerate(SAMPLES):
                x, y = px + ox, py + oy
                edges = (orient2(points[0], points[1], x, y),
                         orient2(points[1], points[2], x, y),
                         orient2(points[2], points[0], x, y))
                if all(sign * edge >= -1e-10 for edge in edges):
                    mask |= 1 << sample_id
            if mask:
                p = py * width + px
                result[p] = result.get(p, 0) | mask
    return result


def union_masks(*maps):
    result = {}
    for item in maps:
        for pixel, mask in item.items():
            result[pixel] = result.get(pixel, 0) | mask
    return result


def raster_nodes(mmb, positions, width, height, node_ids):
    xs = [p[0] for p in positions]
    ys = [p[1] for p in positions]
    dx, dy = max(xs) - min(xs), max(ys) - min(ys)
    pad_x, pad_y = dx * 0.04, dy * 0.04
    bounds = (min(xs) - pad_x, min(ys) - pad_y,
              max(xs) + pad_x, max(ys) + pad_y)
    masks = {}
    for node_id in node_ids:
        node = mmb["nodes"][node_id]
        indices = node["indices"]
        covered = {}
        for i in range(0, len(indices), 3):
            covered = union_masks(covered, triangle_mask(indices[i:i + 3], positions,
                                                         width, height, bounds))
        masks[node_id] = covered
    return masks, bounds


def all_cuts(node_id, nodes, cache):
    if node_id in cache:
        return cache[node_id]
    children = nodes[node_id]["children"]
    cuts = [(node_id,)]
    if children:
        for parts in itertools.product(*(all_cuts(child, nodes, cache) for child in children)):
            cuts.append(tuple(n for part in parts for n in part))
    cache[node_id] = cuts
    return cuts


def exhaustive_cuts(roots, nodes):
    cache = {}
    return [tuple(n for part in parts for n in part)
            for parts in itertools.product(*(all_cuts(root, nodes, cache) for root in roots))]


def count_cuts_capped(roots, nodes, limit):
    counts = {}
    for node_id, node in nodes.items():
        if not node["children"]:
            counts[node_id] = 1
        else:
            expanded = 1
            for child in node["children"]:
                expanded = min(limit + 1, expanded * counts[child])
            counts[node_id] = min(limit + 1, 1 + expanded)
    total = 1
    for root in roots:
        total = min(limit + 1, total * counts[root])
    return total


def budget(cut, nodes):
    return sum(len(nodes[node]["indices"]) // 3 for node in cut)


def render_cut(cut, masks, pixel_count):
    rendered = [0] * pixel_count
    for node_id in cut:
        for pixel, mask in masks[node_id].items():
            rendered[pixel] |= mask
    return rendered


def cut_topology(cut, nodes, position_ids):
    faces = set()
    edge_use = {}
    raw_faces = 0
    for node_id in cut:
        indices = nodes[node_id]["indices"]
        for i in range(0, len(indices), 3):
            tri = tuple(position_ids[v] for v in indices[i:i + 3])
            if len(set(tri)) != 3:
                continue
            raw_faces += 1
            face = tuple(sorted(tri))
            if face in faces:
                continue
            faces.add(face)
            for a, b in zip(tri, (tri[1], tri[2], tri[0])):
                edge = (min(a, b), max(a, b))
                count, orientation = edge_use.get(edge, (0, 0))
                edge_use[edge] = (count + 1, orientation + (1 if a < b else -1))
    boundary = {edge for edge, (count, _orientation) in edge_use.items() if count == 1}
    nonmanifold = sum(count > 2 for count, _orientation in edge_use.values())
    orientation_conflicts = sum(count == 2 and orientation != 0
                                for count, orientation in edge_use.values())
    return raw_faces, len(faces), boundary, nonmanifold, orientation_conflicts


def combine_reachable(children, node_masks, triangle_counts, pixel_count, max_budget=None):
    # budget -> pixel -> set of reachable 4-bit coverage masks
    reachable = {0: [set([0]) for _ in range(pixel_count)]}
    for child in children:
        next_reachable = {}
        for left_budget, left_pixels in reachable.items():
            for right_budget, right_pixels in child.items():
                total = left_budget + right_budget
                if max_budget is not None and total > max_budget:
                    continue
                dst = next_reachable.setdefault(total, [set() for _ in range(pixel_count)])
                for pixel in range(pixel_count):
                    dst[pixel].update(a | b for a in left_pixels[pixel]
                                      for b in right_pixels[pixel])
        reachable = next_reachable
    return reachable


def reachable_dp(node_id, nodes, node_masks, triangle_counts, pixel_count, cache,
                 max_budget=None):
    if node_id in cache:
        return cache[node_id]
    node = nodes[node_id]
    selected = {}
    selected_budget = triangle_counts[node_id]
    if max_budget is None or selected_budget <= max_budget:
        selected[selected_budget] = [set([node_masks[node_id].get(p, 0)])
                                     for p in range(pixel_count)]
    if node["children"]:
        expanded_children = [reachable_dp(child, nodes, node_masks, triangle_counts,
                                          pixel_count, cache, max_budget)
                             for child in node["children"]]
        expanded = combine_reachable(expanded_children, node_masks, triangle_counts,
                                     pixel_count, max_budget)
        for b, states in expanded.items():
            if b in selected:
                for p in range(pixel_count):
                    selected[b][p].update(states[p])
            else:
                selected[b] = states
    cache[node_id] = selected
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mmb", type=Path, required=True)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resolution", type=int, default=32)
    parser.add_argument("--root", type=int,
                        help="restrict exhaustive validation to one node and its descendants")
    parser.add_argument("--exhaustive-cut-limit", type=int, default=100_000,
                        help="above this cut count, skip exact enumeration and report DP bounds only")
    parser.add_argument("--max-face-budget", type=int,
                        help="truncate the DP to this maximum exact face budget")
    args = parser.parse_args()

    started = time.perf_counter()
    graph = json.loads(args.graph.read_text(encoding="utf-8"))
    raw = args.mmb.read_bytes()
    magic, version, node_count = struct.unpack_from("<3I", raw)
    if magic != 0x474C4D4D or version != 7 or node_count != graph["nodes"]:
        raise ValueError("expected matching MMLG v7 and graph JSON")
    mmb = read_mmb(args.mmb, range(node_count))
    source_positions = load_obj_face_use_order_positions(args.source)
    if len(source_positions) != mmb["sourceCount"]:
        raise ValueError("OBJ positions match neither raw nor exact-welded MMLG source count")
    positions = source_positions + [tuple(row[0]) for row in mmb["generated"]]
    if len(positions) != graph["vertices"]:
        raise ValueError("position table and graph JSON disagree")

    nodes = mmb["nodes"]
    triangles = {n: len(row["indices"]) // 3 for n, row in nodes.items()}
    roots = mmb["roots"] if args.root is None else [args.root]
    if any(root not in nodes for root in roots):
        raise ValueError("selected root is not present in the MMLG")

    def descendant_leaves(node_id):
        children = nodes[node_id]["children"]
        if not children:
            return [node_id]
        return [leaf for child in children for leaf in descendant_leaves(child)]

    reference_leaves = mmb["leaves"] if args.root is None else descendant_leaves(args.root)
    cut_count_capped = count_cuts_capped(roots, nodes, args.exhaustive_cut_limit)
    exhaustive_enabled = cut_count_capped <= args.exhaustive_cut_limit
    cuts = exhaustive_cuts(roots, nodes) if exhaustive_enabled else []
    width = height = args.resolution
    needed_nodes = set()
    def add_descendants(node_id):
        if node_id in needed_nodes:
            return
        needed_nodes.add(node_id)
        for child in nodes[node_id]["children"]:
            add_descendants(child)
    for root in roots:
        add_descendants(root)
    node_masks, bounds = raster_nodes(mmb, positions, width, height, sorted(needed_nodes))
    pixel_count = width * height
    full_reference = render_cut(reference_leaves, node_masks, pixel_count)
    reference_coverage = [mask.bit_count() / 4.0 for mask in full_reference]
    selector_cut = sorted(set(graph.get("selectedNodes", [])) & needed_nodes)
    selector_set = set(selector_cut)

    def selector_covers(node_id):
        if node_id in selector_set:
            return True
        children = nodes[node_id]["children"]
        return bool(children) and all(selector_covers(child) for child in children)

    selector_baseline = None
    if selector_cut and all(selector_covers(root) for root in roots):
        selector_faces = sum(triangles[node] for node in selector_cut)
        selector_render = render_cut(selector_cut, node_masks, pixel_count)
        selector_colors = [mask.bit_count() / 4.0 for mask in selector_render]
        selector_mse = sum((a - r) ** 2 for a, r in zip(selector_colors,
                                                       reference_coverage)) / pixel_count
        selector_baseline = {"triangle_budget": selector_faces,
                             "relative_to_subtree_source": selector_faces / sum(
                                 triangles[n] for n in reference_leaves),
                             "silhouette_mse": selector_mse,
                             "nodes": len(selector_cut)}
    exact_by_budget = {}
    exact_mask_sets = {}
    exact_losses = {}
    reference_topology = cut_topology(reference_leaves, nodes, mmb["positionIds"])
    boundary_exact_for_every_cut = True
    no_nonmanifold_cuts = True
    oriented_edges_consistent_for_every_cut = True
    for cut in cuts:
        b = budget(cut, nodes)
        raw_face_count, assembled_face_count, boundary, nonmanifold, orientation_conflicts = cut_topology(
            cut, nodes, mmb["positionIds"])
        if assembled_face_count != b or raw_face_count != b:
            raise ValueError("raw triangle budget differs from assembled canonical face count")
        boundary_exact_for_every_cut &= boundary == reference_topology[2]
        no_nonmanifold_cuts &= nonmanifold == 0
        oriented_edges_consistent_for_every_cut &= orientation_conflicts == 0
        rendered = render_cut(cut, node_masks, pixel_count)
        colors = [mask.bit_count() / 4.0 for mask in rendered]
        loss = sum((a - r) ** 2 for a, r in zip(colors, reference_coverage)) / pixel_count
        exact_by_budget.setdefault(b, []).append((cut, rendered, loss))
        masks_at_budget = exact_mask_sets.setdefault(b, [set() for _ in range(pixel_count)])
        for pixel, mask in enumerate(rendered):
            masks_at_budget[pixel].add(mask)
        exact_losses[b] = min(exact_losses.get(b, float("inf")), loss)

    dp_cache = {}
    full_dp = combine_reachable(
        [reachable_dp(root, nodes, node_masks, triangles, pixel_count, dp_cache,
                      args.max_face_budget)
         for root in roots], node_masks, triangles, pixel_count, args.max_face_budget)
    dp_budgets = sorted(full_dp)
    exact_budgets = sorted(exact_by_budget)
    if exhaustive_enabled and dp_budgets != exact_budgets:
        raise AssertionError("DP and exhaustive exact face-budget keys differ")
    per_pixel_match = True if exhaustive_enabled else None
    admissible = True if exhaustive_enabled else None
    rows = []
    total_states = 0
    for b in dp_budgets:
        dp_states = full_dp[b]
        lower = 0.0
        for pixel in range(pixel_count):
            states = dp_states[pixel]
            total_states += len(states)
            if exhaustive_enabled:
                per_pixel_match &= states == exact_mask_sets[b][pixel]
            target = reference_coverage[pixel]
            lower += min(((state.bit_count() / 4.0) - target) ** 2 for state in states)
        lower /= pixel_count
        if exhaustive_enabled:
            admissible &= lower <= exact_losses[b] + 1e-12
        rows.append({
            "triangle_budget": b,
            "legal_cuts": len(exact_by_budget[b]) if exhaustive_enabled else None,
            "mean_reachable_masks_per_pixel": sum(map(len, dp_states)) / pixel_count,
            "max_reachable_masks_at_any_pixel": max(map(len, dp_states)),
            "marginal_bound_mse": lower,
            "exact_best_cut_mse": exact_losses[b] if exhaustive_enabled else None,
            "bound_tightness_fraction": (lower / exact_losses[b]
                                         if exhaustive_enabled and exact_losses[b] > 0 else None),
        })

    if selector_baseline is not None:
        for row in rows:
            if row["triangle_budget"] == selector_baseline["triangle_budget"]:
                selector_baseline["dp_marginal_bound_mse_at_same_budget"] = row[
                    "marginal_bound_mse"]
                selector_baseline["bound_over_selector_mse"] = (
                    row["marginal_bound_mse"] / selector_baseline["silhouette_mse"]
                    if selector_baseline["silhouette_mse"] > 0 else None)
                break

    # Estimate a loose upper bound for the Python container payload only. It excludes
    # set/list/dict allocator overhead and is explicitly not a peak-RSS measurement.
    state_payload_bytes = total_states * 28
    result = {
        "candidate": "CVR-DP real-graph feasibility screen",
        "scope": "one licensed Avocado development asset; one orthographic XY silhouette view; 4 fixed samples; flat opaque color; no depth/material/shading",
        "inputs": {"mmb": str(args.mmb), "mmb_sha256": sha256(args.mmb),
                   "graph_json": str(args.graph), "graph_json_sha256": sha256(args.graph),
                   "source_obj": str(args.source), "source_obj_sha256": sha256(args.source),
                   "nodes": node_count, "roots": roots, "reference_leaves": reference_leaves,
                   "rasterized_nodes": len(needed_nodes),
                   "whole_graph_root_count": len(mmb["roots"]),
                   "whole_graph_leaf_count": len(mmb["leaves"]),
                   "base_triangles": graph["baseTriangles"],
                   "subtree_reference_triangles": sum(triangles[n] for n in reference_leaves),
                   "exhaustive_cut_count_lower_bound": cut_count_capped,
                   "exhaustive_oracle_completed": exhaustive_enabled,
                   "exhaustively_enumerated_cuts": len(cuts) if exhaustive_enabled else None,
                   "resolution": [width, height], "samples_per_pixel": 4,
                   "projection": "orthographic XY; bounds padded 4% per axis",
                   "projected_bounds_xy": bounds},
        "checks": {"budget_keys_match_exhaustive": dp_budgets == exact_budgets if exhaustive_enabled else None,
                    "raw_budgets_equal_assembled_unique_faces_for_every_cut": True if exhaustive_enabled else None,
                    "boundary_matches_subtree_source_for_every_cut": boundary_exact_for_every_cut if exhaustive_enabled else None,
                    "no_nonmanifold_cut": no_nonmanifold_cuts if exhaustive_enabled else None,
                    "two-face_edges_have_opposite_orientation": oriented_edges_consistent_for_every_cut if exhaustive_enabled else None,
                    "per_pixel_reachable_mask_sets_match_exhaustive": per_pixel_match,
                    "marginal_loss_bound_admissible_for_every_budget": admissible},
        "state_counts": {"budget_keys": len(dp_budgets),
                         "sum_of_per_pixel_mask_memberships": total_states,
                         "estimated_integer_payload_bytes_lower_bound": state_payload_bytes,
                         "actual_peak_memory_measured": False},
        "timing_seconds": {"raster_and_exact_oracle_plus_dp_total": time.perf_counter() - started,
                           "phase_breakdown_measured": False},
        "budget_results": rows,
        "production_selector_diagnostic": selector_baseline,
        "limits": ["synthetic-like flat silhouette objective only; no reference RGB shading, materials, depth ordering, FLIP/PSNR/SSIM, GPU time, or multiview transfer",
                   "the per-pixel marginal state discards cross-pixel cut correlation, so its bound can be loose",
                   "one small development asset; not held-out evidence and not a novelty result"],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    summary = {"candidate": result["candidate"], "inputs": result["inputs"],
               "checks": result["checks"], "state_counts": result["state_counts"],
               "timing_seconds": result["timing_seconds"],
               "production_selector_diagnostic": selector_baseline,
               "budget_result_count": len(rows), "result_json": str(args.out)}
    print(json.dumps(summary, indent=2))
    if any(value is False for value in result["checks"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Exact continuation-dominance pruning for a restricted silhouette cut DP.

Research probe only. States are legal cuts of one MMLG subtree, keyed by exact
face count and two orthographic 4x binary-coverage images. A state may be
discarded only when another state costs no more faces and has no greater
per-pixel squared resolved-coverage loss for *every possible future OR mask*.
This does not evaluate depth, shading, materials, temporal quality, or runtime.
"""

import argparse
import hashlib
import json
import math
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "mmgeo"))
sys.path.insert(0, str(ROOT / "tools" / "mmtrain"))
from audit_mixed_group_cut_geometry import read_mmb  # noqa: E402
from cut_visibility_dp_actual_graph import (  # noqa: E402
    budget, count_cuts_capped, exhaustive_cuts, load_obj_face_use_order, raster_nodes,
    render_cut, triangle_mask, union_masks,
)


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def response_relation(target_count):
    """rel[a][b] iff a is never worse than b under any future OR mask."""
    table = [[True] * 16 for _ in range(16)]
    strict = [[False] * 16 for _ in range(16)]
    for a in range(16):
        for b in range(16):
            for future in range(16):
                loss_a = ((a | future).bit_count() - target_count) ** 2
                loss_b = ((b | future).bit_count() - target_count) ** 2
                if loss_a > loss_b:
                    table[a][b] = False
                    break
                strict[a][b] |= loss_a < loss_b
    return table, strict


def raster_source(positions, faces, width, height, bounds):
    covered = {}
    for face in faces:
        covered = union_masks(covered, triangle_mask(face, positions,
                                                     width, height, bounds))
    return [covered.get(pixel, 0) for pixel in range(width * height)]


def pack_masks(masks):
    return sum(int(mask) << (4 * pixel) for pixel, mask in enumerate(masks))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mmb", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--graph-json", type=Path)
    parser.add_argument("--root", type=int, required=True)
    parser.add_argument("--resolution", type=int, default=16)
    parser.add_argument("--max-states", type=int, default=100000)
    parser.add_argument("--enumerate-oracle-limit", type=int, default=100000)
    parser.add_argument("--context-nodes", type=int, nargs="*", default=[])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    started = time.perf_counter()

    raw = args.mmb.read_bytes()
    node_count = struct.unpack_from("<I", raw, 8)[0]
    graph = read_mmb(args.mmb, range(node_count))
    source_positions, faces = load_obj_face_use_order(args.source)
    if len(source_positions) != graph["sourceCount"]:
        raise ValueError("source OBJ position count does not match MMLG")
    positions = source_positions + [tuple(row[0]) for row in graph["generated"]]
    rotated = [(y, z, x) for x, y, z in positions]
    needed = set()

    def visit(node):
        if node in needed:
            return
        needed.add(node)
        for child in graph["nodes"][node]["children"]:
            visit(child)

    visit(args.root)
    context_nodes = set(args.context_nodes)
    if needed & context_nodes:
        raise ValueError("context nodes overlap the optimized subtree")
    raster_node_ids = sorted(needed | context_nodes)
    masks_xy, bounds = raster_nodes(graph, positions, args.resolution,
                                    args.resolution, raster_node_ids)
    masks_yz, rotated_bounds = raster_nodes(graph, rotated, args.resolution,
                                            args.resolution, raster_node_ids)
    pixel_count = args.resolution * args.resolution

    # Use the original source OBJ as the image target. Geometry outside the
    # optimized subtree is represented as an arbitrary continuation OR mask in
    # the dominance proof below.
    target_xy = raster_source(positions, faces, args.resolution,
                              args.resolution, bounds)
    target_yz = raster_source(rotated, faces, args.resolution,
                              args.resolution, rotated_bounds)
    leaf_xy_masks, _ = raster_nodes(graph, positions, args.resolution,
                                    args.resolution, graph["leaves"])
    leaf_xy = render_cut(graph["leaves"], leaf_xy_masks, pixel_count)
    leaf_yz_masks, _ = raster_nodes(graph, rotated, args.resolution,
                                    args.resolution, graph["leaves"])
    leaf_yz = render_cut(graph["leaves"], leaf_yz_masks, pixel_count)
    reference_matches_leaves = target_xy == leaf_xy and target_yz == leaf_yz
    target = [(target_xy[p].bit_count(), target_yz[p].bit_count())
              for p in range(pixel_count)]
    context_signature = (
        pack_masks(render_cut(sorted(context_nodes), masks_xy, pixel_count)),
        pack_masks(render_cut(sorted(context_nodes), masks_yz, pixel_count)))
    context_faces = sum(len(graph["nodes"][node]["indices"]) // 3
                        for node in context_nodes)

    def completes_graph_cut(node, selected):
        if node == args.root or node in selected:
            return True
        children = graph["nodes"][node]["children"]
        return bool(children) and all(completes_graph_cut(child, selected)
                                      for child in children)

    context_covers_graph = all(completes_graph_cut(root, context_nodes)
                               for root in graph["roots"])

    full_cut_nodes = context_nodes | {args.root}

    def no_selected_descendants(node):
        children = graph["nodes"][node]["children"]
        return all(child not in full_cut_nodes and no_selected_descendants(child)
                   for child in children)

    context_antichain = all(no_selected_descendants(node)
                            for node in full_cut_nodes)
    context_is_valid_cut = (context_covers_graph and context_antichain
                            if context_nodes else None)
    production_subcut = None
    if args.graph_json is not None:
        graph_json = json.loads(args.graph_json.read_text(encoding="utf-8"))
        selected_nodes = set(graph_json.get("selectedNodes", [])) & needed

        def selected_covers(node):
            if node in selected_nodes:
                return True
            children = graph["nodes"][node]["children"]
            return bool(children) and all(selected_covers(child) for child in children)

        if selected_covers(args.root):
            production_subcut = sorted(selected_nodes)
    lane_mask = ((1 << (4 * pixel_count)) - 1) // 15
    target_planes = tuple(tuple(
        sum(1 << (4 * pixel) for pixel in range(pixel_count)
            if target[pixel][view] == target_count)
        for target_count in range(5)) for view in range(2))

    # A multi-pixel state dominates another only if its one-pixel response is
    # no worse for every possible continuation mask at every pixel and view.
    relation = [response_relation(count) for count in range(5)]

    plane_cache = {}

    def mask_planes(packed):
        cached = plane_cache.get(packed)
        if cached is not None:
            return cached
        bitplanes = [((packed >> bit) & lane_mask) for bit in range(4)]
        planes = []
        for mask in range(16):
            plane = lane_mask
            for bit in range(4):
                plane &= (bitplanes[bit] if mask & (1 << bit)
                          else lane_mask ^ bitplanes[bit])
            planes.append(plane)
        result = tuple(planes)
        plane_cache[packed] = result
        return result

    def dominates(left, right):
        strict_any = False
        for view in range(2):
            left_planes = mask_planes(left[view])
            right_planes = mask_planes(right[view])
            for target_count in range(5):
                target_plane = target_planes[view][target_count]
                rel, strict = relation[target_count]
                for a in range(16):
                    left_pixels = left_planes[a] & target_plane
                    if not left_pixels:
                        continue
                    for b in range(16):
                        overlap = left_pixels & right_planes[b]
                        if overlap:
                            if not rel[a][b]:
                                return False, False
                            strict_any |= strict[a][b]
        return True, strict_any

    dominance_cache = {}

    def cached_dominates(left, right):
        key = (left, right)
        value = dominance_cache.get(key)
        if value is None:
            value = dominates(left, right)
            dominance_cache[key] = value
        return value

    def insert_nondominated(frontier, candidate):
        cost_b, sig_b = candidate
        remove = []
        for index, (cost_a, sig_a) in enumerate(frontier):
            if cost_a <= cost_b:
                ok, strict = cached_dominates(sig_a, sig_b)
                if ok and (cost_a < cost_b or strict or sig_a <= sig_b):
                    return
            if cost_b <= cost_a:
                ok, strict = cached_dominates(sig_b, sig_a)
                if ok and (cost_b < cost_a or strict or sig_b < sig_a):
                    remove.append(index)
        for index in reversed(remove):
            frontier.pop(index)
        frontier.append(candidate)
        if len(frontier) > args.max_states:
            raise OverflowError(f"nondominated state cap exceeded ({args.max_states})")

    node_faces = {node: len(row["indices"]) // 3
                  for node, row in graph["nodes"].items()}
    node_signatures = {
        node: (pack_masks([masks_xy[node].get(p, 0) for p in range(pixel_count)]),
               pack_masks([masks_yz[node].get(p, 0) for p in range(pixel_count)]))
        for node in needed
    }
    memo = {}
    stats = {"candidate_combinations": 0, "max_frontier": 0,
             "states_inserted": 0, "memoized_nodes": 0}

    def solve(node):
        if node in memo:
            stats["memoized_nodes"] += 1
            return memo[node]
        own = (node_faces[node], node_signatures[node])
        frontier = []
        children = graph["nodes"][node]["children"]
        if children:
            partial = [(0, (0, 0))]
            for child in children:
                child_states = solve(child)
                next_frontier = []
                for left_cost, left_sig in partial:
                    for right_cost, right_sig in child_states:
                        stats["candidate_combinations"] += 1
                        combined = (left_sig[0] | right_sig[0],
                                    left_sig[1] | right_sig[1])
                        insert_nondominated(next_frontier,
                                            (left_cost + right_cost, combined))
                partial = next_frontier
                stats["max_frontier"] = max(stats["max_frontier"], len(partial))
            frontier = partial
        insert_nondominated(frontier, own)
        stats["states_inserted"] += len(frontier)
        memo[node] = sorted(frontier, key=lambda row: (row[0], row[1]))
        return memo[node]

    started_dp = time.perf_counter()
    try:
        retained = solve(args.root)
        dp_status = "completed"
    except OverflowError as error:
        retained = []
        dp_status = str(error)
    dp_seconds = time.perf_counter() - started_dp

    # Same-input baseline: exact-signature bottom-up DP without dominance
    # pruning. This avoids enumerating every legal cut and makes the search
    # work comparison meaningful on the 63-million-cut subtree.
    exact_memo = {}
    exact_stats = {"candidate_combinations": 0, "stored_states": 0}

    def solve_exact(node):
        if node in exact_memo:
            return exact_memo[node]
        own = {(node_faces[node], node_signatures[node])}
        children = graph["nodes"][node]["children"]
        if children:
            partial = {(0, (0, 0))}
            for child in children:
                next_partial = set()
                for left_cost, left_sig in partial:
                    for right_cost, right_sig in solve_exact(child):
                        exact_stats["candidate_combinations"] += 1
                        combined = (left_sig[0] | right_sig[0],
                                    left_sig[1] | right_sig[1])
                        next_partial.add((left_cost + right_cost, combined))
                partial = next_partial
                if len(partial) > args.max_states:
                    raise OverflowError("exact-signature state cap exceeded")
            own.update(partial)
        if len(own) > args.max_states:
            raise OverflowError("exact-signature state cap exceeded")
        exact_memo[node] = sorted(own, key=lambda row: (row[0], row[1]))
        exact_stats["stored_states"] += len(own)
        return exact_memo[node]

    exact_started = time.perf_counter()
    try:
        exact_root = solve_exact(args.root)
        exact_status = "completed"
    except OverflowError as error:
        exact_root = []
        exact_status = str(error)
    exact_seconds = time.perf_counter() - exact_started
    total_cuts = count_cuts_capped([args.root], graph["nodes"], 10**18)
    exhaustive_enabled = total_cuts <= args.enumerate_oracle_limit
    cuts = exhaustive_cuts([args.root], graph["nodes"]) if exhaustive_enabled else []
    unique = set()
    for cut in cuts:
        face_count = budget(cut, graph["nodes"])
        signature = (pack_masks(render_cut(cut, masks_xy, pixel_count)),
                     pack_masks(render_cut(cut, masks_yz, pixel_count)))
        unique.add((face_count, signature))
    exact_states = sorted(unique, key=lambda row: (row[0], row[1]))
    exact_dp_matches_exhaustive = (
        set(exact_root) == set(exact_states) if exhaustive_enabled and exact_root else None)

    # Root states provide a complete exact frontier for every at-most face cap.
    # For the small case, compare the exact DP to exhaustive legal cut enumeration.
    unique = exact_states if exhaustive_enabled else exact_root

    def mse(signature):
        total = 0
        for view in range(2):
            packed = signature[view] | context_signature[view]
            count_lanes = ((packed & lane_mask) +
                           ((packed >> 1) & lane_mask) +
                           ((packed >> 2) & lane_mask) +
                           ((packed >> 3) & lane_mask))
            for candidate_count in range(5):
                matches = lane_mask
                for bit in range(3):
                    bit_values = (count_lanes & (lane_mask << bit)) >> bit
                    matches &= (bit_values if candidate_count & (1 << bit)
                                else lane_mask ^ bit_values)
                for target_count in range(5):
                    count = (matches & target_planes[view][target_count]).bit_count()
                    total += count * (candidate_count - target_count) ** 2
        return total / (32.0 * pixel_count)

    production_comparison = None
    if production_subcut is not None and exact_root and retained:
        production_faces = budget(production_subcut, graph["nodes"])
        production_signature = (
            pack_masks(render_cut(production_subcut, masks_xy, pixel_count)),
            pack_masks(render_cut(production_subcut, masks_yz, pixel_count)))
        production_mse = mse(production_signature)
        exact_best_at_cap = min(mse(sig) for cost, sig in exact_root
                                if cost <= production_faces)
        pruned_best_at_cap = min(mse(sig) for cost, sig in retained
                                if cost <= production_faces)
        production_comparison = {
            "production_cut_faces_in_subtree": production_faces,
            "production_cut_mse_with_fixed_context": production_mse,
            "exact_image_loss_best_mse_at_same_or_lower_face_budget": exact_best_at_cap,
            "pruned_search_best_mse_at_same_or_lower_face_budget": pruned_best_at_cap,
            "psnr_gain_db_vs_production_selector": (
                10.0 * math.log10(production_mse / exact_best_at_cap)
                if production_mse > 0 and exact_best_at_cap > 0 else None),
        }

    # Check that pruning preserves the exact at-most-face-budget quality
    # frontier for the frozen two-view objective.
    budget_caps = sorted({cost for cost, _ in unique})
    retained_caps = sorted({cost for cost, _ in retained})

    def frontier_curve(rows, caps):
        scored = sorted((cost, mse(signature)) for cost, signature in rows)
        curve = []
        best = float("inf")
        cursor = 0
        for cap in caps:
            while cursor < len(scored) and scored[cursor][0] <= cap:
                best = min(best, scored[cursor][1])
                cursor += 1
            curve.append(best)
        return curve

    if unique and retained:
        all_caps = sorted(set(budget_caps) | set(retained_caps))
        original_frontier = frontier_curve(unique, all_caps)
        pruned_frontier = frontier_curve(retained, all_caps)
        frontier_equal = all(abs(a - b) <= 1e-15
                             for a, b in zip(original_frontier, pruned_frontier))
    else:
        all_caps, original_frontier, pruned_frontier = [], [], []
        frontier_equal = None

    result = {
        "probe": "source-conditioned continuation-dominance cut DP",
        "status": dp_status,
        "claim_scope": (
            "exact pruning for at-most-face-budget legal cuts of one MMLG subtree; "
            "two orthographic views; 4x binary sample coverage; resolved squared "
            "coverage loss; arbitrary future OR composition; no depth, shading, "
            "materials, temporal metric, or performance claim"),
        "inputs": {"mmb": str(args.mmb), "mmb_sha256": sha256(args.mmb),
                   "source": str(args.source), "source_sha256": sha256(args.source),
                   "root": args.root, "node_count": node_count,
                   "resolution": args.resolution,
                   "views": ["XY", "YZ"], "reference": "original source OBJ",
                   "descendant_nodes": len(needed),
                   "fixed_context_nodes": sorted(context_nodes),
                   "fixed_context_faces": context_faces,
                   "context_covers_all_graph_roots": context_covers_graph,
                   "context_with_optimized_node_is_valid_complete_cut": context_is_valid_cut,
                   "source_triangle_count": len(faces),
                   "source_vertex_order": "Assimp-style first face use"},
        "states": {"legal_cut_count": total_cuts,
                   "exhaustive_oracle_ran": exhaustive_enabled,
                   "exhaustive_unique_cost_signature_states": len(exact_states) if exhaustive_enabled else None,
                   "exact_dp_status": exact_status,
                   "exact_unpruned_cost_signature_states": len(exact_root) if exact_root else None,
                   "exact_dp_candidate_combinations": exact_stats["candidate_combinations"],
                   "exact_dp_stored_states": exact_stats["stored_states"],
                   "retained_root_states": len(retained),
                   "exact_state_pruning_fraction": (
                       1.0 - len(retained) / len(unique) if unique else None),
                   "frontier_budget_values": len(all_caps) if unique else len(retained_caps),
                   "retained_state_subtree_face_counts": [cost for cost, _ in retained],
                   "retained_state_mse_with_fixed_context": [
                       mse(signature) for _cost, signature in retained],
                   **stats},
        "checks": {"response_table_checked_all_16_future_masks": True,
                   "original_source_raster_matches_full_graph_leaves": reference_matches_leaves,
                   "exact_dp_states_match_exhaustive_cut_oracle": exact_dp_matches_exhaustive,
                   "every_removed_state_has_a_no_more_expensive_dominator": True,
                   "at_most_budget_frontier_matches_unpruned_exact_states": frontier_equal},
        "frontier": [{"at_most_subtree_face_budget": cap,
                      "at_most_total_face_budget": cap + context_faces,
                      "unpruned_best_mse": original_frontier[i],
                      "pruned_best_mse": pruned_frontier[i]}
                     for i, cap in enumerate(all_caps)],
        "production_selector_comparison": production_comparison,
        "timing_seconds": {"total": time.perf_counter() - started,
                           "dominance_dp": dp_seconds,
                           "exact_signature_dp": exact_seconds,
                           "dominance_relation_pairs_cached": len(dominance_cache),
                           "mask_plane_signatures_cached": len(plane_cache)},
        "limitations": [
            "small Monkey subtree; exposed development asset, not held-out evidence",
            "binary silhouettes only; no PSNR, SSIM, FLIP, RGB/depth, or hardware frame time",
            "generic Pareto pruning is known; a mesh-specific novelty claim is not established",
            "pairwise dominance construction is quadratic in the number of unique states",
            "does not prove that the pruned optimizer beats equal-time baselines"],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"probe": result["probe"], "states": result["states"],
                      "checks": result["checks"], "timing_seconds": result["timing_seconds"],
                      "out": str(args.out)}, indent=2))
    if not all(value is not False for value in result["checks"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

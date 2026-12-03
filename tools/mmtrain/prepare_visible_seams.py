#!/usr/bin/env python3
"""Choose visible or facing-only seams at the same certified edge quota."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import time

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix

from preflight_base_cut_seams import ROOT, digest, edge_incidence
from source_contour_visibility import visible_fraction
from prepare_certified_seams import archived_batch, extend_batch, wire_entry
from preflight_appearance_meshes import export_appearance_objs
from prepare_repartitioned_meshoptimizer import check_pair, compact, directed_boundary, surface_type, verify_block_states
from score_endpoint_quota_control import read

ARMS = ("facing_seam", "visible_seam")


def projected_weights(points, faces, wanted):
    """Return projected lengths with and without frontmost visibility."""
    source = points[faces]
    normals = np.cross(source[:, 1] - source[:, 0], source[:, 2] - source[:, 0])
    indexed = sorted(wanted)
    adjacency = edge_incidence(faces)
    uses = np.asarray([[i for i, _ in adjacency[e]] for e in indexed], dtype=int).reshape(-1, 2)
    weights = np.zeros((2, len(indexed)))
    for k in range(16):
        z = 1 - 2 * (k + 0.5) / 16
        phi = 0.137 + k * np.pi * (3 - np.sqrt(5))
        axis = np.r_[np.sqrt(1 - z * z) * np.array([np.cos(phi), np.sin(phi)]), z]
        x = np.cross(axis, (0, 0, 1))
        x /= np.linalg.norm(x)
        y = np.cross(axis, x)
        projected = points @ np.array((x, y, axis)).T
        triangles = projected[faces]
        origin = projected[:, :2].min(axis=0) - 1e-9
        scale = 47.99 / np.maximum(projected[:, :2].max(axis=0) - origin, 1e-9)
        low = np.floor((triangles[:, :, :2].min(axis=1) - origin - 1e-10) * scale).astype(int).clip(0, 47)
        high = np.floor((triangles[:, :, :2].max(axis=1) - origin + 1e-10) * scale).astype(int).clip(0, 47)
        cells = [[] for _ in range(48 * 48)]
        for i, ((ax, ay), (bx, by)) in enumerate(zip(low, high, strict=True)):
            for row in range(ay, by + 1):
                for col in range(ax, bx + 1):
                    cells[row * 48 + col].append(i)
        signs = normals @ axis
        for i in np.flatnonzero(signs[uses[:, 0]] * signs[uses[:, 1]] < 0):
            a, b = projected[list(indexed[i])]
            length = np.linalg.norm(a[:2] - b[:2])
            ax, ay = np.floor((np.minimum(a[:2], b[:2]) - origin - 1e-10) * scale).astype(int).clip(0, 47)
            bx, by = np.floor((np.maximum(a[:2], b[:2]) - origin + 1e-10) * scale).astype(int).clip(0, 47)
            ids = {f for row in range(ay, by + 1) for col in range(ax, bx + 1) for f in cells[row * 48 + col]}
            ids.difference_update(uses[i])
            fraction = visible_fraction(a, b, triangles[sorted(ids)]) if ids else 1.0
            weights[:, i] += length * np.array((1.0, fraction)) / 16
    return dict(zip(indexed, weights.T, strict=True))


def cut_model(labels, fixed, links, quota):
    n, m = len(labels), len(links)
    matrix = lil_matrix((2 + 4 * m, n + m))
    matrix[0, :n] = 1
    matrix[1, n:] = 1
    for k, (a, b) in enumerate(links):
        row = 2 + 4 * k
        for offset, coeffs in enumerate(((1, -1, -1), (-1, 1, -1), (-1, -1, 1), (1, 1, 1))):
            matrix[row + offset, a], matrix[row + offset, b], matrix[row + offset, n + k] = coeffs
    lo, hi = np.zeros(n + m), np.ones(n + m)
    locks = np.flatnonzero(fixed)
    lo[locks] = hi[locks] = labels[locks]
    constraint = LinearConstraint(matrix.tocsc(), np.r_[labels.sum(), quota, np.full(4 * m, -np.inf)],
                                  np.r_[labels.sum(), quota, np.tile((0, 0, 0, 2), m)])
    return Bounds(lo, hi), constraint, np.r_[np.ones(n), np.zeros(m)]


def optimize(weights, labels, fixed, links, quota, model):
    bounds, constraint, integral = model
    cost = -weights / max(1e-14, float(weights.max()))
    fit = milp(np.r_[np.zeros(len(labels)), cost], integrality=integral, bounds=bounds, constraints=constraint,
               options={"time_limit": 2.0, "mip_rel_gap": 0.0})
    meta = {"solver_status": int(fit.status)}
    if fit.x is None or fit.status != 0 or abs(fit.fun - fit.mip_dual_bound) > 1e-7:
        return None, meta
    best = np.rint(fit.x[:len(labels)]).astype(int)
    cut = best[links[:, 0]] != best[links[:, 1]]
    if cut.sum() != quota or best.sum() != labels.sum() or np.any(best[fixed] != labels[fixed]):
        raise ValueError("Certified seam solve violated exact edge or face constraints")
    return best, {**meta, "objective": float(weights[cut].sum()), "bound": float(fit.mip_dual_bound),
                  "changed_face_indices": np.flatnonzero(best != labels).tolist()}


def prepare(job):
    previous, certified, assignment, args = job
    start = time.perf_counter()
    slug = previous["asset"]
    owner_path = args.ownership.parent / f"{slug}.npz"
    seam_path = args.seams.parent / f"{slug}.npz"
    if digest(owner_path) != assignment["ownership_sha256"] or digest(seam_path) != assignment["seams_sha256"]:
        raise ValueError("Archived source artifacts changed")
    with np.load(owner_path, allow_pickle=False) as d:
        owners, quotas, nodes = (d[k] for k in ("owners", "quotas", "nodes"))
    with np.load(seam_path, allow_pickle=False) as d:
        points, faces = (d[k] for k in ("points", "faces"))
    request, prefix = (args.bc12_run / slug / name for name in ("request.json", "response.json"))
    if digest(request) != certified["request_sha256"] or digest(prefix) != certified["response_sha256"]:
        raise ValueError("BC-12 archived worker prefix changed")
    original = [faces[owners == i] for i in range(len(nodes))]
    _, response11, control = archived_batch(points, original, quotas, nodes, previous, args.bc11_run / slug)
    stock_requests, stock_response = read(request), read(prefix)
    offset = len(response11)
    slots = {int(n): i for i, n in enumerate(nodes)}
    baseline_source = original.copy()
    eligible, all_pairs, wanted = [], [], set()
    incidence = np.bincount(faces.ravel(), minlength=len(points))
    for old, bound in zip(previous["pairs"], certified["pairs"], strict=True):
        if old["nodes"] != bound["nodes"]:
            raise ValueError("Pair lineage changed")
        pair = tuple(slots[n] for n in old["nodes"])
        all_pairs.append(pair)
        block = np.concatenate([original[i] for i in pair])
        labels = np.repeat((0, 1), [len(original[i]) for i in pair])
        greedy = labels.copy()
        if old["status"] == "admitted":
            moved = old["objectives"]["compact_partition"]["moved_face_indices"]
            greedy[moved] = 1 - greedy[moved]
        for side, i in enumerate(pair):
            baseline_source[i] = block[greedy == side]
        if bound["status"] in ("accepted", "simplification_ineligible"):
            accepted = labels.copy()
            moved = bound["changed_face_indices"]
            accepted[moved] = 1 - accepted[moved]
            for side, i in enumerate(pair):
                patch = block[accepted == side]
                used, entry = wire_entry(points, patch, quotas[i])
                if stock_requests[offset] != entry:
                    raise ValueError("BC-12 worker patch order changed")
                if bound["status"] == "accepted":
                    baseline_source[i] = patch
                    control[i] = used[np.asarray(stock_response[offset]["indices"]).reshape(-1, 3)]
                offset += 1
        if bound["status"] not in ("accepted", "no_shorter_cut"):
            continue
        inside = np.bincount(block.ravel(), minlength=len(points))
        exterior = set(np.flatnonzero((inside > 0) & (inside < incidence)))
        exterior.update(v for e in directed_boundary(block) for v in e)
        internal = [(e, [j for j, _ in uses]) for e, uses in edge_incidence(block).items() if len(uses) == 2]
        wanted.update(e for e, _ in internal)
        eligible.append((pair, block, labels, sorted(exterior), internal, bound["optimized_edges"]))
    if offset != len(stock_response):
        raise ValueError("Incomplete BC-12 worker replay")
    occupied = {i for pair in all_pairs for i in pair}
    all_pairs.extend((i,) for i in range(len(nodes)) if i not in occupied)
    directory = args.out / slug
    directory.mkdir()
    stock = export_appearance_objs(directory / "replay", {"certified_partition": compact(points, np.concatenate(control))})
    if stock != certified["obj_sha256"]:
        raise ValueError("BC-12 stock OBJ did not replay")

    weights = projected_weights(points, faces, wanted)
    proposals, diagnostics, appended = [], [], []
    for pair, block, source, exterior, internal, count in eligible:
        links = np.asarray([f for _, f in internal], dtype=int)
        fixed = np.isin(block, exterior).any(axis=1)
        objective = np.asarray([weights[e] for e, _ in internal]).T
        model = cut_model(source, fixed, links, count)
        fits = [optimize(w, source, fixed, links, count, model) for w in objective]
        row = {"nodes": [int(nodes[i]) for i in pair], "seam_edges": count, "source_faces": len(block),
               **{arm: fit[1] for arm, fit in zip(ARMS, fits, strict=True)}}
        diagnostics.append(row)
        if any(fit[0] is None for fit in fits):
            row["status"] = "uncertified"
            continue
        if np.array_equal(fits[0][0], fits[1][0]):
            row["status"] = "same_layout"
            continue
        variants = [[block[fit[0] == side] for side in (0, 1)] for fit in fits]
        try:
            signatures = [surface_type(points, original[i]) for i in pair]
            if any([surface_type(points, p) for p in variant] != signatures for variant in variants):
                raise ValueError("Cut-open source surface type changed")
        except ValueError as error:
            row.update(status="source_ineligible", reason=str(error))
            continue
        start_index = len(appended)
        for variant in variants:
            appended.extend((p, quotas[i]) for i, p in zip(pair, variant, strict=True))
        proposals.append((pair, variants, exterior, start_index, row))

    simplified, worker = extend_batch(points, stock_requests, stock_response, appended, directory)
    sources, cuts = [baseline_source.copy() for _ in ARMS], [control.copy() for _ in ARMS]
    coverage = 0
    for pair, variants, exterior, i, row in proposals:
        meshes = (simplified[i:i + 2], simplified[i + 2:i + 4])
        try:
            for patches, output in zip(variants, meshes, strict=True):
                check_pair(points, patches, output, [quotas[j] for j in pair], exterior)
        except ValueError as error:
            row.update(status="simplifier_ineligible", reason=str(error))
            continue
        row["status"] = "accepted"
        coverage += row["source_faces"]
        for arm in range(2):
            for j, src, mesh in zip(pair, variants[arm], meshes[arm], strict=True):
                sources[arm][j], cuts[arm][j] = src, mesh
    result = {"asset": slug, "group": previous["group"], "target_faces": int(quotas.sum()), "source_faces": len(faces),
              "covered_faces": coverage, "pairs": diagnostics, "seconds": time.perf_counter() - start, **worker}
    try:
        for source, cut in zip(sources, cuts, strict=True):
            fixed = [{"source": s, **dict.fromkeys(("locked", "synchronized", "union"), c)}
                     for s, c in zip(source, cut, strict=True)]
            verify_block_states(points, fixed, result["target_faces"], faces)
        atomic = [{k: np.concatenate([v[j] for j in p]) for k, v in (("source", original), ("locked", cuts[0]),
                   ("synchronized", cuts[1]), ("union", control))} for p in all_pairs]
        verify_block_states(points, atomic, result["target_faces"], faces)
    except ValueError as error:
        return {**result, "status": "ineligible", "reason": str(error)}
    hashes = export_appearance_objs(directory, {arm: compact(points, np.concatenate(cut))
                                               for arm, cut in zip(ARMS, cuts, strict=True)})
    return {**result, "status": "eligible", "obj_sha256": hashes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ownership", "seams", "bc11-run", "bc12-run", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    inputs = tools / "base_cut_bc12_geometry_20261203.json"
    baseline = read(inputs)
    previous = {r["asset"]: r for r in read(tools / "base_cut_bc11_geometry_20261203.json")["assets"]}
    assignments = {r["asset"]: r for r in read(args.ownership)["assets"]}
    selected = [r for r in baseline["assets"] if r["status"] == "eligible"]
    if len(selected) != 11:
        raise ValueError("Unexpected BC-12 cohort")
    args.out.mkdir(parents=True, exist_ok=False)
    output = {}
    with ProcessPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(prepare, (previous[r["asset"]], r, assignments[r["asset"]], args)) for r in selected]
        for task in as_completed(jobs):
            row = task.result()
            output[row["asset"]] = row
            print(row["asset"], row["status"], row["covered_faces"], row.get("reason", ""), flush=True)
    receipt = {"status": "complete", "bc12_geometry_sha256": digest(inputs), "script_sha256": digest(Path(__file__)),
               "assets": [output[r["asset"]] for r in selected]}
    (args.out / "geometry_receipt.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                                                    encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

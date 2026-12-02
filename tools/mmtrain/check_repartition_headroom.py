#!/usr/bin/env python3
"""Bound the balanced compact cut for the largest seam in two BC-11 assets."""

import argparse
import json
from pathlib import Path
import time

import numpy as np
import scipy
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix

from preflight_base_cut_seams import digest
from prepare_repartitioned_meshoptimizer import ORIGINAL, check_pair, directed_boundary, dual_edges, simplify, surface_type
from score_endpoint_quota_control import read


def minimum_seam(labels, fixed, edges):
    """Minimize cut edges at exact side sizes, relaxing topology constraints."""
    n, m = len(labels), len(edges)
    constraints = lil_matrix((1 + 2 * m, n + m))
    constraints[0, :n] = 1
    for k, (i, j) in enumerate(edges):
        constraints[2 * k + 1, i], constraints[2 * k + 1, j], constraints[2 * k + 1, n + k] = 1, -1, -1
        constraints[2 * k + 2, j], constraints[2 * k + 2, i], constraints[2 * k + 2, n + k] = 1, -1, -1
    lower, upper = np.zeros(n + m), np.ones(n + m)
    slots = np.flatnonzero(fixed)
    lower[slots] = upper[slots] = labels[slots]
    target = int(labels.sum())
    limits = LinearConstraint(constraints.tocsc(), np.r_[target, np.full(2 * m, -np.inf)],
                              np.r_[target, np.zeros(2 * m)])
    before = time.perf_counter()
    fit = milp(np.r_[np.zeros(n), np.ones(m)], integrality=np.r_[np.ones(n), np.zeros(m)],
               bounds=Bounds(lower, upper), constraints=limits, options={"time_limit": 6.0})
    meta = {"solver_status": int(fit.status), "solver_seconds": time.perf_counter() - before}
    if fit.x is None:
        return None, meta
    chosen = np.rint(fit.x[:n]).astype(np.int64)
    if chosen.sum() != target or np.any(chosen[fixed] != labels[fixed]):
        raise ValueError("Solver assignment violated the exact constraints")
    cut = sum(int(chosen[i] != chosen[j]) for i, j in edges)
    dual = float(fit.mip_dual_bound)
    return chosen, {**meta, "optimized_edges": cut, "lower_bound": dual,
                    "optimality_proven": fit.status == 0 and abs(cut - dual) < 1e-7,
                    "changed_face_indices": np.flatnonzero(chosen != labels).tolist()}


def evaluate(slug, record, assignment, ownership_dir, seam_dir, folder):
    owner_path, seam_path = ownership_dir / f"{slug}.npz", seam_dir / f"{slug}.npz"
    owner_hash, seam_hash = digest(owner_path), digest(seam_path)
    if owner_hash != assignment["ownership_sha256"] or seam_hash != assignment["seams_sha256"]:
        raise ValueError("Source input does not match the frozen ownership")
    with np.load(owner_path, allow_pickle=False) as d:
        owners, quotas, nodes = (d[k] for k in ("owners", "quotas", "nodes"))
    with np.load(seam_path, allow_pickle=False) as d:
        points, faces = (d[k] for k in ("points", "faces"))
    pair = min(record["pairs"], key=lambda p: (-p["objectives"][ORIGINAL]["cut_edges"], p["nodes"]))
    i, j = (int(np.flatnonzero(nodes == node)[0]) for node in pair["nodes"])
    left, right = faces[owners == i], faces[owners == j]
    original = np.concatenate((left, right))
    exterior = set(faces[(owners != i) & (owners != j)].ravel())
    exterior.update(v for e in directed_boundary(original) for v in e)
    fixed = np.isin(original, list(exterior)).any(axis=1)
    labels = np.repeat((0, 1), (len(left), len(right)))
    result = {"asset": slug, "nodes": pair["nodes"], "source_faces": len(original),
              "fixed_faces": int(fixed.sum()), "owner_sha256": owner_hash, "seam_sha256": seam_hash,
              "original_edges": pair["objectives"][ORIGINAL]["cut_edges"],
              "greedy_edges": pair["objectives"]["compact_partition"]["cut_edges"]}
    best, fit = minimum_seam(labels, fixed, dual_edges(original))
    result.update(fit)
    if best is None:
        return {**result, "status": "no_feasible_incumbent"}
    patches = [original[best == side] for side in (0, 1)]
    try:
        if [surface_type(points, p) for p in patches] != [surface_type(points, p) for p in (left, right)]:
            raise ValueError("Cut-open surface type differs")
        folder.mkdir()
        budget = [int(quotas[i]), int(quotas[j])]
        simplified, worker = simplify(points, list(zip(patches, budget, strict=True)), folder)
        check_pair(points, patches, simplified, budget, sorted(exterior & set(original.ravel())))
    except ValueError as error:
        return {**result, "status": "locally_ineligible", "reason": str(error)}
    return {**result, "status": "local_budget_and_topology_pass", "worker": worker}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("ownership", "seams", "geometry", "out"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    args = parser.parse_args()
    ownership, geometry = read(args.ownership), read(args.geometry)
    if ownership["seam_receipt_sha256"] != digest(args.seams) or geometry["status"] != "complete":
        raise ValueError("Expected completed BC-11 geometry and its original source receipts")
    inputs = {a["asset"]: a for a in geometry["assets"]}
    assignments = {a["asset"]: a for a in ownership["assets"]}
    args.out.mkdir(parents=True, exist_ok=False)
    output = []
    for slug in ("rock_09", "Ottoman_01"):
        row = evaluate(slug, inputs[slug], assignments[slug], args.ownership.parent, args.seams.parent, args.out / slug)
        output.append(row)
        print(slug, row["status"], row.get("optimized_edges"), row.get("lower_bound"), flush=True)
    receipt = {"status": "two_pair_geometry_probe", "script_sha256": digest(Path(__file__)),
               "geometry_sha256": digest(args.geometry), "scipy_version": scipy.__version__, "assets": output}
    (args.out / "probe_receipt.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                                                 encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

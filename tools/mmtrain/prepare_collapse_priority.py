#!/usr/bin/env python3
"""Isolate the ranking effect of inherited quadrics under exact patch budgets."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import heapq
import json
from pathlib import Path
import time

import numpy as np

from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, edge_incidence
from prepare_base_cut_controls import audit
from prepare_base_cut_quotas import geometry, lock_owners
from prepare_endpoint_quota_control import EndpointQEM
from prepare_synchronized_seams import verify_block_states
from score_endpoint_quota_control import read

ARMS = ("other_patch_subtracted", "marginal_error")
BASELINE = "endpoint_qem"


def point_owners(faces, owners, point_count):
    incident = [set() for _ in range(point_count)]
    for face, owner in zip(faces, owners, strict=True):
        for vertex in face:
            incident[vertex].add(int(owner))
    return [next(iter(unique)) if len(unique) == 1 else None for unique in incident]


def evaluate_quadric(quadric, point):
    return float(point @ quadric @ point)


class CollapsePriorityQEM(EndpointQEM):
    def __init__(self, points, faces, locks, owners, quotas, policy):
        self.policy = policy
        self.source_owner = point_owners(faces, owners, len(points))
        self.pinned_costs = defaultdict(dict)
        super().__init__(points, faces, locks, owners, quotas, True)

    def push(self, u, v):
        self.locked.update(self.seam_locked)
        self.boundary_targets.update(self.seam_locked)
        u, v = sorted((int(u), int(v)))
        if not self.inc[u] or not self.inc[v] or (u in self.locked and v in self.locked):
            return
        if v in self.locked:
            u, v = v, u
        if u in self.locked and u not in self.boundary_targets:
            return
        if self.policy == "other_patch_subtracted" and u not in self.seam_locked:
            return super().push(u, v)

        keep, remove = np.r_[self.p[u], 1.0], np.r_[self.p[v], 1.0]
        if self.policy == "other_patch_subtracted":
            owner = self.source_owner[v]
            previous = self.pinned_costs.get(u, {})
            foreign = sum(error for src, error in previous.items() if src != owner)
            cost = evaluate_quadric(self.q[u] + self.q[v], keep) - foreign
            self.enqueue(u, v, 0, keep, max(0.0, cost))
        else:
            # One endpoint stays at its current position, so its own energy cancels.
            keep_cost = evaluate_quadric(self.q[v], keep) - evaluate_quadric(self.q[v], remove)
            self.enqueue(u, v, 0, keep, keep_cost)
            if u not in self.locked:
                remove_cost = evaluate_quadric(self.q[u], remove) - evaluate_quadric(self.q[u], keep)
                self.enqueue(u, v, 1, remove, remove_cost)

    def enqueue(self, u, v, index, target, cost):
        versions = (int(self.versions[u]), int(self.versions[v]))
        heapq.heappush(self.heap, (cost, u, v, *versions, index, tuple(target[:3])))

    def accept(self, keep, remove):
        owner = self.pending[2]
        if owner != self.source_owner[remove]:
            raise ValueError("A removed vertex's live patch differs from its source owner")
        if self.policy == "other_patch_subtracted" and keep in self.seam_locked:
            target = np.r_[self.p[keep], 1.0]
            history = self.pinned_costs[keep]
            history[owner] = history.get(owner, 0.0) + evaluate_quadric(self.q[remove], target)
        super().accept(keep, remove)


def replay_costs(initial_quadrics, points, owner, pins, actions, policy):
    """Recompute accepted priorities without the solver's cached owner costs."""
    q = initial_quadrics.copy()
    position = np.c_[points, np.ones(len(points))]
    history = defaultdict(dict)
    max_error = max_cancellation_error = 0.0
    foreign_ratios = []
    pin_absorptions = negative_priorities = 0
    for step in actions:
        u, v = step["keep"], step["remove"]
        target = np.r_[step["target"], 1.0]
        merged = q[u] + q[v]
        absolute = evaluate_quadric(merged, target)
        cost = absolute
        if policy == "marginal_error":
            cost -= evaluate_quadric(q[u], position[u]) + evaluate_quadric(q[v], position[v])
        if u in pins:
            pin_absorptions += 1
            local_delta = evaluate_quadric(q[v], target) - evaluate_quadric(q[v], position[v])
            full_delta = absolute - evaluate_quadric(q[u], position[u]) - evaluate_quadric(q[v], position[v])
            max_cancellation_error = max(max_cancellation_error, abs(local_delta - full_delta))
            by_owner = history[u]
            old_foreign = sum(evaluate_quadric(matrix, target)
                              for patch, matrix in by_owner.items() if patch != owner[v])
            if old_foreign > 1e-12:
                foreign_ratios.append(old_foreign / max(absolute, 1e-16))
            if policy == "other_patch_subtracted":
                cost -= old_foreign
            by_owner[owner[v]] = by_owner.get(owner[v], np.zeros((4, 4))) + q[v]
        if policy != "marginal_error":
            cost = max(0.0, cost)
        negative_priorities += step["qem"] < 0.0
        max_error = max(max_error, abs(cost - step["qem"]))
        position[u], q[u], q[v] = target, merged, 0.0
    if max(max_error, max_cancellation_error) > 1e-12:
        raise ValueError("Accepted queue costs disagree with direct algebraic replay")
    return {"pin_absorptions": pin_absorptions, "foreign_prior_error": len(foreign_ratios),
            "median_foreign_fraction": float(np.median(foreign_ratios)) if foreign_ratios else None,
            "negative_priorities": negative_priorities, "max_priority_error": max_error,
            "max_pinned_cancellation_error": max_cancellation_error}


def prepare(job):
    prior, assignment, owner_root, seam_root, out = job
    slug = prior["asset"]
    owner_path = owner_root / f"{slug}.npz"
    seam_path = seam_root / f"{slug}.npz"
    if digest(owner_path) != assignment["ownership_sha256"] or digest(seam_path) != assignment["seams_sha256"]:
        raise ValueError(f"Frozen ownership or source changed: {slug}")
    with np.load(owner_path, allow_pickle=False) as data:
        owners, quotas = (data[k] for k in ("owners", "quotas"))
    with np.load(seam_path, allow_pickle=False) as data:
        points, faces, locks, seams = (data[k] for k in ("points", "faces", "locked", "seams"))
    target = int(quotas.sum())
    if quotas.tolist() != prior["node_quotas"] or target != prior["target_faces"]:
        raise ValueError("BC-3 quotas changed")
    membership = lock_owners(faces, owners, locks)
    original_topology = audit(points, faces)
    vertex_owner = point_owners(faces, owners, len(points))
    record = {"asset": slug, "group": prior["group"], "target_faces": target,
              "source_faces": len(faces), "node_quotas": quotas.tolist(), "arms": {}}
    saved, outputs = {}, {}
    for arm in (BASELINE, *ARMS):
        start = time.perf_counter()
        model = (EndpointQEM(points, faces, locks, owners, quotas, True) if arm == BASELINE
                 else CollapsePriorityQEM(points, faces, locks, owners, quotas, arm))
        initial = model.q.copy()
        count = model.advance(target)
        for_trace = time.perf_counter() - start
        kept, labels = model.f[model.alive], owners[model.alive]
        node_counts = np.bincount(labels, minlength=len(quotas))
        detail = {"face_count": count, "node_faces": node_counts.tolist(), "solver_seconds": for_trace,
                  "accepted": len(model.actions), "rejected": model.rejected,
                  **replay_costs(initial, points, vertex_owner, set(locks), model.actions, arm)}
        record["arms"][arm] = detail
        if count != target or not np.array_equal(node_counts, quotas):
            detail.update(status="ineligible", reason="Exact per-node quota unavailable")
            continue
        try:
            mesh = geometry(model)
            incidence = edge_incidence(kept)
            if (audit(*mesh) != original_topology or not model.check_seams()
                    or not np.array_equal(points[locks], model.p[locks])
                    or lock_owners(kept, labels, locks) != membership
                    or any(len(incidence.get(tuple(edge), ())) != 2 for edge in seams)):
                raise ValueError("Protected interface or assembled mesh invalid")
            if not set(map(tuple, mesh[0])) <= set(map(tuple, points)):
                raise ValueError("Output moved off the original endpoint slots")
        except ValueError as error:
            detail.update(status="ineligible", reason=str(error))
            continue
        outputs[arm], saved[arm] = mesh, (kept, labels)
        detail["status"] = "eligible"
    if BASELINE not in outputs:
        raise ValueError(f"BC-3 endpoint baseline did not replay: {slug}")
    hashes = export_appearance_objs(out / slug, outputs)
    for filename, old_hash in prior["obj_sha256"].items():
        if hashes[filename] != old_hash:
            raise ValueError(f"BC-3 replay differs: {slug}/{filename}")
    record["obj_sha256"] = hashes
    if len(outputs) != 3:
        return {**record, "status": "ineligible", "reason": "Unmatched or inadmissible geometry in one or more arms"}
    try:
        layouts = {"locked": ARMS[0], "synchronized": ARMS[1], "union": BASELINE}
        blocks = [{"source": faces[owners == j],
                   **{slot: saved[arm][0][saved[arm][1] == j] for slot, arm in layouts.items()}}
                  for j in range(len(quotas))]
        verify_block_states(points, blocks, target, faces)
    except ValueError as error:
        return {**record, "status": "ineligible", "reason": str(error)}
    return {**record, "status": "eligible"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ownership", required=True, type=Path)
    parser.add_argument("--seams", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    bc3 = tools / "base_cut_bc3_geometry_20261202.json"
    bc7 = tools / "base_cut_bc7_geometry_20261203.json"
    baseline, compatible, ownership = map(read, (bc3, bc7, args.ownership))
    if (baseline["bc2_ownership_sha256"] != digest(args.ownership)
            or ownership["seam_receipt_sha256"] != digest(args.seams)):
        raise ValueError("BC-3 source receipts do not match")
    assignments = {r["asset"]: r for r in ownership["assets"]}
    allowed = {r["asset"] for r in compatible["assets"] if r["status"] == "eligible"}
    inputs = [r for r in baseline["assets"] if r["asset"] in allowed and r["status"] == "eligible"]
    if len(inputs) != 12 or {r["asset"] for r in inputs} != allowed:
        raise ValueError("Expected the 12 paired development assets")
    args.out.mkdir(parents=True, exist_ok=False)
    jobs = [(r, assignments[r["asset"]], args.ownership.parent, args.seams.parent, args.out) for r in inputs]
    results = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        for row in pool.map(prepare, jobs):
            result = {arm: r["status"] for arm, r in row["arms"].items()}
            print(row["asset"], row["status"], row.get("reason", result), flush=True)
            results.append(row)
    receipt = {"status": "complete", "bc3_geometry_sha256": digest(bc3),
               "bc7_geometry_sha256": digest(bc7), "script_sha256": digest(Path(__file__)), "assets": results}
    (args.out / "geometry_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n",
                                                    encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

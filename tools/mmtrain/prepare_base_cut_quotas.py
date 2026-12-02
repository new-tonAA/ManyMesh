#!/usr/bin/env python3
"""Replay the seam-locked QEM control with and without archived node quotas."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import time

import numpy as np

from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, edge_incidence
from prepare_base_cut_controls import audit
from audit_obj_contract_floor import audit_partition
from seam_contract_qem_control import SeamContractQEM


class OwnedQEM(SeamContractQEM):
    """Track source-slot owners and impose an optional per-owner face floor."""

    def __init__(self, points, faces, locks, owners, quotas, enforce_quota):
        self.owners = owners
        self.counts = np.bincount(owners, minlength=len(quotas))
        self.floor = quotas if enforce_quota else np.zeros_like(quotas)
        self.pending = None
        super().__init__(points, faces, locks)

    def legal(self, u, v, target):
        shared = self.inc[u] & self.inc[v]
        if len(shared) != 2:
            return False
        owner = self.owners[next(iter(shared))]
        if self.counts[owner] - 2 < self.floor[owner]:
            return False
        if not super().legal(u, v, target):
            return False
        # A movable vertex belongs to a single source node. Any cross-owner
        # collapse changes the comparison and invalidates ownership tracing.
        if any(self.owners[face] != owner for face in self.inc[v]):
            raise ValueError("A legal collapse would touch multiple source nodes")
        self.pending = (u, v, owner)
        return True

    def accept(self, keep, remove):
        u, v, owner = self.pending
        if (u, v) != (keep, remove):
            raise ValueError("Accepted collapse differs from its quota check")
        self.counts[owner] -= 2
        self.pending = None


def geometry(model):
    faces = model.f[model.alive]
    used, inverse = np.unique(faces, return_inverse=True)
    return model.p[used].astype(np.float32).astype(np.float64), inverse.reshape(-1, 3)


def audit_patch(points, faces):
    """Treat separate vertex fans as separate corners in a cut-open patch."""
    if not len(faces):
        raise ValueError("Empty node patch")
    edges = edge_incidence(faces)
    # Corners join only through an edge that remains inside the node. Contacts
    # at an isolated vertex remain geometrically pinned in the assembled mesh.
    ids = {(i, int(v)): 3 * i + j for i, face in enumerate(faces)
           for j, v in enumerate(face)}
    parent = list(range(faces.size))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    boundary = set()
    for (u, v), uses in edges.items():
        if len(uses) == 1:
            _, forward = uses[0]
            a, b = (u, v) if forward else (v, u)
            boundary.add((tuple(points[a]), tuple(points[b])))
        else:
            (front, _), (back, _) = uses
            for vertex in (u, v):
                parent[root(ids[(front, vertex)])] = root(ids[(back, vertex)])
    split = np.asarray([root(i) for i in range(faces.size)]).reshape(-1, 3)
    partition = audit_partition([("neutral", face) for face in split.tolist()], False)
    if not partition["complete"]:
        raise ValueError("Duplicate or invalid topology in cut-open node")
    return boundary, sorted((row["chi"], row["boundary_edges"]) for row in partition["components"])


def audit_nodes(points, faces, owners, node_count):
    return [audit_patch(points, faces[owners == node]) for node in range(node_count)]


def lock_owners(faces, owners, locks):
    incidence = {int(v): set() for v in locks}
    for face, owner in zip(faces, owners, strict=True):
        for vertex in face:
            if vertex in incidence:
                incidence[vertex].add(int(owner))
    return incidence


def run(item):
    ownership, seams, legacy, out, row = item
    slug = row["asset"]
    result = {"asset": slug, "group": row["group"]}
    if row["status"] != "mapped":
        return {**result, "status": "ownership_ineligible", "reason": row["reason"]}
    path = ownership / f"{slug}.npz"
    seam_path = seams / f"{slug}.npz"
    if digest(path) != row["ownership_sha256"] or digest(seam_path) != row["seams_sha256"]:
        raise ValueError(f"Changed input sidecar: {slug}")
    with np.load(path, allow_pickle=False) as data:
        owners, quotas, nodes = (data[key] for key in ("owners", "quotas", "nodes"))
    with np.load(seam_path, allow_pickle=False) as data:
        points, faces, locks, source_seams = (data[key] for key in ("points", "faces", "locked", "seams"))
    target = int(quotas.sum())
    if (target != legacy["target_faces"] or len(owners) != len(faces)
            or np.any(owners < 0) or np.any(owners >= len(nodes))):
        raise ValueError(f"Inconsistent owners or target: {slug}")
    result.update(node_ids=nodes.tolist(), node_quotas=quotas.tolist(), target_faces=target)
    try:
        source_audit = audit(points, faces)
        node_source_audit = audit_nodes(points, faces, owners, len(nodes))
        source_lock_owners = lock_owners(faces, owners, locks)
    except ValueError as error:
        return {**result, "status": "source_node_ineligible", "reason": str(error)}
    folder = out / slug
    folder.mkdir()
    info = {}
    result["arms"] = info
    for arm, quota in (("locked_qem", False), ("quota_qem", True)):
        started = time.perf_counter()
        try:
            solver = OwnedQEM(points, faces, locks, owners, quotas, quota)
            total = solver.advance(target)
            counts = np.bincount(owners[solver.alive], minlength=len(nodes))
            record = {"faces": total, "node_faces": counts.tolist(),
                      "seconds_in_solver": time.perf_counter() - started,
                      "accepted_collapses": len(solver.actions), "rejected_candidates": solver.rejected}
            info[arm] = record
            if not np.array_equal(counts, solver.counts) or total != int(counts.sum()):
                raise ValueError("Quota counters disagree with surviving triangles")
            if total != target or (quota and not np.array_equal(counts, quotas)):
                raise ValueError("Exact face quota unavailable")
            mesh = geometry(solver)
            if audit(*mesh) != source_audit:
                raise ValueError("Global component or boundary signature changed")
            current_faces = solver.f[solver.alive]
            current_owners = owners[solver.alive]
            edges = edge_incidence(current_faces)
            if (not np.array_equal(solver.p[locks], points[locks]) or not solver.check_seams()
                    or any(len(edges.get(tuple(edge), ())) != 2 for edge in source_seams)
                    or lock_owners(current_faces, current_owners, locks) != source_lock_owners):
                raise ValueError("A protected source seam changed")
            quantized = solver.p.astype(np.float32).astype(np.float64)
            if audit_nodes(quantized, current_faces, current_owners, len(nodes)) != node_source_audit:
                raise ValueError("A node boundary or component signature changed")
            hashes = export_appearance_objs(folder, {arm: mesh})
            record["obj_sha256"] = hashes[f"{arm}.obj"]
            record["material_sha256"] = hashes["neutral.mtl"]
            if not quota and record["obj_sha256"] != legacy["obj_sha256"]["locked_qem.obj"]:
                raise ValueError("Global control does not replay the BC-1 exported geometry")
            record["status"] = "eligible"
        except ValueError as error:
            info.setdefault(arm, {}).update(status="ineligible", reason=str(error))
    status = "eligible" if all(record["status"] == "eligible" for record in info.values()) else "ineligible"
    return {**result, "status": status}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ownership", required=True, type=Path)
    parser.add_argument("--seams", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--jobs", type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    bc1 = ROOT / "tools/mmtrain/base_cut_bc1_geometry_20261202.json"
    original = json.loads(bc1.read_text(encoding="utf-8"))
    data = json.loads(args.ownership.read_text(encoding="utf-8"))
    legacy = {row["asset"]: row for row in original["assets"]}
    if data["seam_receipt_sha256"] != digest(args.seams):
        raise ValueError("Ownership and seam receipts do not match")
    if len(data["assets"]) != 21 or {row["asset"] for row in data["assets"]} != set(legacy):
        raise ValueError("Expected all 21 frozen development assets")
    args.out.mkdir(parents=True, exist_ok=False)
    items = [(args.ownership.parent, args.seams.parent, legacy[row["asset"]], args.out, row)
             for row in data["assets"]]
    rows = {}
    with ProcessPoolExecutor(max_workers=args.jobs) as pool, (
            args.out / "progress.jsonl").open("x", encoding="utf-8") as progress:
        futures = [pool.submit(run, item) for item in items]
        for task in as_completed(futures):
            row = task.result()
            rows[row["asset"]] = row
            progress.write(json.dumps(row) + "\n")
            progress.flush()
            counts = {arm: (data.get("faces"), data["status"], data.get("reason"))
                      for arm, data in row.get("arms", {}).items()}
            print(row["asset"], row["status"], row.get("reason", ""), counts, flush=True)
    report = {"status": "complete", "ownership_receipt_sha256": digest(args.ownership),
              "bc1_geometry_receipt_sha256": digest(bc1), "script_sha256": digest(Path(__file__)),
              "assets": [rows[entry["asset"]] for entry in data["assets"]]}
    receipt = args.out / "geometry_receipt.json"
    temporary = receipt.with_suffix(".partial")
    temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    temporary.rename(receipt)


if __name__ == "__main__":
    main()

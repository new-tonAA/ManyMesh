#!/usr/bin/env python3
"""Prepare endpoint-only QEM under the exact, audited BC-2 node quotas."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import time

import numpy as np

from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, edge_incidence
from prepare_base_cut_controls import audit
from prepare_base_cut_quotas import OwnedQEM, audit_nodes, geometry, lock_owners


class EndpointQEM(OwnedQEM):
    def legal(self, u, v, target):
        if not (np.array_equal(target, self.p[u]) or np.array_equal(target, self.p[v])):
            return False
        return super().legal(u, v, target)


def prepare(item):
    row, assignment, owner_root, lock_root, output = item
    slug = row["asset"]
    result = {"asset": slug, "group": row["group"], "target_faces": row["target_faces"]}
    seam_path, map_path = lock_root / f"{slug}.npz", owner_root / f"{slug}.npz"
    if (digest(seam_path) != assignment["seams_sha256"]
            or digest(map_path) != assignment["ownership_sha256"]):
        raise ValueError(f"Changed input: {slug}")
    with np.load(seam_path, allow_pickle=False) as data:
        points, faces, locks, seams = (data[key] for key in ("points", "faces", "locked", "seams"))
    with np.load(map_path, allow_pickle=False) as data:
        owners, quotas = data["owners"], data["quotas"]
    if quotas.tolist() != row["node_quotas"] or quotas.sum() != row["target_faces"]:
        raise ValueError(f"Inconsistent BC-2 budgets: {slug}")
    started = time.perf_counter()
    model = EndpointQEM(points, faces, locks, owners, quotas, True)
    target = int(quotas.sum())
    count = model.advance(target)
    kept = model.f[model.alive]
    labels = owners[model.alive]
    counts = np.bincount(labels, minlength=len(quotas))
    result.update(face_count=count, node_faces=counts.tolist(), node_quotas=quotas.tolist(),
                  seconds_in_solver=time.perf_counter() - started,
                  accepted_collapses=len(model.actions), rejected_candidates=model.rejected)
    if count != target or not np.array_equal(counts, quotas):
        return {**result, "status": "ineligible", "reason": "Exact face quota unavailable"}
    mesh = geometry(model)
    try:
        incidence = edge_incidence(kept)
        if audit(*mesh) != audit(points, faces):
            raise ValueError("Source topology or physical border changed")
        if not {tuple(p) for p in mesh[0]} <= {tuple(p) for p in points}:
            raise ValueError("An endpoint moved away from every source coordinate")
        if (not np.array_equal(model.p[locks], points[locks]) or not model.check_seams()
                or lock_owners(kept, labels, locks) != lock_owners(faces, owners, locks)
                or any(len(incidence.get(tuple(edge), ())) != 2 for edge in seams)):
            raise ValueError("A protected interface changed")
        if audit_nodes(model.p, kept, labels, len(quotas)) != audit_nodes(points, faces, owners, len(quotas)):
            raise ValueError("A node patch boundary or component signature changed")
    except ValueError as error:
        return {**result, "status": "ineligible", "reason": str(error)}
    result["obj_sha256"] = export_appearance_objs(output / slug, {"endpoint_qem": mesh})
    return {**result, "status": "eligible"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ownership", required=True, type=Path)
    parser.add_argument("--seams", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    bc2 = ROOT / "tools/mmtrain/base_cut_bc2_geometry_20261202.json"
    receipt = json.loads(bc2.read_text(encoding="utf-8"))
    if receipt["ownership_receipt_sha256"] != digest(args.ownership):
        raise ValueError("BC-2 ownership hash changed")
    data = json.loads(args.ownership.read_text(encoding="utf-8"))
    if data["seam_receipt_sha256"] != digest(args.seams):
        raise ValueError("BC-1 seam receipt hash changed")
    assignments = {row["asset"]: row for row in data["assets"]}
    cohort = [row for row in receipt["assets"] if row["status"] == "eligible"]
    if len(cohort) != 16 or sum(len(r["node_quotas"]) for r in cohort) != 683:
        raise ValueError("Unexpected frozen BC-3 cohort")
    args.out.mkdir(parents=True, exist_ok=False)
    items = [(row, assignments[row["asset"]], args.ownership.parent, args.seams.parent, args.out)
             for row in cohort]
    rows = {}
    with ProcessPoolExecutor(max_workers=2) as pool, (
            args.out / "progress.jsonl").open("x", encoding="utf-8") as progress:
        futures = [pool.submit(prepare, item) for item in items]
        for task in as_completed(futures):
            row = task.result()
            rows[row["asset"]] = row
            progress.write(json.dumps(row) + "\n")
            progress.flush()
            print(row["asset"], row["status"], row["face_count"], row.get("reason", ""), flush=True)
    report = {"status": "complete", "bc2_geometry_sha256": digest(bc2),
              "bc2_ownership_sha256": digest(args.ownership),
              "script_sha256": digest(Path(__file__)),
              "assets": [rows[r["asset"]] for r in cohort]}
    temp = args.out / "geometry_receipt.partial"
    temp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    temp.rename(args.out / "geometry_receipt.json")


if __name__ == "__main__":
    main()

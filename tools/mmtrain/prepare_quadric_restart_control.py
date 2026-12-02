#!/usr/bin/env python3
"""Fork the BC-3 solver at half its collapses and reset one branch's quadrics."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import deepcopy
import json
from pathlib import Path
import resource
import time

import numpy as np

from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, edge_incidence
from prepare_base_cut_controls import audit
from prepare_base_cut_quotas import audit_nodes, geometry, lock_owners
from prepare_endpoint_quota_control import EndpointQEM


def reset_quadrics(model):
    current = np.zeros_like(model.q)
    for face in model.f[model.alive]:
        a, b, c = model.p[face]
        n = np.cross(b - a, c - a)
        length = np.linalg.norm(n)
        if length <= 1e-15:
            raise ValueError("Invalid triangle at the midpoint checkpoint")
        n /= length
        plane = np.r_[n, -np.dot(n, a)]
        current[face] += np.outer(plane, plane) * (length * 0.5)
    denominator = float(np.linalg.norm(model.q))
    relative_change = float(np.linalg.norm(current - model.q)) / denominator
    model.q = current
    return relative_change


def reseed(model):
    model.heap.clear()
    for u, v in sorted(edge_incidence(model.f[model.alive])):
        model.push(u, v)


def check(model, points, faces, owners, quotas, locks, seams, source_audit, patch_audits):
    kept = model.f[model.alive]
    labels = owners[model.alive]
    counts = np.bincount(labels, minlength=len(quotas))
    if not np.array_equal(counts, model.counts) or not np.array_equal(counts, quotas):
        raise ValueError("Exact node quotas unavailable")
    mesh = geometry(model)
    if audit(*mesh) != source_audit:
        raise ValueError("Assembled topology or boundary changed")
    if not {tuple(p) for p in mesh[0]} <= {tuple(p) for p in points}:
        raise ValueError("Non-source endpoint coordinates")
    edges = edge_incidence(kept)
    if (not np.array_equal(model.p[locks], points[locks]) or not model.check_seams()
            or lock_owners(kept, labels, locks) != lock_owners(faces, owners, locks)
            or any(len(edges.get(tuple(edge), ())) != 2 for edge in seams)):
        raise ValueError("Protected seam incidence changed")
    if audit_nodes(model.p, kept, labels, len(quotas)) != patch_audits:
        raise ValueError("Cut-open node topology or directed boundary changed")
    return mesh


def prepare(item):
    baseline, assignment, ownership_dir, seam_dir, out = item
    slug = baseline["asset"]
    ownership = ownership_dir / f"{slug}.npz"
    seam = seam_dir / f"{slug}.npz"
    if (digest(ownership) != assignment["ownership_sha256"]
            or digest(seam) != assignment["seams_sha256"]):
        raise ValueError(f"Changed source inputs: {slug}")
    with np.load(ownership, allow_pickle=False) as data:
        owners, quotas = data["owners"], data["quotas"]
    with np.load(seam, allow_pickle=False) as data:
        points, faces, locks, seams = (data[k] for k in ("points", "faces", "locked", "seams"))
    target = baseline["target_faces"]
    if quotas.tolist() != baseline["node_quotas"] or target != int(quotas.sum()):
        raise ValueError(f"Changed endpoint quotas: {slug}")
    source_audit, patch_audits = audit(points, faces), audit_nodes(points, faces, owners, len(quotas))
    checkpoint = len(faces) - 2 * ((len(faces) - target) // 4)
    started = time.perf_counter()
    retained = EndpointQEM(points, faces, locks, owners, quotas, True)
    actual = retained.advance(checkpoint)
    row = {"asset": slug, "group": baseline["group"], "target_faces": target,
           "node_quotas": quotas.tolist(), "checkpoint_faces": actual,
           "checkpoint_seconds": time.perf_counter() - started, "arms": {}}
    if actual != checkpoint:
        return {**row, "status": "ineligible", "reason": "Checkpoint face count unavailable"}
    retained.heap.clear()
    restarted = deepcopy(retained)
    row["branch_copy_seconds"] = time.perf_counter() - started - row["checkpoint_seconds"]
    folder = out / slug
    for arm, model in (("retained_qem", retained), ("restarted_qem", restarted)):
        started = time.perf_counter()
        arm_row = {}
        row["arms"][arm] = arm_row
        try:
            if arm == "restarted_qem":
                arm_row["relative_quadric_change"] = reset_quadrics(model)
            reseed(model)
            actual = model.advance(target)
            arm_row.update(face_count=actual, node_faces=model.counts.tolist(),
                           continuation_seconds=time.perf_counter() - started,
                           accepted_collapses=len(model.actions), rejected_candidates=model.rejected)
            mesh = check(model, points, faces, owners, quotas, locks, seams, source_audit, patch_audits)
            filename = "endpoint_qem" if arm == "retained_qem" else arm
            hashes = export_appearance_objs(folder, {filename: mesh})
            if arm == "retained_qem" and hashes != baseline["obj_sha256"]:
                raise ValueError("Retained branch fails byte-for-byte replay of BC-3")
            arm_row.update(status="eligible", obj_sha256=hashes)
        except ValueError as error:
            arm_row.update(status="ineligible", reason=str(error))
    row["worker_peak_rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    row["status"] = ("eligible" if all(a["status"] == "eligible" for a in row["arms"].values())
                     else "ineligible")
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ownership", required=True, type=Path)
    parser.add_argument("--seams", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    endpoint = ROOT / "tools/mmtrain/base_cut_bc3_geometry_20261202.json"
    bc3 = json.loads(endpoint.read_text(encoding="utf-8"))
    cohort = bc3["assets"]
    assignment = json.loads(args.ownership.read_text(encoding="utf-8"))
    if (bc3["status"] != "complete" or len(cohort) != 16
            or any(r["status"] != "eligible" for r in cohort)
            or bc3["bc2_ownership_sha256"] != digest(args.ownership)
            or assignment["seam_receipt_sha256"] != digest(args.seams)):
        raise ValueError("Expected the archived endpoint study inputs")
    ownership = {a["asset"]: a for a in assignment["assets"]}
    args.out.mkdir(parents=True, exist_ok=False)
    items = [(row, ownership[row["asset"]], args.ownership.parent, args.seams.parent, args.out)
             for row in cohort]
    rows = {}
    with ProcessPoolExecutor(max_workers=2) as pool, (
            args.out / "progress.jsonl").open("x", encoding="utf-8") as progress:
        for future in as_completed([pool.submit(prepare, item) for item in items]):
            row = future.result()
            rows[row["asset"]] = row
            progress.write(json.dumps(row, allow_nan=False) + "\n")
            progress.flush()
            print(row["asset"], row["status"], [a.get("reason") for a in row["arms"].values()],
                  flush=True)
    result = {"status": "complete", "bc3_geometry_sha256": digest(endpoint),
              "ownership_sha256": digest(args.ownership), "script_sha256": digest(Path(__file__)),
              "assets": [rows[r["asset"]] for r in cohort]}
    partial = args.out / "geometry_receipt.partial"
    partial.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    partial.rename(args.out / "geometry_receipt.json")


if __name__ == "__main__":
    main()

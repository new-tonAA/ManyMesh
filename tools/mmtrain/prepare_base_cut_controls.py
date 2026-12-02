#!/usr/bin/env python3
"""Prepare and audit the paired QEM controls for BC-1."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
import time

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mmgeo"))
from audit_obj_contract_floor import audit_partition
from fixed_boundary_qem_control import FixedBoundaryQEM
from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import digest, edge_incidence, welded
from seam_contract_qem_control import SeamContractQEM


def audit(points, faces):
    points, faces = welded(points.astype(np.float32).astype(np.float64), faces)
    if len(faces) == 0:
        raise ValueError("Empty mesh")
    triangles = points[faces]
    if np.any(np.all(np.cross(triangles[:, 1] - triangles[:, 0],
                              triangles[:, 2] - triangles[:, 0]) == 0, axis=1)):
        raise ValueError("Degenerate triangle")
    edges = edge_incidence(faces)
    boundary = set()
    for (u, v), incident in edges.items():
        if len(incident) == 1:
            a, b = (u, v) if incident[0][1] else (v, u)
            boundary.add((tuple(points[a]), tuple(points[b])))
    partition = audit_partition([("neutral", tuple(face)) for face in faces.tolist()], False)
    if not partition["complete"]:
        raise ValueError("Duplicate, degenerate or nonmanifold component")
    signature = sorted((row["chi"], row["boundary_edges"]) for row in partition["components"])
    return boundary, signature


def prepare(item):
    preflight_root, output, row = item
    slug = row["asset"]
    result = {"asset": slug, "group": row["group"], "target_faces": row.get("target_faces"),
              "arms": {}}
    if row["status"] != "mapped":
        return {**result, "status": "unmapped", "reason": row["reason"]}
    path = preflight_root / f"{slug}.npz"
    if digest(path) != row["input_npz_sha256"]:
        raise ValueError(f"Input NPZ hash changed for {slug}")
    with np.load(path, allow_pickle=False) as source:
        points, faces, locked, seams = (source[key] for key in ("points", "faces", "locked", "seams"))
    try:
        source_audit = audit(points, faces)
    except ValueError as error:
        return {**result, "status": "source_ineligible", "reason": str(error)}
    target = row["target_faces"]
    eligible = {}
    for name, solver in (("global_qem", lambda: FixedBoundaryQEM(points, faces)),
                         ("locked_qem", lambda: SeamContractQEM(points, faces, locked))):
        started = time.perf_counter()
        model = solver()
        count = model.advance(target)
        elapsed = time.perf_counter() - started
        kept_faces = model.f[model.alive]
        used, inverse = np.unique(kept_faces, return_inverse=True)
        geometry = (model.p[used].astype(np.float32).astype(np.float64), inverse.reshape(-1, 3))
        arm = {"faces": count, "seconds": elapsed, "accepted_collapses": len(model.actions),
               "rejected_candidates": model.rejected}
        result["arms"][name] = arm
        try:
            if count != target:
                raise ValueError("Exact face target unavailable")
            if audit(*geometry) != source_audit:
                raise ValueError("Source boundary or component topology changed")
            if name == "locked_qem":
                retained = edge_incidence(kept_faces)
                if (not np.array_equal(model.p[locked], points[locked])
                        or not set(locked.tolist()).issubset(used.tolist())
                        or any(len(retained.get(tuple(edge), ())) != 2 for edge in seams)
                        or not model.check_seams()):
                    raise ValueError("Locked seam moved or lost connectivity")
            eligible[name] = geometry
            arm["eligible"] = True
        except ValueError as error:
            arm.update(eligible=False, reason=str(error))
    if len(eligible) != 2:
        return {**result, "status": "ineligible"}
    result["obj_sha256"] = export_appearance_objs(output / slug, eligible)
    return {**result, "status": "eligible"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--jobs", type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    preflight = json.loads(args.preflight.read_text(encoding="utf-8"))
    if len(preflight["assets"]) != 21:
        raise ValueError("Expected 21 development assets")
    args.out.mkdir(parents=True, exist_ok=False)
    result = {"status": "running", "preflight_sha256": digest(args.preflight),
              "script_sha256": digest(Path(__file__)),
              "solver_sha256": {name: digest(Path(sys.path[0]) / name)
                                for name in ("progressive_geometry_baseline.py",
                                             "fixed_boundary_qem_control.py",
                                             "seam_contract_qem_control.py")},
              "assets": []}
    items = [(args.preflight.parent, args.out, row) for row in preflight["assets"]]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool, (
            args.out / "progress.jsonl").open("x", encoding="utf-8") as progress:
        for row in pool.map(prepare, items):
            result["assets"].append(row)
            print(row["asset"], row["status"], row.get("reason", ""), row["arms"], flush=True)
            progress.write(json.dumps(row) + "\n")
            progress.flush()
    result["status"] = "complete"
    (args.out / "geometry_receipt.json").write_text(json.dumps(result, indent=2) + "\n",
                                                   encoding="utf-8")


if __name__ == "__main__":
    main()

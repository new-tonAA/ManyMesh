#!/usr/bin/env python3
"""Audit accepted training-line-search meshes without reading held-out images."""

import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmgeo"))
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_PREFLIGHT_FROZEN_V3.json"
DATA = ROOT / "out/fsr1-multicut-secant-optimizer-20261128-frozen-preflight-v3"
OUT = ROOT / "out/fsr1-multicut-secant-optimizer-20261128-image-probes/optimizer-v4"
SOURCE = ROOT / "out/stream-rate-distortion-preflight-20261127/84736/source.obj"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_CANDIDATE_AUDIT_FINAL.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def obj_data(path):
    positions, faces = [], []
    with Path(path).open(encoding="utf-8") as stream:
        for line in stream:
            fields = line.split()
            if fields and fields[0] == "v":
                positions.append([float(v) for v in fields[1:4]])
            elif fields and fields[0] == "f":
                face = [int(v.split("/", 1)[0]) - 1 for v in fields[1:]]
                if len(face) != 3:
                    raise ValueError(f"non-triangle in {path}")
                faces.append(face)
    return np.asarray(positions, np.float64), np.asarray(faces, np.int64)


def normal_ratio(base, moved, faces):
    def normals(points):
        tri = points[faces]
        return np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    a, b = normals(base), normals(moved)
    denom = np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1)
    return float(np.min(np.einsum("ij,ij->i", a, b) / np.maximum(denom, 1e-30)))


def main():
    from audit_target_budget_visibility import load_obj
    from bench_upstream_clusterlod import compact
    from preflight_appearance_meshes import audit, boundary
    from score_mmgeo_obj_diagnostic_controls import normalize, source_frame

    if RECEIPT.exists():
        raise FileExistsError(RECEIPT)
    preflight = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    source_points, source_faces = load_obj(SOURCE)
    center, radius = source_frame(source_points)
    source = normalize(source_points, center, radius)
    compact_source, compact_faces = compact(source, source_faces)
    source_boundary = boundary(compact_source, compact_faces)
    archive = np.load(DATA / "frozen_geometry_and_directions.npz", allow_pickle=False)
    union_initial = archive["union_positions"].astype(np.float64)
    union_locked = np.load(DATA / "mm_locked.npy", allow_pickle=False).astype(bool)
    union_candidate = np.zeros_like(union_initial)
    union_assigned = np.zeros(len(union_initial), dtype=bool)
    accepted = [
        ("mmlg_0.25", "mmlg_0.25_m0.25.obj", archive["union_positions"],
         archive["mm_cut_0_union_ids"], archive["mm_cut_0_faces"], archive["mm_cut_0_locked"]),
        ("mmlg_0.50", "mmlg_0.50_m0.25.obj", archive["union_positions"],
         archive["mm_cut_1_union_ids"], archive["mm_cut_1_faces"], archive["mm_cut_1_locked"]),
        ("mmlg_0.75", "mmlg_0.75_m0.25.obj", archive["union_positions"],
         archive["mm_cut_2_union_ids"], archive["mm_cut_2_faces"], archive["mm_cut_2_locked"]),
        ("control_2_7934", "control_2_7934_m0.125.obj",
         archive["control_2_positions"], np.arange(len(archive["control_2_positions"])),
         archive["control_2_faces"], archive["control_2_locked"]),
    ]
    rows, shared = [], {}
    for key, filename, base_positions, mapping, faces, locked in accepted:
        path = OUT / "candidate_geometry" / filename
        positions, actual_faces = obj_data(path)
        mapping = np.asarray(mapping, dtype=np.int64)
        faces = np.asarray(faces, dtype=np.int64)
        locked = np.asarray(locked, dtype=bool)
        base = np.asarray(base_positions, dtype=np.float64)[mapping]
        if len(actual_faces) != len(faces) or not np.array_equal(actual_faces, faces):
            raise ValueError(f"face list or budget changed in {key}")
        if not np.array_equal(positions[locked], base[locked]):
            raise ValueError(f"locked coordinates moved in {key}")
        displacement = float(np.linalg.norm(positions - base, axis=1).max())
        ratio = normal_ratio(base, positions, faces)
        audit_result = audit(source_boundary, positions, faces)
        if audit_result.get("topology_error") or not audit_result["boundary_preserved"]:
            raise ValueError(f"mesh topology/boundary audit failed in {key}: {audit_result}")
        if displacement > 0.012 + 1e-9 or ratio < 0.20:
            raise ValueError(f"displacement or normal-ratio audit failed in {key}")
        if key.startswith("mmlg_"):
            for global_id, point in zip(mapping, positions, strict=True):
                prior = shared.setdefault(int(global_id), point.copy())
                if not np.array_equal(prior, point):
                    raise ValueError(f"shared global position differs in {key}, id={global_id}")
                if union_assigned[global_id] and not np.array_equal(union_candidate[global_id], point):
                    raise ValueError(f"shared union position differs in {key}, id={global_id}")
                union_candidate[global_id] = point
                union_assigned[global_id] = True
        rows.append({"entity": key, "faces": int(len(actual_faces)),
                     "vertices": int(len(positions)), "locked_vertices": int(locked.sum()),
                     "locked_max_displacement": float(np.linalg.norm(positions[locked] - base[locked], axis=1).max())
                                                if locked.any() else 0.0,
                     "max_displacement": displacement,
                     "minimum_oriented_normal_ratio": ratio,
                     "topology_boundary_audit": audit_result,
                     "candidate_obj_sha256": sha(path),
                     "candidate_obj_bytes": path.stat().st_size})
    if not union_assigned.all():
        raise ValueError("accepted cuts do not cover the shared union position array")
    if not np.array_equal(union_candidate[union_locked], union_initial[union_locked]):
        raise ValueError("candidate moved a vertex locked by another selected cut")
    union_locked_displacement = float(np.linalg.norm(
        union_candidate[union_locked] - union_initial[union_locked], axis=1).max())
    result = {"status": "accepted_candidates_structurally_verified",
              "protocol_sha256": preflight["protocol_sha256"],
              "preflight_sha256": sha(PREFLIGHT),
              "candidate_count": len(rows), "shared_global_position_ids": len(shared),
              "union_locked_vertices": int(union_locked.sum()),
              "union_locked_max_displacement": union_locked_displacement,
              "candidates": rows,
              "heldout_images_read": False,
              "limitations": ["structural audit only", "no held-out quality scores"]}
    RECEIPT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n",
                       encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

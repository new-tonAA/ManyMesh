#!/usr/bin/env python3
"""Freeze eligible geometry directions inside one boundary-locked DAG cut."""

import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "out/stream-rate-distortion-preflight-20261127/84736/source.obj"
CUT = ROOT / "out/cluster-dag-multicut-fit-20261127/0.50"
MULTICUT = ROOT / "tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.json"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_PROTOCOL_20261128.md"
OUT = ROOT / "out/fsr1-dag-interior-adjoint-20261128"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_dag_interior_adjoint_20261128.json"
RESULT = ROOT / "tools/mmtrain/filament_fsr1_dag_interior_adjoint_20261128_RESULT.json"
SEED, CANDIDATES, SELECTED = 20261201, 64, 32


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def save_obj(path, positions, faces):
    with Path(path).open("w", encoding="utf-8", newline="\n") as f:
        for p in positions:
            f.write("v %.9g %.9g %.9g\n" % tuple(p))
        for face in faces:
            f.write("f %d %d %d\n" % tuple(int(i) + 1 for i in face))


def normals(p, faces):
    tri = p[faces]
    return np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])


def min_ratio(base, moved, faces):
    a, b = normals(base, faces), normals(moved, faces)
    aa = np.einsum("ij,ij->i", a, a)
    bb = np.einsum("ij,ij->i", b, b)
    return float(np.min(np.einsum("ij,ij->i", a, b) /
                        np.maximum(np.sqrt(aa * bb), 1e-30)))


def main():
    import sys
    sys.path.insert(0, str(ROOT / "tools/mmgeo"))
    sys.path.insert(0, str(ROOT / "tools/mmtrain"))
    from audit_target_budget_visibility import load_obj
    from cluster_decoder import Mesh, topology
    from fit_cluster_dag_multicut_projective_cpu import read_global_cut
    from score_mmgeo_obj_diagnostic_controls import normalize, source_frame

    if RECEIPT.exists():
        previous = json.loads(RECEIPT.read_text(encoding="utf-8"))
        if previous.get("status") != "preflight_pass" or RESULT.exists():
            raise FileExistsError("refusing to overwrite scored DAG direction artifacts")
    if digest(PROTOCOL) == "":
        raise ValueError("protocol hash missing")
    multi = json.loads(MULTICUT.read_text(encoding="utf-8"))
    if multi["status"] != "completed" or multi["source_sha256"] != digest(SOURCE):
        raise ValueError("the frozen Thingi10K source or multi-cut receipt changed")
    raw_p, source_faces = load_obj(SOURCE)
    center, source_radius = source_frame(raw_p)
    source_p = normalize(raw_p, center, source_radius)
    source_p = np.asarray([[float(f"{v:.9g}") for v in row] for row in source_p])
    cut = read_global_cut(CUT, raw_p, source_faces)
    if (cut["face_count"], cut["candidate_vertices"], cut["node_count"],
            cut["cluster_boundary_vertices"]) != (5290, 2645, 29, 1109):
        raise ValueError("50% cut counts differ from frozen multi-cut receipt")
    if cut["mmlg_sha256"] != multi["mmlg_sha256"]:
        raise ValueError("MMLG v7 graph hash differs from the frozen multi-cut run")
    p = normalize(cut["positions"], center, source_radius)
    # Eligibility must use exactly the coordinates serialized to the OBJ.
    p = np.asarray([[float(f"{v:.9g}") for v in row] for row in p])
    faces = cut["faces"]
    locked = cut["local_locked"]
    checked_locked, _, _ = topology(Mesh(p, faces, cut["clusters"]).checked())
    if not np.array_equal(locked, checked_locked) or int(locked.sum()) != 1109:
        raise ValueError("cluster-boundary mask failed independent topology check")
    radius = float(np.linalg.norm(p.max(axis=0) - p.min(axis=0)) * 0.5)
    cap, minimum = 0.001 * radius, 0.0001 * radius
    rng = np.random.default_rng(SEED)
    dirs = rng.integers(0, 2, size=(CANDIDATES, len(p), 3), dtype=np.int8)
    dirs = (dirs * 2 - 1).astype(np.float64)
    dirs[:, locked] = 0.0
    scale = np.max(np.abs(dirs), axis=(1, 2))
    dirs /= scale[:, None, None]
    pool, eligible = [], []
    for i, direction in enumerate(dirs):
        low, high = 0.0, cap
        for _ in range(40):
            mid = (low + high) * 0.5
            ratio = min(min_ratio(p, p + mid * direction, faces),
                        min_ratio(p, p - mid * direction, faces))
            if ratio >= 0.20:
                low = mid
            else:
                high = mid
        ratio = min(min_ratio(p, p + low * direction, faces),
                    min_ratio(p, p - low * direction, faces))
        ok = low >= minimum and ratio >= 0.20
        row = {"candidate_index": i, "epsilon": low,
               "epsilon_over_radius": low / radius,
               "minimum_normal_ratio": ratio, "eligible": bool(ok)}
        pool.append(row)
        if ok:
            eligible.append((i, low, ratio))
    if len(eligible) < SELECTED:
        raise ValueError(f"only {len(eligible)}/{SELECTED} eligible directions")
    selected = eligible[:SELECTED]
    indices = [x[0] for x in selected]
    selected_dirs = dirs[indices]
    direction_hash = hashlib.sha256(selected_dirs.astype("<f4").tobytes()).hexdigest()

    OUT.mkdir(parents=True, exist_ok=True)
    save_obj(OUT / "source_normalized.obj", source_p, source_faces)
    save_obj(OUT / "cut_50_normalized.obj", p, faces)
    np.save(OUT / "locked_vertices.npy", locked, allow_pickle=False)
    np.save(OUT / "candidate_directions.npy", dirs.astype(np.float32), allow_pickle=False)
    np.save(OUT / "directions.npy", selected_dirs.astype(np.float32), allow_pickle=False)
    np.save(OUT / "faces.npy", faces.astype(np.int64), allow_pickle=False)
    np.save(OUT / "base_positions.npy", p.astype(np.float32), allow_pickle=False)
    receipt = {
        "status": "preflight_pass", "seed": SEED,
        "source_sha256": digest(SOURCE), "multicut_receipt_sha256": digest(MULTICUT),
        "protocol_sha256": digest(PROTOCOL), "runner_sha256": digest(Path(__file__)),
        "mmlg_sha256": cut["mmlg_sha256"], "cut_ply_sha256": cut["candidate_ply_sha256"],
        "graph_json_sha256": cut["graph_json_sha256"],
        "source_faces": int(len(source_faces)), "cut_faces": int(len(faces)),
        "cut_vertices": int(len(p)), "selected_nodes": cut["selected_nodes"],
        "locked_vertex_count": int(locked.sum()),
        "free_vertex_count": int((~locked).sum()), "radius": radius,
        "epsilon_cap": cap, "minimum_epsilon": minimum,
        "normal_ratio_floor": 0.20, "candidate_count": CANDIDATES,
        "selected_count": len(selected), "eligible_count": len(eligible),
        "direction_sha256": direction_hash,
        "selected_candidate_indices": indices, "candidate_preflight": pool,
        "artifacts": {p.name: digest(p) for p in OUT.iterdir() if p.is_file()},
        "limitations": ["geometry preflight only; no Filament renders or quality metrics",
                        "single 50% cut; no cross-level position update was tested"]
    }
    RECEIPT.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                       encoding="utf-8", newline="\n")
    print(json.dumps({k: receipt[k] for k in
                      ("status", "cut_faces", "cut_vertices", "locked_vertex_count",
                       "free_vertex_count", "eligible_count", "selected_count",
                       "direction_sha256")}, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Prepare shared MMLG cuts, strong controls, and feasible SPSA directions."""

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.sparse import coo_matrix, diags, eye
from scipy.sparse.linalg import splu

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "out/stream-rate-distortion-preflight-20261127/84736/source.obj"
CUT_ROOT = ROOT / "out/cluster-dag-multicut-fit-20261127"
MULTICUT = ROOT / "tools/mmtrain/CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.json"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_PROTOCOL.md"
OUT = ROOT / "out/fsr1-multicut-secant-optimizer-20261128-frozen-preflight-v3"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_PREFLIGHT_FROZEN_V3.json"
RATIOS = ("0.25", "0.50", "0.75")
FACE_COUNTS = (2286, 5290, 7934)
N_DIRECTIONS, N_POOL = 32, 256
MM_SEED = 20261203
CONTROL_SEEDS = (20261204, 20261205, 20261206)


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


def quantize_obj(points):
    return np.asarray([[float(f"{v:.9g}") for v in row] for row in points],
                      dtype=np.float64)


def face_normals(points, faces):
    tri = points[faces]
    return np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])


def min_ratio(base, moved, faces):
    n0, n1 = face_normals(base, faces), face_normals(moved, faces)
    a = np.einsum("ij,ij->i", n0, n0)
    b = np.einsum("ij,ij->i", n1, n1)
    return float(np.min(np.einsum("ij,ij->i", n0, n1) /
                        np.maximum(np.sqrt(a * b), 1e-30)))


def smooth_candidate_pool(raw_candidates, locked, faces_list, maps):
    """Apply one Dirichlet graph-Laplacian filter and common pool scale."""
    edge_rows = []
    for faces, vertex_map in zip(faces_list, maps, strict=True):
        local_edges = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]],
                                      faces[:, [2, 0]]), axis=0)
        global_edges = np.sort(vertex_map[local_edges], axis=1)
        edge_rows.append(global_edges)
    edges = np.unique(np.concatenate(edge_rows, axis=0), axis=0)
    n = len(locked)
    src = np.concatenate((edges[:, 0], edges[:, 1]))
    dst = np.concatenate((edges[:, 1], edges[:, 0]))
    adjacency = coo_matrix((np.ones(len(src)), (src, dst)), shape=(n, n)).tocsc()
    degree = np.asarray(adjacency.sum(axis=1)).ravel()
    laplacian = diags(degree, format="csc") - adjacency
    operator = (eye(n, format="csc") + 4.0 * laplacian).tocsc()
    free = np.flatnonzero(~locked)
    filtered = np.zeros(raw_candidates.shape, dtype=np.float64)
    if len(free):
        solve = splu(operator[free, :][:, free])
        for axis in range(3):
            filtered[:, free, axis] = solve.solve(
                raw_candidates[:, free, axis].T).T
    max_norm = float(np.max(np.linalg.norm(filtered, axis=2)))
    if not np.isfinite(max_norm) or max_norm <= 0.0:
        raise ValueError("smoothed candidate pool has no finite free displacement")
    filtered /= max_norm
    return filtered, edges, operator, max_norm


def eligible_directions(base_list, faces_list, locked, seed, radius, maps=None):
    rng = np.random.default_rng(seed)
    count = len(locked)
    raw_candidates = rng.integers(0, 2, size=(N_POOL, count, 3), dtype=np.int8)
    raw_candidates = (raw_candidates * 2 - 1).astype(np.float64)
    raw_candidates[:, locked] = 0.0
    raw_candidates = raw_candidates.astype(np.float32).astype(np.float64)
    if maps is None:
        maps = [np.arange(len(locked), dtype=np.int64) for _ in base_list]
    if len(maps) != len(base_list):
        raise ValueError("each geometry cut must have one direction map")
    candidates, edges, operator, common_scale = smooth_candidate_pool(
        raw_candidates, locked, faces_list, maps)
    cap, minimum = 0.001 * radius, 0.0001 * radius
    rows, accepted = [], []
    for index, direction in enumerate(candidates):
        lo, hi = 0.0, cap
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            local_dirs = [direction[vertex_map] for vertex_map in maps]
            ratio = min(min(min_ratio(points, points + mid * local, faces),
                            min_ratio(points, points - mid * local, faces))
                        for points, faces, local in zip(base_list, faces_list,
                                                        local_dirs, strict=True))
            if ratio >= 0.20:
                lo = mid
            else:
                hi = mid
        local_dirs = [direction[vertex_map] for vertex_map in maps]
        ratio = min(min(min_ratio(points, points + lo * local, faces),
                        min_ratio(points, points - lo * local, faces))
                    for points, faces, local in zip(base_list, faces_list,
                                                    local_dirs, strict=True))
        ok = lo >= minimum and ratio >= 0.20
        row = {"candidate_index": index, "epsilon": lo,
               "epsilon_over_radius": lo / radius,
               "minimum_normal_ratio": ratio, "eligible": bool(ok)}
        rows.append(row)
        if ok:
            accepted.append(row)
    if len(accepted) < N_DIRECTIONS:
        raise ValueError(f"seed {seed}: only {len(accepted)}/{N_DIRECTIONS} directions eligible")
    selected = accepted[:N_DIRECTIONS]
    ids = [row["candidate_index"] for row in selected]
    directions = candidates[ids]
    return {"seed": seed, "raw_candidates": raw_candidates,
            "candidate_directions": candidates, "graph_edges": edges,
            "operator": operator, "common_scale": common_scale,
            "directions": directions, "rows": rows,
            "selected": selected,
            "direction_sha256": hashlib.sha256(directions.astype("<f4").tobytes()).hexdigest()}


def main():
    sys.path.insert(0, str(ROOT / "tools/mmgeo"))
    sys.path.insert(0, str(ROOT / "tools/mmtrain"))
    from audit_mixed_group_cut_geometry import read_mmb
    from audit_target_budget_visibility import load_obj
    from bench_upstream_clusterlod import compact
    from cluster_decoder import Mesh, topology
    from fit_cluster_dag_multicut_projective_cpu import read_global_cut
    from compare_qem_meshopt_validation_70pct import meshopt_simplify_raw, qem_simplify
    from preflight_appearance_meshes import audit, boundary
    from score_mmgeo_obj_diagnostic_controls import normalize, source_frame

    if RECEIPT.exists() or (OUT.exists() and any(OUT.iterdir())):
        raise FileExistsError("refusing to overwrite multicut optimizer preflight")
    OUT.mkdir(parents=True, exist_ok=True)
    baseline = json.loads(MULTICUT.read_text(encoding="utf-8"))
    if baseline.get("status") != "completed" or digest(SOURCE) != baseline["source_sha256"]:
        raise ValueError("source or frozen multicut receipt changed")
    raw_source, source_faces = load_obj(SOURCE)
    center, source_radius = source_frame(raw_source)
    source = quantize_obj(normalize(raw_source, center, source_radius))
    compact_source, compact_faces = compact(source, source_faces)
    compact_source = quantize_obj(compact_source)
    source_boundary = boundary(compact_source, compact_faces)

    raw_cuts = [read_global_cut(CUT_ROOT / ratio, raw_source, source_faces)
                for ratio in RATIOS]
    if len({cut["mmlg_sha256"] for cut in raw_cuts}) != 1:
        raise ValueError("the selected cuts do not share one MMLG v7 graph")
    if raw_cuts[0]["mmlg_sha256"] != baseline["mmlg_sha256"]:
        raise ValueError("MMLG graph hash differs from the frozen multi-cut result")
    global_raw = {}
    cuts = []
    for ratio, expected_faces, raw in zip(RATIOS, FACE_COUNTS, raw_cuts, strict=True):
        if raw["face_count"] != expected_faces:
            raise ValueError(f"cut {ratio} face count differs from frozen receipt")
        for gid, point in zip(raw["global_ids"], raw["positions"], strict=True):
            previous = global_raw.setdefault(int(gid), np.asarray(point, np.float32))
            if not np.array_equal(previous, np.asarray(point, np.float32)):
                raise ValueError("shared MMLG vertex positions differ across cuts")
        points = quantize_obj(normalize(raw["positions"], center, source_radius))
        locked, _, _ = topology(Mesh(points, raw["faces"], raw["clusters"]).checked())
        if not np.array_equal(locked, raw["local_locked"]):
            raise ValueError("independent cut boundary lock mask mismatch")
        initial_audit = audit(source_boundary, points, raw["faces"])
        if initial_audit["faces"] != expected_faces or not initial_audit["boundary_preserved"]:
            raise ValueError(f"ManyMesh cut {ratio} fails boundary/topology preflight")
        cuts.append({**raw, "positions_normalized": points, "local_locked": locked,
                     "ratio": ratio, "initial_audit": initial_audit})

    union_ids = np.unique(np.concatenate([cut["global_ids"] for cut in cuts]))
    id_to_union = {int(gid): i for i, gid in enumerate(union_ids)}
    union_initial = np.zeros((len(union_ids), 3), dtype=np.float64)
    assigned = np.zeros(len(union_ids), dtype=bool)
    union_locked = np.zeros(len(union_ids), dtype=bool)
    for cut in cuts:
        cut["union_ids"] = np.asarray([id_to_union[int(gid)] for gid in cut["global_ids"]])
        ids = cut["union_ids"]
        shared = assigned[ids]
        if np.any(shared) and not np.array_equal(
                union_initial[ids[shared]], cut["positions_normalized"][shared]):
            raise ValueError("shared MMLG IDs have inconsistent serialized positions")
        union_initial[cut["union_ids"]] = cut["positions_normalized"]
        assigned[cut["union_ids"]] = True
        union_locked[cut["union_ids"][cut["local_locked"]]] = True
    if not np.all(assigned):
        raise ValueError("some union MMLG positions are absent from all legal cuts")
    union_initial = quantize_obj(union_initial)
    for cut in cuts:
        if not np.array_equal(union_initial[cut["union_ids"]], cut["positions_normalized"]):
            raise ValueError("serialized union positions fail to reproduce a legal cut")

    all_graph_points, all_graph_faces = [], []
    for cut in cuts:
        all_graph_points.append(union_initial[cut["union_ids"]])
        all_graph_faces.append(cut["faces"])
    direction_maps = [cut["union_ids"] for cut in cuts]
    mm_dirs = eligible_directions(all_graph_points, all_graph_faces, union_locked,
                                  MM_SEED, 1.0, direction_maps)

    controls = []
    for index, (cut, seed) in enumerate(zip(cuts, CONTROL_SEEDS, strict=True)):
        initial, faces, record = meshopt_simplify_raw(compact_source, compact_faces,
                                                       cut["face_count"], OUT)
        meshopt_audit = audit(source_boundary, initial, faces)
        rejected = []
        name = "meshoptimizer"
        if meshopt_audit["faces"] != cut["face_count"] or not meshopt_audit["boundary_preserved"]:
            rejected.append({"name": name, "audit": meshopt_audit,
                             "reason": "failed predeclared topology/boundary eligibility"})
            fallback = qem_simplify(compact_source, compact_faces, cut["face_count"])
            initial, faces, record, name = fallback.positions, fallback.triangles, {}, "qem"
            control_audit = audit(source_boundary, initial, faces)
        else:
            control_audit = meshopt_audit
        if control_audit["faces"] != cut["face_count"] or not control_audit["boundary_preserved"]:
            raise ValueError(f"no eligible exact-face control at {cut['face_count']} faces")
        control_locked, _, _ = topology(Mesh(initial, faces,
                                               np.zeros(len(faces), np.int64)).checked())
        control_points = quantize_obj(initial)
        ctl_dirs = eligible_directions([control_points], [faces], control_locked,
                                       seed, 1.0)
        controls.append({"budget_index": index, "name": name,
                         "positions": control_points, "faces": faces,
                         "locked": control_locked, "audit": control_audit,
                         "raw_record": record, "rejected": rejected,
                         "directions": ctl_dirs})

    save_obj(OUT / "source_normalized.obj", source, source_faces)
    arrays = {"union_global_ids": union_ids, "union_positions": union_initial,
              "union_locked": union_locked,
              "mm_graph_edges": mm_dirs["graph_edges"]}
    cut_records = []
    for i, cut in enumerate(cuts):
        save_obj(OUT / f"manymesh_{cut['ratio']}.obj",
                 union_initial[cut["union_ids"]], cut["faces"])
        arrays[f"mm_cut_{i}_union_ids"] = cut["union_ids"]
        arrays[f"mm_cut_{i}_faces"] = cut["faces"]
        arrays[f"mm_cut_{i}_locked"] = cut["local_locked"]
        arrays[f"mm_cut_{i}_directions"] = mm_dirs["directions"]
        arrays[f"mm_cut_{i}_epsilons"] = np.asarray([x["epsilon"] for x in mm_dirs["selected"]])
        cut_records.append({"ratio": cut["ratio"], "faces": cut["face_count"],
                            "vertices": cut["candidate_vertices"],
                            "nodes": cut["selected_nodes"], "locked_vertices": int(cut["local_locked"].sum()),
                            "selected_nodes": cut["selected_nodes"],
                            "global_ids_sha256": hashlib.sha256(
                                cut["global_ids"].astype("<i8").tobytes()).hexdigest(),
                            "cut_obj_sha256": digest(OUT / f"manymesh_{cut['ratio']}.obj"),
                            "mmlg_sha256": cut["mmlg_sha256"],
                            "initial_audit": cut["initial_audit"]})

    control_records = []
    for i, control in enumerate(controls):
        name = f"control_{control['name']}_{FACE_COUNTS[i]}.obj"
        save_obj(OUT / name, control["positions"], control["faces"])
        arrays[f"control_{i}_positions"] = control["positions"]
        arrays[f"control_{i}_faces"] = control["faces"]
        arrays[f"control_{i}_locked"] = control["locked"]
        arrays[f"control_{i}_directions"] = control["directions"]["directions"]
        arrays[f"control_{i}_epsilons"] = np.asarray(
            [x["epsilon"] for x in control["directions"]["selected"]])
        control_records.append({"budget_index": i, "name": control["name"],
                                "faces": int(len(control["faces"])),
                                "vertices": int(len(control["positions"])),
                                "locked_vertices": int(control["locked"].sum()),
                                "obj": name, "obj_sha256": digest(OUT / name),
                                "audit": control["audit"],
                                "rejected_controls": control["rejected"],
                                "direction_seed": CONTROL_SEEDS[i],
                                "direction_sha256": control["directions"]["direction_sha256"],
                                "eligible_candidates": sum(r["eligible"] for r in
                                                            control["directions"]["rows"])})
    np.savez_compressed(OUT / "frozen_geometry_and_directions.npz", **arrays)
    np.save(OUT / "mm_candidate_directions.npy", mm_dirs["candidate_directions"], allow_pickle=False)
    np.save(OUT / "mm_raw_candidate_directions.npy", mm_dirs["raw_candidates"], allow_pickle=False)
    np.save(OUT / "mm_directions.npy", mm_dirs["directions"], allow_pickle=False)
    np.save(OUT / "mm_locked.npy", union_locked, allow_pickle=False)
    receipt = {
        "status": "preflight_pass", "protocol_sha256": digest(PROTOCOL),
        "runner_sha256": digest(Path(__file__)), "source_sha256": digest(SOURCE),
        "multicut_receipt_sha256": digest(MULTICUT),
        "mmlg_sha256": cuts[0]["mmlg_sha256"],
        "mmgeo_sha256": baseline["mmgeo_sha256"],
        "source_faces": int(len(source_faces)), "source_radius": source_radius,
        "union_vertices": int(len(union_ids)), "union_locked_vertices": int(union_locked.sum()),
        "union_free_vertices": int((~union_locked).sum()),
        "manymesh_direction_seed": MM_SEED,
        "manymesh_direction_sha256": mm_dirs["direction_sha256"],
        "manymesh_eligible_pool": sum(r["eligible"] for r in mm_dirs["rows"]),
        "manymesh_selected_indices": [r["candidate_index"] for r in mm_dirs["selected"]],
        "manymesh_cut_records": cut_records, "controls": control_records,
        "artifact_hashes": {p.name: digest(p) for p in OUT.iterdir() if p.is_file()},
        "limitations": ["geometry and direction preflight only; no image scoring",
                        "one reused train asset; no held-out assets"]}
    RECEIPT.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                       encoding="utf-8", newline="\n")
    print(json.dumps({k: receipt[k] for k in
                      ("status", "source_faces", "union_vertices", "union_locked_vertices",
                       "union_free_vertices", "manymesh_eligible_pool", "controls")}, indent=2))


if __name__ == "__main__":
    main()

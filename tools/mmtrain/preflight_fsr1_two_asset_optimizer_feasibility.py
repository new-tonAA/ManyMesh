#!/usr/bin/env python3
"""Freeze serialized-valid FSR1 optimizer probe geometry for five arms."""

import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix, diags, eye
from scipy.sparse.linalg import splu


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_TWO_ASSET_OPTIMIZER_FEASIBILITY_20261128_PROTOCOL.md"
SCRIPT = Path(__file__).resolve()
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_PREFLIGHT_V2.json"
OUT = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2"
PROVENANCE = ROOT / "tools/mmtrain/filament_fsr1_build_provenance_20261128.json"
CAMERAS = {
    "thingi84736": ROOT / "out/fsr1-dag-interior-adjoint-20261128/render_v2/source_reference/cameras.txt",
    "crystalline_iceplant": ROOT / "out/filament-fsr1-quality-640x360-20261128/crystalline_iceplant/distance_3.3r/reference_msaa4/cameras.txt",
}
EXPECTED_CAMERA_SHA = {
    "thingi84736": "bd4a77ea2ffe71537b3326a63a6c17fe833c78db4b3e8e5343b9298106b3feea",
    "crystalline_iceplant": "bd4a77ea2ffe71537b3326a63a6c17fe833c78db4b3e8e5343b9298106b3feea",
}
EXPECTED_BENCH_SHA = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"
ARM_SPECS = [
    {
        "key": "thingi84736_mmlg_5290", "asset": "thingi84736", "method": "mmlg",
        "mesh": "out/fsr1-multicut-secant-optimizer-20261128-image-probes/geometry/mmlg_0.50.obj",
        "reference": "out/fsr1-multicut-secant-optimizer-20261128-frozen-preflight-v3/source_normalized.obj",
        "face_count": 5290, "reference_face_count": 10580, "seed": 20261210, "lock_archive": True, "lock_key": "mm_cut_1_locked",
    },
    {
        "key": "thingi84736_meshoptimizer_5290", "asset": "thingi84736", "method": "meshoptimizer",
        "mesh": "out/fsr1-multicut-secant-optimizer-20261128-image-probes/geometry/control_1_5290.obj",
        "reference": "out/fsr1-multicut-secant-optimizer-20261128-frozen-preflight-v3/source_normalized.obj",
        "face_count": 5290, "reference_face_count": 10580, "seed": 20261211,
    },
    {
        "key": "crystalline_iceplant_mmlg_6546", "asset": "crystalline_iceplant", "method": "mmlg",
        "mesh": "out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/manymesh.obj",
        "reference": "out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/reference.obj",
        "face_count": 6546, "reference_face_count": 13094, "seed": 20261212,
    },
    {
        "key": "crystalline_iceplant_meshoptimizer_6546", "asset": "crystalline_iceplant", "method": "meshoptimizer",
        "mesh": "out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/meshoptimizer_lock_border.obj",
        "reference": "out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/reference.obj",
        "face_count": 6546, "reference_face_count": 13094, "seed": 20261213,
    },
    {
        "key": "crystalline_iceplant_qem_6546", "asset": "crystalline_iceplant", "method": "qem",
        "mesh": "out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/qem_preserve_border.obj",
        "reference": "out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/reference.obj",
        "face_count": 6546, "reference_face_count": 13094, "seed": 20261214,
    },
]
POOL_SIZE = 256
SELECT_COUNT = 32
EPS_MAX_RADIUS = 0.001
EPS_MIN_RADIUS = 0.0001
NORMAL_FLOOR = 0.20
OBJ_FORMAT = "%.9g"
THINGI_PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_PREFLIGHT_FROZEN_V3.json"
ICEPLANT_PREFLIGHT = ROOT / "out/fsr1-cross-asset-adjoint-20261128/preflight_v2.json"


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_obj(path):
    positions, faces = [], []
    with Path(path).open("r", encoding="utf-8", errors="strict") as stream:
        for line_num, line in enumerate(stream, 1):
            fields = line.split()
            if not fields:
                continue
            if fields[0] == "v":
                point = [float(x) for x in fields[1:4]]
                if len(point) != 3 or not np.all(np.isfinite(point)):
                    raise ValueError(f"invalid vertex at {path}:{line_num}")
                positions.append(point)
            elif fields[0] == "f":
                ids = [int(token.split("/", 1)[0]) - 1 for token in fields[1:]]
                if len(ids) != 3 or min(ids) < 0:
                    raise ValueError(f"non-triangle or invalid index at {path}:{line_num}")
                faces.append(ids)
    p = np.asarray(positions, dtype=np.float64)
    f = np.asarray(faces, dtype=np.int64)
    if not len(p) or not len(f) or int(f.max()) >= len(p):
        raise ValueError(f"empty mesh or index out of range: {path}")
    return p, f


def save_obj(path, positions, faces):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for p in positions:
            stream.write(("v " + OBJ_FORMAT + " " + OBJ_FORMAT + " " + OBJ_FORMAT + "\n") % tuple(p))
        for tri in faces:
            stream.write("f %d %d %d\n" % tuple((tri + 1).tolist()))


def quantize_obj(positions):
    return np.asarray([[float(OBJ_FORMAT % x) for x in p] for p in positions], dtype=np.float64)


def mesh_audit(points, faces):
    edge_rows = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]), axis=0)
    edges, counts = np.unique(np.sort(edge_rows, axis=1), axis=0, return_counts=True)
    duplicate_faces = len(faces) - len(np.unique(np.sort(faces, axis=1), axis=0))
    area2 = np.linalg.norm(np.cross(points[faces[:, 1]] - points[faces[:, 0]],
                                    points[faces[:, 2]] - points[faces[:, 0]]), axis=1)
    boundary_edges = edges[counts == 1]
    boundary_vertices = np.unique(boundary_edges) if len(boundary_edges) else np.empty(0, dtype=np.int64)
    return {
        "boundary_edges": int(np.sum(counts == 1)),
        "boundary_vertices": boundary_vertices,
        "nonmanifold_edges": int(np.sum(counts > 2)),
        "duplicate_faces": int(duplicate_faces),
        "degenerate_faces": int(np.sum(area2 <= 1e-15)),
        "edges": edges,
    }


def radius(points):
    span = points.max(axis=0) - points.min(axis=0)
    return float(0.5 * np.linalg.norm(span))


def center(points):
    return 0.5 * (points.max(axis=0) + points.min(axis=0))


def normal_ratio(base, moved, faces):
    n0 = np.cross(base[faces[:, 1]] - base[faces[:, 0]], base[faces[:, 2]] - base[faces[:, 0]])
    n1 = np.cross(moved[faces[:, 1]] - moved[faces[:, 0]], moved[faces[:, 2]] - moved[faces[:, 0]])
    denom = np.linalg.norm(n0, axis=1) * np.linalg.norm(n1, axis=1)
    cos = np.einsum("ij,ij->i", n0, n1) / np.maximum(denom, 1e-30)
    return float(np.min(cos))


def graph_filter(raw, locked, faces):
    edge_pairs = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]), axis=0)
    edges = np.unique(np.sort(edge_pairs, axis=1), axis=0)
    n = len(locked)
    src = np.concatenate((edges[:, 0], edges[:, 1]))
    dst = np.concatenate((edges[:, 1], edges[:, 0]))
    adjacency = coo_matrix((np.ones(len(src)), (src, dst)), shape=(n, n)).tocsc()
    lap = diags(np.asarray(adjacency.sum(axis=1)).ravel(), format="csc") - adjacency
    operator = (eye(n, format="csc") + 4.0 * lap).tocsc()
    free = np.flatnonzero(~locked)
    filtered = np.zeros(raw.shape, dtype=np.float64)
    if len(free):
        solve = splu(operator[free, :][:, free])
        for axis in range(3):
            filtered[:, free, axis] = solve.solve(raw[:, free, axis].T).T
    max_norm = float(np.max(np.linalg.norm(filtered, axis=2)))
    if not math.isfinite(max_norm) or max_norm <= 0:
        raise ValueError("direction pool has no movable vertex")
    filtered /= max_norm
    return filtered


def main():
    if RECEIPT.exists() or OUT.exists():
        raise FileExistsError("refusing to overwrite prior geometry feasibility artifacts")
    provenance = json.loads(PROVENANCE.read_text(encoding="utf-8"))
    if provenance.get("current_binary_sha256") != EXPECTED_BENCH_SHA:
        raise ValueError("renderer binary provenance differs from the frozen setup")
    if not provenance.get("camera_pose_match") or provenance.get("view_count") != 12:
        raise ValueError("renderer provenance does not certify the expected camera ring")
    cohort_path = ROOT / "tools/mmtrain/polyhaven_quality_cohort_20261124.json"
    cohort = json.loads(cohort_path.read_text(encoding="utf-8"))
    ice_asset = cohort["assets"]["crystalline_iceplant"]
    if ice_asset.get("license") != "CC0 per Poly Haven terms":
        raise ValueError("Poly Haven cohort license record changed")
    thingi_preflight = json.loads(THINGI_PREFLIGHT.read_text(encoding="utf-8"))
    ice_preflight = json.loads(ICEPLANT_PREFLIGHT.read_text(encoding="utf-8"))
    if thingi_preflight.get("status") != "preflight_pass":
        raise ValueError("frozen Thingi10K MMLG/control geometry preflight is not passing")
    if ice_preflight.get("status") != "geometry_preflight_pass" or not ice_preflight.get("not_in_reserved_confirmation_pool"):
        raise ValueError("frozen Poly Haven source/export preflight is not passing or is reserved")
    if ice_preflight.get("normalized_frame_delta", {}).get("center_linf") != 0.0 or \
            ice_preflight.get("normalized_frame_delta", {}).get("radius_abs") != 0.0:
        raise ValueError("Poly Haven MMLG source/cut frame preflight no longer reports exact alignment")

    arms = []
    OUT.mkdir(parents=True)
    for spec in ARM_SPECS:
        key = spec["key"]
        mesh_path = ROOT / spec["mesh"]
        reference_path = ROOT / spec["reference"]
        camera_path = CAMERAS[spec["asset"]]
        for required in (mesh_path, reference_path, camera_path):
            if not required.is_file():
                raise FileNotFoundError(required)
        camera_hash = digest(camera_path)
        if camera_hash != EXPECTED_CAMERA_SHA[spec["asset"]]:
            raise ValueError(f"camera hash mismatch for {spec['asset']}: {camera_hash}")
        points, faces = read_obj(mesh_path)
        ref_points, ref_faces = read_obj(reference_path)
        if len(faces) != spec["face_count"]:
            raise ValueError(f"wrong face count for {key}: {len(faces)}")
        if len(ref_faces) != spec["reference_face_count"]:
            raise ValueError(f"wrong full-source reference face count for {key}: {len(ref_faces)}")
        if len(np.unique(np.sort(faces, axis=1), axis=0)) != len(faces):
            raise ValueError(f"duplicate triangles in {key}")
        if not np.isfinite(points).all() or not np.isfinite(ref_points).all():
            raise ValueError(f"non-finite geometry in {key}")
        frame_center_delta = float(np.max(np.abs(center(points) - center(ref_points))))
        frame_radius_delta = abs(radius(points) - radius(ref_points))
        points = quantize_obj(points)
        ref_points = quantize_obj(ref_points)
        base_audit = mesh_audit(points, faces)
        if base_audit["nonmanifold_edges"] or base_audit["duplicate_faces"] or base_audit["degenerate_faces"]:
            raise ValueError(f"topology audit failed for {key}: {base_audit}")

        locked = np.zeros(len(points), dtype=bool)
        if spec.get("lock_archive"):
            archive_path = ROOT / "out/fsr1-multicut-secant-optimizer-20261128-frozen-preflight-v3/frozen_geometry_and_directions.npz"
            archive = np.load(archive_path, allow_pickle=False)
            ids = archive["mm_cut_1_union_ids"].astype(np.int64)
            locked_union = archive[spec["lock_key"]].astype(bool)
            if len(ids) != len(points) or len(locked_union) != len(points):
                raise ValueError("MMLG locked-mask mapping does not match serialized cut")
            locked = locked_union.copy()
            if not np.array_equal(points, quantize_obj(archive["union_positions"][ids])):
                raise ValueError("serialized MMLG cut differs from the frozen geometry archive")
            if digest(mesh_path) != thingi_preflight["artifact_hashes"]["manymesh_0.50.obj"]:
                raise ValueError("Thingi10K MMLG geometry hash differs from frozen preflight")
            if digest(reference_path) != thingi_preflight["artifact_hashes"]["source_normalized.obj"]:
                raise ValueError("Thingi10K normalized source hash differs from frozen preflight")
        elif spec["asset"] == "thingi84736":
            if digest(mesh_path) != thingi_preflight["artifact_hashes"]["control_meshoptimizer_5290.obj"]:
                raise ValueError("Thingi10K meshoptimizer control hash differs from frozen preflight")
        else:
            locked[base_audit["boundary_vertices"]] = True
        if spec["asset"] == "crystalline_iceplant" and spec["method"] == "mmlg":
            if digest(mesh_path) != ice_preflight["candidate_sha256"] or digest(reference_path) != ice_preflight["reference_sha256"]:
                raise ValueError("Poly Haven MMLG or reference hash differs from frozen preflight")
        locked_count = int(locked.sum())
        if len(points) - locked_count < 3:
            raise ValueError(f"too few movable vertices in {key}")
        locked_points = points[locked].copy()
        source_radius = radius(ref_points)
        if source_radius <= 0:
            raise ValueError(f"invalid source radius for {key}")

        rng = np.random.default_rng(spec["seed"])
        raw = rng.integers(0, 2, size=(POOL_SIZE, len(points), 3), dtype=np.int8)
        raw = (raw * 2 - 1).astype(np.float64)
        raw[:, locked] = 0.0
        directions = graph_filter(raw, locked, faces)
        selected_directions, selected_eps, selected_ratios, selected_indices = [], [], [], []
        arm_dir = OUT / "directions" / key
        cap = EPS_MAX_RADIUS * source_radius
        minimum = EPS_MIN_RADIUS * source_radius
        for pool_index, direction in enumerate(directions):
            lo, hi = 0.0, cap
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                plus = quantize_obj(points + mid * direction)
                minus = quantize_obj(points - mid * direction)
                ratio = min(normal_ratio(points, plus, faces), normal_ratio(points, minus, faces))
                if ratio >= NORMAL_FLOOR and np.array_equal(plus[locked], locked_points) and np.array_equal(minus[locked], locked_points):
                    lo = mid
                else:
                    hi = mid
            if lo < minimum:
                continue
            plus = quantize_obj(points + lo * direction)
            minus = quantize_obj(points - lo * direction)
            ratio = min(normal_ratio(points, plus, faces), normal_ratio(points, minus, faces))
            if ratio < NORMAL_FLOOR or not np.array_equal(plus[locked], locked_points) or not np.array_equal(minus[locked], locked_points):
                continue
            if float(np.max(np.linalg.norm(plus - points, axis=1))) > cap * 1.00001:
                continue
            selected_directions.append(direction.astype(np.float32))
            selected_eps.append(float(lo))
            selected_ratios.append(float(ratio))
            selected_indices.append(int(pool_index))
            variant_index = len(selected_directions) - 1
            save_obj(arm_dir / f"direction_{variant_index:02d}_plus.obj", plus, faces)
            save_obj(arm_dir / f"direction_{variant_index:02d}_minus.obj", minus, faces)
            # Re-read the exact serialized variants and audit their contract.
            for suffix, expected in (("plus", plus), ("minus", minus)):
                variant_path = arm_dir / f"direction_{variant_index:02d}_{suffix}.obj"
                actual_points, actual_faces = read_obj(variant_path)
                if not np.array_equal(actual_faces, faces) or not np.array_equal(actual_points, expected):
                    raise ValueError(f"serialized variant mismatch: {variant_path}")
                if not np.array_equal(actual_points[locked], locked_points):
                    raise ValueError(f"locked coordinate changed: {variant_path}")
                if normal_ratio(points, actual_points, faces) < NORMAL_FLOOR:
                    raise ValueError(f"serialized normal floor failed: {variant_path}")
            if len(selected_directions) == SELECT_COUNT:
                break
        selected_directions = np.asarray(selected_directions, dtype=np.float32)
        selected_eps = np.asarray(selected_eps, dtype=np.float64)
        if len(selected_directions):
            np.savez_compressed(
                arm_dir / "frozen_directions.npz",
                directions=selected_directions,
                epsilons=selected_eps,
                candidate_indices=np.asarray(selected_indices, dtype=np.int64),
                minimum_normal_ratios=np.asarray(selected_ratios, dtype=np.float64),
                locked_mask=locked,
                faces=faces,
                base_positions=points,
            )
        arm_status = "geometry_preflight_pass" if len(selected_directions) >= SELECT_COUNT else "geometry_preflight_fail"
        arms.append({
            "key": key, "asset": spec["asset"], "method": spec["method"],
            "status": arm_status, "seed": spec["seed"], "pool_size": POOL_SIZE,
            "selected_direction_count": int(len(selected_directions)),
            "selected_pool_indices": selected_indices,
            "epsilon_over_radius": (selected_eps / source_radius).tolist(),
            "minimum_oriented_normal_ratio": selected_ratios,
            "face_count": int(len(faces)), "vertex_count": int(len(points)),
            "locked_vertex_count": locked_count, "movable_vertex_count": int((~locked).sum()),
            "boundary_edges": base_audit["boundary_edges"],
            "nonmanifold_edges": base_audit["nonmanifold_edges"],
            "duplicate_faces": base_audit["duplicate_faces"],
            "degenerate_faces": base_audit["degenerate_faces"],
            "source_reference": spec["reference"], "source_reference_sha256": digest(reference_path),
            "mesh": spec["mesh"], "mesh_sha256": digest(mesh_path),
            "camera_file": camera_path.relative_to(ROOT).as_posix(), "camera_sha256": camera_hash,
            "source_center": center(ref_points).tolist(), "source_radius": source_radius,
            "source_candidate_frame_center_delta": frame_center_delta,
            "source_candidate_frame_radius_delta": frame_radius_delta,
            "coordinate_frame_lineage": (
                "frozen source, MMLG, and control export receipts; bounding-box delta is diagnostic"
            ),
            "locked_mask_sha256": hashlib.sha256(locked.astype(np.uint8).tobytes()).hexdigest(),
            "variant_hashes": {
                p.relative_to(ROOT).as_posix(): digest(p)
                for p in sorted(arm_dir.glob("direction_*.obj"))
            },
        })

    passed = len(arms) == 5 and all(a["selected_direction_count"] >= SELECT_COUNT for a in arms)
    receipt = {
        "schema": 1,
        "status": "geometry_preflight_pass" if passed else "geometry_preflight_fail",
        "experiment": "two_asset_fsr1_optimizer_feasibility",
        "experiment_role": "reused development assets; no independent confirmation",
        "protocol_sha256": digest(PROTOCOL),
        "runner_sha256": digest(SCRIPT),
        "renderer_binary_sha256": EXPECTED_BENCH_SHA,
        "renderer_workspace_revision": provenance["current_workspace_revision"],
        "renderer_wsl_revision": provenance["wsl_build_checkout_revision"],
        "direction_pool_size": POOL_SIZE,
        "required_directions_per_arm": SELECT_COUNT,
        "epsilon_max_over_radius": EPS_MAX_RADIUS,
        "epsilon_min_over_radius": EPS_MIN_RADIUS,
        "oriented_normal_floor": NORMAL_FLOOR,
        "obj_precision": OBJ_FORMAT,
        "candidate_images_or_quality_opened": False,
        "reserved_confirmation_pool_accessed": False,
        "arms": arms,
        "decision": "advance_to_frozen_capture_and_optimizer_training_gate" if passed else "stop_before_candidate_captures",
    }
    RECEIPT.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": receipt["status"], "decision": receipt["decision"],
                      "arms": [{"key": a["key"], "selected": a["selected_direction_count"],
                                "faces": a["face_count"], "locked": a["locked_vertex_count"]}
                               for a in arms]}, indent=2))


if __name__ == "__main__":
    main()

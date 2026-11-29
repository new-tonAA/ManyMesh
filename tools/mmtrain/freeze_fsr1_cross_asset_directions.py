#!/usr/bin/env python3
"""Select serialized-valid directions for the frozen cross-asset FSR1 probe."""

import hashlib
import json
from pathlib import Path

import numpy as np

import preflight_fsr1_cross_asset_adjoint as geometry_preflight


ROOT = geometry_preflight.ROOT
DATA = ROOT / "out/fsr1-cross-asset-adjoint-20261128"
PREFLIGHT = DATA / "preflight_v2.json"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_CROSS_ASSET_ADJOINT_20261128_PROTOCOL.md"
BASE_MESH = geometry_preflight.CANDIDATE
VARIANTS = DATA / "variants"
OUTPUT = DATA / "direction_preflight.json"
SEED = 20261129
CANDIDATE_POOL_SIZE = 64
SELECTED_COUNT = 32
NORMAL_FLOOR = 0.20
MAX_DISPLACEMENT_FACTOR = 0.001
MIN_EPSILON_FACTOR = 0.0001
SERIALIZATION_DIGITS = 12
BISECTION_STEPS = 30


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def face_normals(points, faces):
    triangles = points[faces]
    return np.cross(triangles[:, 1] - triangles[:, 0],
                    triangles[:, 2] - triangles[:, 0])


def minimum_normal_ratio(base, moved, faces):
    original = face_normals(base, faces)
    candidate = face_normals(moved, faces)
    denominator = (np.linalg.norm(original, axis=1) *
                   np.linalg.norm(candidate, axis=1))
    ratios = np.einsum("ij,ij->i", original, candidate) / np.maximum(denominator, 1e-30)
    return float(np.min(ratios))


def read_obj_with_lines(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    points, faces, vertex_lines = [], [], []
    for line_index, line in enumerate(lines):
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "v":
            points.append([float(value) for value in fields[1:4]])
            vertex_lines.append(line_index)
        elif fields[0] == "f":
            face = [int(item.split("/", 1)[0]) - 1 for item in fields[1:]]
            if len(face) != 3:
                raise ValueError("base candidate contains a non-triangle face")
            faces.append(face)
    return (lines, np.asarray(points, dtype=np.float64),
            np.asarray(faces, dtype=np.int64), vertex_lines)


def serialized_positions(lines, vertex_line_indices, base, direction, epsilon):
    moved = base + epsilon * direction
    serialized = moved.copy()
    for vertex_index, line_index in enumerate(vertex_line_indices):
        if not np.any(direction[vertex_index]):
            continue
        fields = lines[line_index].split()
        values = [float(f"{value:.{SERIALIZATION_DIGITS}g}")
                  for value in moved[vertex_index]]
        serialized[vertex_index] = values
    return serialized


def paired_ratio(base, faces, lines, vertex_line_indices, direction, epsilon):
    ratios = []
    moved_rows = []
    for sign in (1.0, -1.0):
        moved = serialized_positions(lines, vertex_line_indices, base,
                                     direction, sign * epsilon)
        ratios.append(minimum_normal_ratio(base, moved, faces))
        moved_rows.append(moved)
    return min(ratios), moved_rows


def save_variant(lines, vertex_line_indices, base, moved, path):
    output_lines = list(lines)
    for vertex_index, line_index in enumerate(vertex_line_indices):
        if np.array_equal(moved[vertex_index], base[vertex_index]):
            continue
        fields = output_lines[line_index].split()
        output_lines[line_index] = "v " + " ".join(
            [*(f"{value:.{SERIALIZATION_DIGITS}g}" for value in moved[vertex_index]),
             *fields[4:]])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(output_lines) + "\n", encoding="utf-8", newline="\n")
    neutral = geometry_preflight.GEOMETRY_DIR / "neutral.mtl"
    if neutral.is_file():
        (path.parent / neutral.name).write_bytes(neutral.read_bytes())


def main():
    if OUTPUT.exists() or VARIANTS.exists():
        raise FileExistsError("refusing to overwrite direction preflight outputs")
    receipt = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    if receipt.get("status") != "geometry_preflight_pass":
        raise ValueError("cross-asset geometry preflight did not pass")
    if receipt["protocol_sha256"] != sha256(PROTOCOL):
        raise ValueError("geometry preflight is not bound to the current protocol")
    if receipt["candidate_sha256"] != sha256(BASE_MESH):
        raise ValueError("base mesh hash changed")

    lines, points, faces, vertex_line_indices = read_obj_with_lines(BASE_MESH)
    # Reconstruct the exact lock set from one-face edges in the frozen triangle list.
    edge_counts = {}
    for a, b, c in faces:
        for edge in ((a, b), (b, c), (c, a)):
            edge = tuple(sorted((int(edge[0]), int(edge[1]))))
            edge_counts[edge] = edge_counts.get(edge, 0) + 1
    boundary_ids = sorted({vertex for edge, count in edge_counts.items()
                           if count == 1 for vertex in edge})
    locked = np.zeros(len(points), dtype=bool)
    locked[boundary_ids] = True
    if int(locked.sum()) != receipt["candidate"]["boundary_vertex_count"]:
        raise ValueError("boundary lock set differs from geometry preflight")
    if receipt["candidate_movable_vertices_after_boundary_lock"] != int((~locked).sum()):
        raise ValueError("movable vertex count differs from geometry preflight")

    source = geometry_preflight.read_obj(geometry_preflight.REFERENCE)
    radius = float(source["radius"])
    max_epsilon = MAX_DISPLACEMENT_FACTOR * radius
    min_epsilon = MIN_EPSILON_FACTOR * radius
    rng = np.random.default_rng(SEED)
    raw = rng.choice(np.array([-1.0, 1.0]),
                     size=(CANDIDATE_POOL_SIZE, len(points), 3))
    raw /= np.sqrt(3.0)
    raw[:, locked, :] = 0.0

    candidates = []
    for candidate_index, direction in enumerate(raw):
        low_ratio, _ = paired_ratio(points, faces, lines, vertex_line_indices,
                                    direction, min_epsilon)
        if low_ratio < NORMAL_FLOOR:
            continue
        low, high = min_epsilon, max_epsilon
        high_ratio, _ = paired_ratio(points, faces, lines, vertex_line_indices,
                                     direction, high)
        if high_ratio >= NORMAL_FLOOR:
            epsilon = high
            ratio = high_ratio
        else:
            for _ in range(BISECTION_STEPS):
                middle = 0.5 * (low + high)
                middle_ratio, _ = paired_ratio(points, faces, lines,
                                               vertex_line_indices,
                                               direction, middle)
                if middle_ratio >= NORMAL_FLOOR:
                    low = middle
                else:
                    high = middle
            epsilon = low
            ratio, _ = paired_ratio(points, faces, lines, vertex_line_indices,
                                    direction, epsilon)
        if epsilon < min_epsilon or ratio < NORMAL_FLOOR:
            continue
        candidates.append({
            "candidate_index": candidate_index,
            "direction": direction,
            "epsilon": epsilon,
            "minimum_normal_ratio": ratio,
        })
        if len(candidates) == SELECTED_COUNT:
            break

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if len(candidates) < SELECTED_COUNT:
        failure = {
            "schema": 1,
            "status": "geometry_eligibility_failure",
            "eligible_count": len(candidates),
            "required_count": SELECTED_COUNT,
            "candidate_pool_size": CANDIDATE_POOL_SIZE,
            "seed": SEED,
            "protocol_sha256": sha256(PROTOCOL),
            "geometry_preflight_sha256": sha256(PREFLIGHT),
            "directions_or_images_scored": False,
        }
        OUTPUT.write_text(json.dumps(failure, indent=2) + "\n",
                          encoding="utf-8", newline="\n")
        print(json.dumps(failure, indent=2))
        return

    VARIANTS.mkdir(parents=True)
    saved = []
    selected_directions = []
    for selected_index, row in enumerate(candidates):
        direction = row["direction"]
        epsilon = row["epsilon"]
        _, moved_rows = paired_ratio(points, faces, lines, vertex_line_indices,
                                     direction, epsilon)
        variant_paths = {}
        variant_hashes = {}
        ratios = {}
        for sign_name, moved in zip(("plus", "minus"), moved_rows):
            if not np.array_equal(moved[locked], points[locked]):
                raise ValueError("serialized variant moved a locked boundary vertex")
            if np.linalg.norm(moved - points, axis=1).max() > max_epsilon * 1.000001:
                raise ValueError("serialized variant exceeded the displacement cap")
            ratio = minimum_normal_ratio(points, moved, faces)
            if ratio < NORMAL_FLOOR:
                raise ValueError("serialized variant failed the normal floor")
            path = VARIANTS / f"d{selected_index:02d}" / sign_name / "mesh.obj"
            save_variant(lines, vertex_line_indices, points, moved, path)
            parsed_record = geometry_preflight.read_obj(path)
            parsed = np.asarray(parsed_record["vertices"], dtype=np.float64)
            parsed_faces = np.asarray(parsed_record["faces"], dtype=np.int64)
            if not np.array_equal(parsed_faces, faces):
                raise ValueError("serialized variant changed the face list")
            if not np.array_equal(parsed[locked], points[locked]):
                raise ValueError("serialized variant changed locked positions")
            parsed_ratio = minimum_normal_ratio(points, parsed, faces)
            if parsed_ratio < NORMAL_FLOOR:
                raise ValueError("reparsed OBJ failed the normal floor")
            variant_paths[sign_name] = path.relative_to(ROOT).as_posix()
            variant_hashes[sign_name] = sha256(path)
            ratios[sign_name] = parsed_ratio
        selected_directions.append(direction.astype(np.float32))
        saved.append({
            "selected_index": selected_index,
            "candidate_index": row["candidate_index"],
            "epsilon": epsilon,
            "epsilon_over_source_radius": epsilon / radius,
            "minimum_normal_ratio_after_serialization": ratios,
            "variant_paths": variant_paths,
            "variant_sha256": variant_hashes,
        })

    direction_array = np.stack(selected_directions).astype("<f4")
    direction_file = DATA / "directions.npy"
    np.save(direction_file, direction_array, allow_pickle=False)
    output = {
        "schema": 1,
        "status": "serialized_geometry_direction_pool_frozen",
        "asset": "crystalline_iceplant",
        "seed": SEED,
        "candidate_pool_size": CANDIDATE_POOL_SIZE,
        "selected_count": SELECTED_COUNT,
        "selected_original_candidate_indices": [row["candidate_index"] for row in candidates],
        "normal_floor": NORMAL_FLOOR,
        "maximum_displacement_over_source_radius": MAX_DISPLACEMENT_FACTOR,
        "minimum_epsilon_over_source_radius": MIN_EPSILON_FACTOR,
        "obj_serialization_digits": SERIALIZATION_DIGITS,
        "protocol_sha256": sha256(PROTOCOL),
        "geometry_preflight_sha256": sha256(PREFLIGHT),
        "base_mesh_sha256": sha256(BASE_MESH),
        "direction_file": direction_file.relative_to(ROOT).as_posix(),
        "direction_file_sha256": sha256(direction_file),
        "direction_array_shape": list(direction_array.shape),
        "locked_boundary_vertex_count": int(locked.sum()),
        "free_vertex_count": int((~locked).sum()),
        "directions_or_images_scored": False,
        "directions": saved,
        "limits": [
            "geometry-only selection; no candidate render or quality loss was inspected",
            "locks one-face cut boundaries only, not shared multi-cut DAG identities",
        ],
    }
    OUTPUT.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                      encoding="utf-8", newline="\n")
    print(json.dumps({
        "status": output["status"],
        "selected_count": SELECTED_COUNT,
        "eligible_original_candidates": output["selected_original_candidate_indices"],
        "locked_boundary_vertex_count": output["locked_boundary_vertex_count"],
        "direction_file_sha256": output["direction_file_sha256"],
        "receipt": OUTPUT.relative_to(ROOT).as_posix(),
    }, indent=2))


if __name__ == "__main__":
    main()

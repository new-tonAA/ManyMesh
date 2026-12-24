#!/usr/bin/env python3
"""High-resolution torus RSSC coarse-vs-locked seam quality prototype."""

import argparse
import json
import math
from pathlib import Path
import platform
import sys
import time

import numpy as np
from scipy.interpolate import CubicSpline

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "mmgeo"))

import compare_refinement_meshopt as cmp
import probe_vsie_local_simplification as local
import probe_rssc_two_patch_mesh as fan
from probe_refinement_support import require, sha256
from progressive_geometry_baseline import ProgressiveQEM

PROTOCOL = HERE / "REFINABLE_SEAM_SPLINE_COMPLEX_HIGH_RES_TORUS_PROTOCOL_20261224.md"
RESULT = ROOT / "out" / "rssc-high-res-torus-20261224.json"
GRID_MAJOR = 48
GRID_MINOR = 48
TARGET_FACES = 3072
SEAM_LEVELS = (12, 24, 48)
INNER_RING = 48
RENDER_DIRECTIONS = 24
RENDER_GRID = 32


def signed_volume(positions, faces):
    positions = np.asarray(positions, dtype=np.float64)
    faces = np.asarray(faces, dtype=np.int64)
    tri = positions[faces]
    return float(np.sum(np.einsum("ij,ij->i", tri[:, 0],
                                  np.cross(tri[:, 1], tri[:, 2]))) / 6.0)


def make_torus():
    major = 2.0 * np.pi * np.arange(GRID_MAJOR) / GRID_MAJOR
    minor = 2.0 * np.pi * np.arange(GRID_MINOR) / GRID_MINOR
    grid = np.zeros((GRID_MAJOR, GRID_MINOR, 3), dtype=np.float64)
    for ui, u in enumerate(major):
        for vi, v in enumerate(minor):
            radius = 1.0 + 0.25 * math.cos(v)
            grid[ui, vi] = [radius * math.cos(u), 0.25 * math.sin(v),
                            radius * math.sin(u)]
    faces = []
    for ui in range(GRID_MAJOR):
        for vi in range(GRID_MINOR):
            a = ui * GRID_MINOR + vi
            b = ((ui + 1) % GRID_MAJOR) * GRID_MINOR + vi
            c = ((ui + 1) % GRID_MAJOR) * GRID_MINOR + ((vi + 1) % GRID_MINOR)
            d = ui * GRID_MINOR + ((vi + 1) % GRID_MINOR)
            faces.append((a, b, c))
            faces.append((a, c, d))
    positions = grid.reshape(-1, 3)
    return grid, positions, np.asarray(faces, dtype=np.int64)


def periodic_spline(points):
    parameter = np.linspace(0.0, 1.0, len(points) + 1)
    values = np.vstack([points, points[0]])
    return CubicSpline(parameter, values, bc_type="periodic")


def seam_samples(spline, count):
    return np.asarray(spline(np.arange(count, dtype=np.float64) / float(count)),
                      dtype=np.float64)


def seam_error(spline, count):
    dense = np.asarray(spline(np.linspace(0.0, 1.0, fan.DENSE_SAMPLES)),
                       dtype=np.float64)
    return fan.point_to_closed_polyline_max(dense, seam_samples(spline, count))


def grid_band(grid, start_ring, end_ring):
    rings = list(range(start_ring, end_ring + 1))
    positions = np.asarray([
        [grid[ring, v] for v in range(GRID_MINOR)] for ring in rings
    ], dtype=np.float64).reshape(-1, 3)
    faces = []
    q = GRID_MINOR
    for row in range(len(rings) - 1):
        for v in range(q):
            a = row * q + v
            b = (row + 1) * q + v
            c = (row + 1) * q + (v + 1) % q
            d = row * q + (v + 1) % q
            faces.append([a, b, c])
            faces.append([a, c, d])
    left_ring = [v for v in range(q)]
    right_ring = [(len(rings) - 1) * q + v for v in range(q)]
    return positions, np.asarray(faces, dtype=np.int64), left_ring, right_ring


def simplify_band(local_positions, local_faces, target_faces):
    solver = ProgressiveQEM(local_positions, local_faces)
    actual = solver.advance(target_faces)
    alive_faces = [tuple(int(v) for v in tri)
                   for tri, alive in zip(solver.f, solver.alive) if alive]
    return solver.p, alive_faces, actual


def strip_faces(inner_ids, seam_ids):
    q = len(inner_ids)
    n = len(seam_ids)
    faces = []
    i = 0
    j = 0
    while i < q or j < n:
        if i >= q:
            faces.append((inner_ids[i % q], seam_ids[j % n],
                          seam_ids[(j + 1) % n]))
            j += 1
        elif j >= n:
            faces.append((inner_ids[i % q], seam_ids[j % n],
                          inner_ids[(i + 1) % q]))
            i += 1
        elif (i + 1) / q <= (j + 1) / n:
            faces.append((inner_ids[i % q], seam_ids[j % n],
                          inner_ids[(i + 1) % q]))
            i += 1
        else:
            faces.append((inner_ids[i % q], seam_ids[j % n],
                          seam_ids[(j + 1) % n]))
            j += 1
    require(len(faces) == q + n, "general zipper face count")
    return faces


def orient_faces(faces):
    faces = [list(face) for face in faces]
    edge_faces = {}
    for face_index, face in enumerate(faces):
        for a, b in zip(face, (face[1], face[2], face[0])):
            key = (int(min(a, b)), int(max(a, b)))
            edge_faces.setdefault(key, []).append(face_index)
    if any(len(rows) != 2 for rows in edge_faces.values()):
        return None
    visited = [False] * len(faces)
    for start in range(len(faces)):
        if visited[start]:
            continue
        visited[start] = True
        stack = [start]
        while stack:
            current = stack.pop()
            face = faces[current]
            for a, b in zip(face, (face[1], face[2], face[0])):
                key = (int(min(a, b)), int(max(a, b)))
                for neighbor in edge_faces[key]:
                    if neighbor == current:
                        continue
                    neighbor_face = faces[neighbor]
                    directed = [
                        (int(neighbor_face[i]), int(neighbor_face[(i + 1) % 3]))
                        for i in range(3)
                    ]
                    has_forward = (int(a), int(b)) in directed
                    has_reverse = (int(b), int(a)) in directed
                    if not (has_forward or has_reverse) or has_forward == has_reverse:
                        return None
                    if visited[neighbor]:
                        if has_forward:
                            return None
                        continue
                    if has_forward:
                        neighbor_face[1], neighbor_face[2] = neighbor_face[2], neighbor_face[1]
                    visited[neighbor] = True
                    stack.append(neighbor)
    return [tuple(face) for face in faces]


def compact_mesh(positions, faces):
    faces = [tuple(int(v) for v in face) for face in faces]
    used = sorted({v for face in faces for v in face})
    mapping = {old: new for new, old in enumerate(used)}
    compact_positions = np.asarray(positions, dtype=np.float64)[used]
    compact_faces = np.asarray([[mapping[v] for v in face] for face in faces],
                               dtype=np.int64)
    return compact_positions, compact_faces


def make_arm(grid, source_pos, source_faces, source_image, seam_splines, level):
    interior_target = (TARGET_FACES - 4 * (INNER_RING + level)) // 2
    require(interior_target * 2 + 4 * (INNER_RING + level) == TARGET_FACES,
            "exact face decomposition")
    specs = [("A", 1, 23, 0, 1), ("B", 25, 47, 1, 0)]
    vertices = []
    faces = []
    next_id = 0
    patch_data = {}
    for name, start_ring, end_ring, left_seam, right_seam in specs:
        local_positions, local_faces, left_ring, right_ring = grid_band(
            grid, start_ring, end_ring)
        solver_positions, alive_local_faces, actual_faces = simplify_band(
            local_positions, local_faces, interior_target)
        used = sorted({v for face in alive_local_faces for v in face})
        mapping = {local_id: next_id + index for index, local_id in enumerate(used)}
        next_id += len(used)
        for local_id in used:
            vertices.append(solver_positions[local_id].copy())
        for face in alive_local_faces:
            faces.append(tuple(mapping[v] for v in face))
        patch_data[name] = {
            "left": [mapping[v] for v in left_ring],
            "right": [mapping[v] for v in right_ring],
            "innerFaces": int(actual_faces),
            "interiorVertices": int(len(used)),
            "leftSeam": left_seam,
            "rightSeam": right_seam,
        }
    seam_ids = []
    for seam_index in range(2):
        points = seam_samples(seam_splines[seam_index], level)
        ids = list(range(next_id, next_id + len(points)))
        next_id += len(points)
        seam_ids.append(ids)
        vertices.extend(points)
    for name in ("A", "B"):
        data = patch_data[name]
        faces.extend(strip_faces(data["left"], seam_ids[data["leftSeam"]]))
        faces.extend(strip_faces(data["right"], seam_ids[data["rightSeam"]]))
    faces = orient_faces(faces)
    require(faces is not None, "orientable high-res RSSC cut")
    vertices = np.asarray(vertices, dtype=np.float64)
    volume = signed_volume(vertices, faces)
    source_volume = signed_volume(source_pos, source_faces)
    if volume * source_volume < 0.0:
        faces = [(a, c, b) for a, b, c in faces]
        volume = -volume
    compact_positions, compact_faces = compact_mesh(vertices, faces)
    audit = fan.mesh_audit(compact_positions, compact_faces)
    directions = local.vsie.fibonacci_directions(RENDER_DIRECTIONS)
    image = local.render_mesh(compact_positions, compact_faces, source_pos,
                              directions, RENDER_GRID)
    image_metrics = local.image_metrics(source_image, image)
    surface = cmp.surface_metrics(
        (source_pos, source_faces), (compact_positions, compact_faces),
        20000, 20261221)
    topology_ok = bool(
        audit["allEdgesTwo"] and audit["boundaryEdges"] == 0 and
        audit["nonManifoldEdges"] == 0 and audit["degenerateFaces"] == 0 and
        audit["uniqueFaces"] == audit["faces"] and
        audit["orientationConsistent"] and audit["eulerCharacteristic"] == 0)
    return {
        "seamLevel": int(level),
        "interiorTargetPerPatch": int(interior_target),
        "interiorFacesPerPatch": [patch_data["A"]["innerFaces"],
                                  patch_data["B"]["innerFaces"]],
        "stripFacesPerPatch": int(2 * (INNER_RING + level)),
        "seamVerticesPerLoop": int(level),
        "totalFaces": int(len(compact_faces)),
        "vertices": int(audit["vertices"]),
        "edges": int(audit["edges"]),
        "eulerCharacteristic": int(audit["eulerCharacteristic"]),
        "signedVolume": float(volume),
        "volumeRelativeError": float(abs(volume - source_volume) /
                                     max(abs(source_volume), 1e-30)),
        "audit": audit,
        "topologyOk": topology_ok,
        "image": image_metrics,
        "surface": surface,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULT)
    args = parser.parse_args()
    start = time.perf_counter()
    require(not args.output.exists(), "output receipt is create-only")
    grid, source_pos, source_faces = make_torus()
    source_volume = signed_volume(source_pos, source_faces)
    source_loops = [grid[0].copy(), grid[24].copy()]
    seam_splines = [periodic_spline(points) for points in source_loops]
    source_loop_residual = max(
        float(np.max(np.linalg.norm(
            seam_samples(seam_splines[index], 48) - source_loops[index], axis=1)))
        for index in range(2))
    level_errors = [{
        "level": int(level),
        "maxChordalError": max(
            seam_error(seam_splines[index], level) for index in range(2)),
    } for level in SEAM_LEVELS]
    directions = local.vsie.fibonacci_directions(RENDER_DIRECTIONS)
    source_image = local.render_mesh(source_pos, source_faces, source_pos,
                                     directions, RENDER_GRID)
    qem = ProgressiveQEM(source_pos, source_faces)
    qem_start = time.perf_counter()
    qem.advance(TARGET_FACES)
    qem_seconds = time.perf_counter() - qem_start
    qem_faces = [tuple(int(v) for v in tri)
                 for tri, alive in zip(qem.f, qem.alive) if alive]
    qem_compact_positions, qem_compact_faces = compact_mesh(qem.p, qem_faces)
    qem_audit = fan.mesh_audit(qem_compact_positions, qem_compact_faces)
    qem_image = local.render_mesh(qem.p, qem_faces, source_pos,
                                  directions, RENDER_GRID)
    qem_image_metrics = local.image_metrics(source_image, qem_image)
    qem_surface = cmp.surface_metrics(
        (source_pos, source_faces), (qem.p, np.asarray(qem_faces)),
        20000, 20261221)
    arms = []
    for level in SEAM_LEVELS:
        arm_start = time.perf_counter()
        arm = make_arm(grid, source_pos, source_faces, source_image,
                       seam_splines, level)
        arm["seconds"] = time.perf_counter() - arm_start
        arms.append(arm)
    reference = next(arm for arm in arms if arm["seamLevel"] == 48)
    comparisons = []
    for arm in arms:
        if arm["seamLevel"] == 48:
            continue
        mse_improvement = None if reference["image"]["mse"] <= 0 else (
            (reference["image"]["mse"] - arm["image"]["mse"]) /
            reference["image"]["mse"])
        psnr_gain = None
        if reference["image"]["psnr"] is not None and arm["image"]["psnr"] is not None:
            psnr_gain = arm["image"]["psnr"] - reference["image"]["psnr"]
        xor_ok = arm["image"]["silhouetteXor"] <= reference["image"]["silhouetteXor"]
        surface_ok = (
            arm["surface"]["chamfer_l1_mean"] <= reference["surface"]["chamfer_l1_mean"] and
            arm["surface"]["normal_consistency_absdot"] >=
            reference["surface"]["normal_consistency_absdot"])
        quality = (psnr_gain is not None and
                   (psnr_gain >= 0.5 or
                    (mse_improvement is not None and mse_improvement >= 0.10)))
        comparisons.append({
            "seamLevel": arm["seamLevel"],
            "psnrGainVs48": psnr_gain,
            "mseImprovementVs48": mse_improvement,
            "xorOk": bool(xor_ok),
            "surfaceOk": bool(surface_ok),
            "qualityPassVs48": bool(quality and xor_ok and surface_ok),
        })
    exact_faces = all(arm["totalFaces"] == TARGET_FACES for arm in arms)
    topology_ok = all(arm["topologyOk"] for arm in arms)
    source_seam_ok = source_loop_residual <= 1e-12
    coarse_pass = any(row["qualityPassVs48"] for row in comparisons)
    pass_gate = bool(exact_faces and topology_ok and source_seam_ok and coarse_pass)
    report = {
        "scope": "analytic 48x48 torus; RSSC coarse-vs-locked 3072-face two-patch cut",
        "protocol": str(PROTOCOL.relative_to(ROOT)),
        "protocolSha256": sha256(PROTOCOL),
        "scriptSha256": sha256(Path(__file__)),
        "settings": {
            "gridMajor": GRID_MAJOR,
            "gridMinor": GRID_MINOR,
            "targetFaces": TARGET_FACES,
            "seamLevels": list(SEAM_LEVELS),
            "innerRing": INNER_RING,
            "renderDirections": RENDER_DIRECTIONS,
            "renderGrid": RENDER_GRID,
        },
        "sourceFaces": int(len(source_faces)),
        "sourceSignedVolume": source_volume,
        "sourceLoopResidual": source_loop_residual,
        "levelErrors": level_errors,
        "qem": {
            "faces": int(len(qem_faces)),
            "seconds": qem_seconds,
            "audit": qem_audit,
            "image": qem_image_metrics,
            "surface": qem_surface,
        },
        "arms": arms,
        "comparisonsVsSeam48": comparisons,
        "checks": {
            "exactFaces": bool(exact_faces),
            "topologyOk": bool(topology_ok),
            "sourceSeamOk": bool(source_seam_ok),
            "coarseSeamQualityPass": bool(coarse_pass),
        },
        "pass": pass_gate,
        "decision": "pass_to_hierarchy_control" if pass_gate else "close_high_res_quality",
        "runtimeSeconds": time.perf_counter() - start,
        "platform": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "system": platform.platform(),
        },
    }
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps({
        "receipt": str(args.output),
        "sourceLoopResidual": source_loop_residual,
        "qem": qem_image_metrics,
        "arms": [{k: arm[k] for k in ("seamLevel", "totalFaces", "eulerCharacteristic", "topologyOk", "image", "seconds")} for arm in arms],
        "comparisons": comparisons,
        "checks": report["checks"],
        "pass": pass_gate,
    }, indent=2))


if __name__ == "__main__":
    main()

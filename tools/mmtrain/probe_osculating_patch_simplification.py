#!/usr/bin/env python3
"""Development prototype for Osculating Patch Simplification (OPS)."""

import argparse
import heapq
import json
import math
from pathlib import Path
import platform
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "mmgeo"))

import compare_refinement_meshopt as cmp
import probe_vsie_local_simplification as local
from probe_refinement_support import require, sha256
from progressive_geometry_baseline import ProgressiveQEM

CARD = HERE / "OSCULATING_PATCH_SIMPLIFICATION_CANDIDATE_CARD_20261224.md"
CAPTURE = ROOT / "out" / "filter-real-candidates" / "torus.json"
RESULT = ROOT / "out" / "ops-torus-20261224.json"
SOURCE_FACES = 1152
TARGET_FACES = 768
GAUSS_NEWTON_ITERATIONS = 8
TRUST_BOX_FRACTION = 0.25
MAX_SECONDS = 120.0
RENDER_DIRECTIONS = 24
RENDER_GRID = 32


def face_frames(positions, triangles):
    positions = np.asarray(positions, dtype=np.float64)
    triangles = np.asarray(triangles, dtype=np.int64)
    points = positions[triangles]
    cross = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    twice_area = np.linalg.norm(cross, axis=1)
    require(bool(np.all(twice_area > 1e-15)), "degenerate source face")
    normal = cross / twice_area[:, None]
    center = points.mean(axis=1)
    axis_index = np.argmin(np.abs(normal), axis=1)
    axis = np.zeros_like(normal)
    axis[np.arange(len(normal)), axis_index] = 1.0
    tangent = axis - normal * np.einsum("ij,ij->i", axis, normal)[:, None]
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    bitangent = np.cross(normal, tangent)
    return center, normal, tangent, bitangent, 0.5 * twice_area


def fit_face_patches(positions, triangles):
    positions = np.asarray(positions, dtype=np.float64)
    triangles = np.asarray(triangles, dtype=np.int64)
    center, normal, tangent, bitangent, area = face_frames(positions, triangles)
    vertex_neighbors = [set() for _ in range(len(positions))]
    for face in triangles:
        a, b, c = (int(face[0]), int(face[1]), int(face[2]))
        vertex_neighbors[a].update((b, c))
        vertex_neighbors[b].update((a, c))
        vertex_neighbors[c].update((a, b))
    coefficients = np.zeros((len(triangles), 6), dtype=np.float64)
    for face_index, face in enumerate(triangles):
        frontier = {int(face[0]), int(face[1]), int(face[2])}
        local_vertices = set(frontier)
        for _ in range(2):
            following = set()
            for vertex in frontier:
                following.update(vertex_neighbors[vertex])
            local_vertices.update(following)
            frontier = following
        indices = np.asarray(sorted(local_vertices), dtype=np.int64)
        delta = positions[indices] - center[face_index]
        u = delta @ tangent[face_index]
        v = delta @ bitangent[face_index]
        z = delta @ normal[face_index]
        design = np.column_stack([
            np.ones(len(indices)),
            u,
            v,
            0.5 * u * u,
            u * v,
            0.5 * v * v,
        ])
        solution, _, _, _ = np.linalg.lstsq(design, z, rcond=1e-8)
        if np.isfinite(solution).all():
            coefficients[face_index] = solution
    return {
        "center": center,
        "normal": normal,
        "tangent": tangent,
        "bitangent": bitangent,
        "area": area,
        "coefficients": coefficients,
    }


def oriented_mesh_audit(positions, faces):
    faces = np.asarray(faces, dtype=np.int64)
    edges = {}
    directed = {}
    for a, b, c in faces:
        for u, v in ((a, b), (b, c), (c, a)):
            key = (int(min(u, v)), int(max(u, v)))
            edges[key] = edges.get(key, 0) + 1
            directed[(int(u), int(v))] = directed.get((int(u), int(v)), 0) + 1
    orientation_ok = True
    for (a, b), count in edges.items():
        if count != 2:
            continue
        if directed.get((a, b), 0) != 1 or directed.get((b, a), 0) != 1:
            orientation_ok = False
            break
    tri = local.face_arrays(positions, faces)
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    twice_area = np.linalg.norm(cross, axis=1)
    edge_sq = (
        np.sum((tri[:, 1] - tri[:, 0]) ** 2, axis=1) +
        np.sum((tri[:, 2] - tri[:, 1]) ** 2, axis=1) +
        np.sum((tri[:, 0] - tri[:, 2]) ** 2, axis=1)
    )
    quality = np.divide(
        2.0 * math.sqrt(3.0) * twice_area, edge_sq,
        out=np.zeros_like(twice_area), where=edge_sq > 1e-30)
    return {
        "faces": int(len(faces)),
        "vertices": int(len(np.unique(faces))),
        "uniqueFaces": int(len({tuple(sorted(map(int, face))) for face in faces})),
        "boundaryEdges": int(sum(count == 1 for count in edges.values())),
        "nonManifoldEdges": int(sum(count > 2 for count in edges.values())),
        "degenerateFaces": int(np.sum(twice_area <= 1e-14)),
        "allEdgesTwo": bool(all(count == 2 for count in edges.values())),
        "orientationConsistent": bool(orientation_ok),
        "minFaceQuality": float(quality.min()) if len(quality) else 0.0,
        "minFaceArea": float(0.5 * twice_area.min()) if len(twice_area) else 0.0,
    }


class OsculatingPatchQEM(ProgressiveQEM):
    """ProgressiveQEM with area-weighted osculating-patch residual energy."""

    def __init__(self, positions, triangles):
        positions = np.asarray(positions, dtype=np.float64)
        triangles = np.asarray(triangles, dtype=np.int64)
        patches = fit_face_patches(positions, triangles)
        self.patch_center = patches["center"]
        self.patch_normal = patches["normal"]
        self.patch_tangent = patches["tangent"]
        self.patch_bitangent = patches["bitangent"]
        self.patch_coefficients = patches["coefficients"]
        self.patch_area = patches["area"]
        self.face_lists = [[] for _ in range(len(positions))]
        for face_index, face in enumerate(triangles):
            for vertex in face:
                self.face_lists[int(vertex)].append(int(face_index))
        self.gauss_newton_solves = 0
        super().__init__(positions, triangles)

    def accept(self, keep, remove):
        self.face_lists[keep] = self.face_lists[keep] + self.face_lists[remove]
        self.face_lists[remove] = []

    def energy_and_gradient(self, point, faces):
        if not faces:
            return 0.0, np.zeros(0), np.zeros((0, 3)), np.zeros(0)
        indices = np.asarray(faces, dtype=np.int64)
        centers = self.patch_center[indices]
        normals = self.patch_normal[indices]
        tangents = self.patch_tangent[indices]
        bitangents = self.patch_bitangent[indices]
        coefficients = self.patch_coefficients[indices]
        weights = self.patch_area[indices]
        delta = point[None, :] - centers
        u = np.einsum("ij,ij->i", delta, tangents)
        v = np.einsum("ij,ij->i", delta, bitangents)
        z = np.einsum("ij,ij->i", delta, normals)
        constant = coefficients[:, 0]
        linear_u = coefficients[:, 1]
        linear_v = coefficients[:, 2]
        quad_u = coefficients[:, 3]
        quad_uv = coefficients[:, 4]
        quad_v = coefficients[:, 5]
        height = (
            constant + linear_u * u + linear_v * v +
            0.5 * quad_u * u * u + quad_uv * u * v + 0.5 * quad_v * v * v
        )
        residual = z - height
        slope_u = linear_u + quad_u * u + quad_uv * v
        slope_v = linear_v + quad_uv * u + quad_v * v
        gradient = normals - slope_u[:, None] * tangents - slope_v[:, None] * bitangents
        energy = float(np.sum(weights * residual * residual))
        return energy, residual, gradient, weights

    def minimize_energy(self, faces, start, lower, upper, edge_length):
        self.gauss_newton_solves += 1
        point = np.clip(np.asarray(start, dtype=np.float64), lower, upper)
        for _ in range(GAUSS_NEWTON_ITERATIONS):
            energy, residual, gradient, weights = self.energy_and_gradient(point, faces)
            if not np.isfinite(energy):
                break
            hessian = np.einsum("i,ij,ik->jk", weights, gradient, gradient)
            right = -np.einsum("i,i,ij->j", weights, residual, gradient)
            trace = float(np.trace(hessian))
            if trace <= 1e-30:
                break
            hessian = hessian + (1e-10 * trace / 3.0) * np.eye(3)
            try:
                step = np.linalg.solve(hessian, right)
            except np.linalg.LinAlgError:
                break
            if not np.isfinite(step).all():
                break
            step_norm = float(np.linalg.norm(step))
            if step_norm > edge_length:
                step *= edge_length / step_norm
            following = np.clip(point + step, lower, upper)
            if np.linalg.norm(following - point) <= 1e-10 * max(edge_length, 1e-12):
                point = following
                break
            point = following
        energy, _, _, _ = self.energy_and_gradient(point, faces)
        return point, energy

    def push(self, u, v):
        u, v = sorted((int(u), int(v)))
        if u in self.locked or v in self.locked or not self.inc[u] or not self.inc[v]:
            return
        if len(self.inc[u] & self.inc[v]) != 2:
            return
        faces = self.face_lists[u] + self.face_lists[v]
        if not faces:
            return
        keep_position = self.p[u].copy()
        remove_position = self.p[v].copy()
        midpoint = 0.5 * (keep_position + remove_position)
        edge_length = float(np.linalg.norm(remove_position - keep_position))
        if edge_length <= 1e-14:
            return
        margin = TRUST_BOX_FRACTION * edge_length
        lower = np.minimum(keep_position, remove_position) - margin
        upper = np.maximum(keep_position, remove_position) + margin
        candidates = [keep_position, remove_position, midpoint]
        optimized, _ = self.minimize_energy(
            faces, midpoint, lower, upper, edge_length)
        candidates.append(optimized)
        for index, point in enumerate(candidates):
            energy, _, _, _ = self.energy_and_gradient(point, faces)
            if not math.isfinite(energy):
                continue
            heapq.heappush(self.heap, (
                energy, u, v, int(self.versions[u]), int(self.versions[v]),
                index, tuple(float(x) for x in point)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULT)
    args = parser.parse_args()
    start = time.perf_counter()
    require(not args.output.exists(), "output receipt is create-only")
    capture = json.loads(CAPTURE.read_text())
    unit = capture["units"][0]
    source_pos = np.asarray(unit["positions"], dtype=np.float64)
    source_faces = np.asarray(unit["triangles"], dtype=np.int64)
    require(len(source_faces) == SOURCE_FACES and len(source_pos) == 576,
            "torus fixture")
    qem = ProgressiveQEM(source_pos, source_faces)
    qem_start = time.perf_counter()
    qem_faces = qem.advance(TARGET_FACES)
    qem_seconds = time.perf_counter() - qem_start
    qem_alive = [tuple(int(v) for v in tri) for tri, alive in zip(qem.f, qem.alive)
                 if alive]
    ops = OsculatingPatchQEM(source_pos, source_faces)
    ops_start = time.perf_counter()
    ops_faces = ops.advance(TARGET_FACES)
    ops_seconds = time.perf_counter() - ops_start
    ops_alive = [tuple(int(v) for v in tri) for tri, alive in zip(ops.f, ops.alive)
                 if alive]
    require(len(qem_alive) == TARGET_FACES, "QEM target face count")
    require(len(ops_alive) == TARGET_FACES, "OPS target face count")
    qem_audit = oriented_mesh_audit(qem.p, qem_alive)
    ops_audit = oriented_mesh_audit(ops.p, ops_alive)
    render_directions = local.vsie.fibonacci_directions(RENDER_DIRECTIONS)
    source_image = local.render_mesh(source_pos, source_faces, source_pos,
                                     render_directions, RENDER_GRID)
    qem_image = local.render_mesh(qem.p, qem_alive, source_pos,
                                  render_directions, RENDER_GRID)
    ops_image = local.render_mesh(ops.p, ops_alive, source_pos,
                                  render_directions, RENDER_GRID)
    qem_metrics = local.image_metrics(source_image, qem_image)
    ops_metrics = local.image_metrics(source_image, ops_image)
    qem_surface = cmp.surface_metrics(
        (source_pos, source_faces), (qem.p, np.asarray(qem_alive)),
        20000, 20261221)
    ops_surface = cmp.surface_metrics(
        (source_pos, source_faces), (ops.p, np.asarray(ops_alive)),
        20000, 20261221)
    mse_improvement = None if qem_metrics["mse"] <= 0 else (
        qem_metrics["mse"] - ops_metrics["mse"]) / qem_metrics["mse"]
    psnr_gain = None
    if qem_metrics["psnr"] is not None and ops_metrics["psnr"] is not None:
        psnr_gain = ops_metrics["psnr"] - qem_metrics["psnr"]
    topology_ok = all(
        audit["allEdgesTwo"] and audit["boundaryEdges"] == 0 and
        audit["nonManifoldEdges"] == 0 and audit["degenerateFaces"] == 0 and
        audit["uniqueFaces"] == audit["faces"] and
        audit["orientationConsistent"]
        for audit in (qem_audit, ops_audit))
    guard_ok = bool(
        ops_audit["orientationConsistent"] and
        ops_audit["minFaceQuality"] > 0.0 and
        ops_audit["minFaceArea"] > 1e-14)
    image_pass = (psnr_gain is not None and (psnr_gain >= 0.5 or
                  (mse_improvement is not None and mse_improvement >= 0.10)))
    xor_ok = ops_metrics["silhouetteXor"] <= qem_metrics["silhouetteXor"]
    surface_ok = (
        ops_surface["chamfer_l1_mean"] <= qem_surface["chamfer_l1_mean"] and
        ops_surface["normal_consistency_absdot"] >=
        qem_surface["normal_consistency_absdot"])
    time_ok = ops_seconds <= MAX_SECONDS
    pass_gate = bool(
        topology_ok and guard_ok and image_pass and xor_ok and surface_ok and
        time_ok and len(ops_alive) == TARGET_FACES)
    report = {
        "scope": "exposed torus fixture; second-order osculating-patch collapse energy and placement",
        "candidateCard": str(CARD.relative_to(ROOT)),
        "cardSha256": sha256(CARD),
        "scriptSha256": sha256(Path(__file__)),
        "inputs": {
            "capture": str(CAPTURE.relative_to(ROOT)),
            "captureSha256": sha256(CAPTURE),
        },
        "settings": {
            "sourceFaces": int(len(source_faces)),
            "targetFaces": TARGET_FACES,
            "gaussNewtonIterations": GAUSS_NEWTON_ITERATIONS,
            "trustBoxFraction": TRUST_BOX_FRACTION,
            "renderDirections": RENDER_DIRECTIONS,
            "renderGrid": RENDER_GRID,
        },
        "qem": {
            "faces": int(qem_faces),
            "alive": int(len(qem_alive)),
            "actions": len(qem.actions),
            "rejected": int(qem.rejected),
            "seconds": qem_seconds,
            "audit": qem_audit,
            "image": qem_metrics,
            "surface": qem_surface,
        },
        "ops": {
            "faces": int(ops_faces),
            "alive": int(len(ops_alive)),
            "actions": len(ops.actions),
            "rejected": int(ops.rejected),
            "gaussNewtonSolves": int(ops.gauss_newton_solves),
            "seconds": ops_seconds,
            "audit": ops_audit,
            "image": ops_metrics,
            "surface": ops_surface,
        },
        "comparison": {
            "imageMseImprovement": mse_improvement,
            "psnrGain": psnr_gain,
            "xorOk": xor_ok,
            "surfaceOk": surface_ok,
            "topologyOk": topology_ok,
            "guardOk": guard_ok,
            "timeOk": time_ok,
            "pass": pass_gate,
            "decision": "pass_to_second_asset" if pass_gate else "close_prototype",
        },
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
        "qem": qem_metrics,
        "ops": ops_metrics,
        "psnrGain": psnr_gain,
        "mseImprovement": mse_improvement,
        "topologyOk": topology_ok,
        "guardOk": guard_ok,
        "xorOk": xor_ok,
        "surfaceOk": surface_ok,
        "pass": pass_gate,
        "qemSeconds": qem_seconds,
        "opsSeconds": ops_seconds,
    }, indent=2))


if __name__ == "__main__":
    main()

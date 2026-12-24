#!/usr/bin/env python3
"""Development prototype for Area-Preserving Quadric Simplification (APQS)."""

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

CARD = HERE / "AREA_PRESERVING_QUADRIC_SIMPLIFICATION_CANDIDATE_CARD_20261224.md"
CAPTURE = ROOT / "out" / "filter-real-candidates" / "torus.json"
RESULT = ROOT / "out" / "apqs-torus-20261224.json"
SOURCE_FACES = 1152
TARGET_FACES = 768
SQP_ITERATIONS = 8
MAX_SECONDS = 120.0
RENDER_DIRECTIONS = 24
RENDER_GRID = 32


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


def surface_area(positions, faces):
    faces = np.asarray(faces, dtype=np.int64)
    if not len(faces):
        return 0.0
    tri = np.asarray(positions, dtype=np.float64)[faces]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    return float(0.5 * np.linalg.norm(cross, axis=1).sum())


class AreaPreservingQEM(ProgressiveQEM):
    """ProgressiveQEM with an exact local surface-area equality constraint."""

    def __init__(self, positions, triangles):
        self.constraint_evaluations = 0
        self.degenerate_constraints = 0
        self.failed_constraints = 0
        self.max_constraint_residual = 0.0
        super().__init__(positions, triangles)

    def local_area_forms(self, u, v):
        affected = sorted(self.inc[u] | self.inc[v])
        old_positions = self.p
        old_area = 0.0
        forms = []
        for face_index in affected:
            tri = self.f[face_index]
            old = old_positions[tri]
            old_cross = np.cross(old[1] - old[0], old[2] - old[0])
            old_area += 0.5 * float(np.linalg.norm(old_cross))
            new_tri = tri.copy()
            new_tri[new_tri == v] = u
            if len(set(int(x) for x in new_tri)) < 3:
                continue
            position = int(np.where(new_tri == u)[0][0])
            following = int(new_tri[(position + 1) % 3])
            preceding = int(new_tri[(position - 1) % 3])
            next_position = old_positions[following]
            previous_position = old_positions[preceding]
            vector = next_position - previous_position
            base = np.cross(next_position, previous_position)
            forms.append((vector, base))
        if not forms:
            return None, None
        vectors = np.asarray([row[0] for row in forms], dtype=np.float64)
        bases = np.asarray([row[1] for row in forms], dtype=np.float64)
        return old_area, (vectors, bases)

    def area_and_gradient(self, point, forms):
        vectors, bases = forms
        cross = bases + np.cross(point[None, :], vectors)
        norms = np.linalg.norm(cross, axis=1)
        if not np.isfinite(norms).all() or np.any(norms <= 1e-15):
            return None, None
        area = 0.5 * float(norms.sum())
        gradient = 0.5 * np.cross(vectors, cross / norms[:, None]).sum(axis=0)
        if not np.isfinite(gradient).all():
            return None, None
        return area, gradient

    def constrained_placement(self, Q, old_area, forms, edge_length):
        A = Q[:3, :3]
        b = Q[:3, 3]
        if not np.isfinite(A).all() or not np.isfinite(b).all():
            return None
        try:
            if np.linalg.cond(A) >= 1e10:
                return None
            x0 = np.linalg.solve(A, -b)
        except np.linalg.LinAlgError:
            return None
        if not np.isfinite(x0).all():
            return None
        point = x0.copy()
        tolerance = 1e-10 * max(1.0, abs(old_area))
        for _ in range(SQP_ITERATIONS):
            area, gradient = self.area_and_gradient(point, forms)
            if area is None:
                return None
            residual = old_area - area
            if abs(residual) <= tolerance:
                break
            try:
                z = np.linalg.solve(A, gradient)
            except np.linalg.LinAlgError:
                return None
            denominator = float(np.dot(gradient, z))
            if not math.isfinite(denominator) or denominator <= 1e-18:
                return None
            step = x0 - point
            multiplier = float((np.dot(gradient, step) - residual) / denominator)
            delta = step - multiplier * z
            if not np.isfinite(delta).all():
                return None
            step_norm = float(np.linalg.norm(delta))
            if step_norm > edge_length:
                delta *= edge_length / step_norm
            accepted = False
            alpha = 1.0
            for _ in range(4):
                candidate = point + alpha * delta
                candidate_area, _ = self.area_and_gradient(candidate, forms)
                if (candidate_area is not None and
                        abs(candidate_area - old_area) <= abs(residual) + 1e-15):
                    point = candidate
                    accepted = True
                    break
                alpha *= 0.5
            if not accepted:
                return None
        final_area, _ = self.area_and_gradient(point, forms)
        if final_area is None:
            return None
        residual = abs(final_area - old_area)
        if residual > 1e-8 * max(1.0, abs(old_area)):
            self.failed_constraints += 1
            return None
        return point, residual

    def push(self, u, v):
        u, v = sorted((int(u), int(v)))
        if u in self.locked or v in self.locked or not self.inc[u] or not self.inc[v]:
            return
        if len(self.inc[u] & self.inc[v]) != 2:
            return
        old_area, forms = self.local_area_forms(u, v)
        if old_area is None or old_area <= 1e-14:
            self.degenerate_constraints += 1
            return
        edge_length = float(np.linalg.norm(self.p[v] - self.p[u]))
        if edge_length <= 1e-14:
            return
        Q = self.q[u] + self.q[v]
        result = self.constrained_placement(Q, old_area, forms, edge_length)
        if result is None:
            return
        point, residual = result
        cost = float(np.r_[point, 1.0] @ Q @ np.r_[point, 1.0])
        if not math.isfinite(cost) or cost < -1e-8:
            self.degenerate_constraints += 1
            return
        self.constraint_evaluations += 1
        self.max_constraint_residual = max(self.max_constraint_residual, residual)
        heapq.heappush(self.heap, (
            max(0.0, cost), u, v, int(self.versions[u]), int(self.versions[v]),
            0, tuple(float(x) for x in point)))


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
    apqs = AreaPreservingQEM(source_pos, source_faces)
    apqs_start = time.perf_counter()
    apqs_faces = apqs.advance(TARGET_FACES)
    apqs_seconds = time.perf_counter() - apqs_start
    apqs_alive = [tuple(int(v) for v in tri) for tri, alive in zip(apqs.f, apqs.alive)
                  if alive]
    exact_count = bool(len(qem_alive) == TARGET_FACES and
                       len(apqs_alive) == TARGET_FACES)
    qem_audit = oriented_mesh_audit(qem.p, qem_alive)
    apqs_audit = oriented_mesh_audit(apqs.p, apqs_alive)
    source_area = surface_area(source_pos, source_faces)
    qem_area = surface_area(qem.p, qem_alive)
    apqs_area = surface_area(apqs.p, apqs_alive)
    render_directions = local.vsie.fibonacci_directions(RENDER_DIRECTIONS)
    source_image = local.render_mesh(source_pos, source_faces, source_pos,
                                     render_directions, RENDER_GRID)
    qem_image = local.render_mesh(qem.p, qem_alive, source_pos,
                                  render_directions, RENDER_GRID)
    apqs_image = local.render_mesh(apqs.p, apqs_alive, source_pos,
                                   render_directions, RENDER_GRID)
    qem_metrics = local.image_metrics(source_image, qem_image)
    apqs_metrics = local.image_metrics(source_image, apqs_image)
    qem_surface = cmp.surface_metrics(
        (source_pos, source_faces), (qem.p, np.asarray(qem_alive)),
        20000, 20261221)
    apqs_surface = cmp.surface_metrics(
        (source_pos, source_faces), (apqs.p, np.asarray(apqs_alive)),
        20000, 20261221)
    mse_improvement = None if qem_metrics["mse"] <= 0 else (
        qem_metrics["mse"] - apqs_metrics["mse"]) / qem_metrics["mse"]
    psnr_gain = None
    if qem_metrics["psnr"] is not None and apqs_metrics["psnr"] is not None:
        psnr_gain = apqs_metrics["psnr"] - qem_metrics["psnr"]
    topology_ok = all(
        audit["allEdgesTwo"] and audit["boundaryEdges"] == 0 and
        audit["nonManifoldEdges"] == 0 and audit["degenerateFaces"] == 0 and
        audit["uniqueFaces"] == audit["faces"] and
        audit["orientationConsistent"]
        for audit in (qem_audit, apqs_audit))
    guard_ok = bool(
        apqs_audit["orientationConsistent"] and
        apqs_audit["minFaceQuality"] > 0.0 and
        apqs_audit["minFaceArea"] > 1e-14)
    area_error = abs(apqs_area - source_area)
    area_relative_error = (area_error / abs(source_area)
                           if abs(source_area) > 1e-30 else None)
    area_ok = bool(area_relative_error is not None and
                   area_relative_error <= 1e-7)
    image_pass = (exact_count and psnr_gain is not None and
                  (psnr_gain >= 0.5 or
                   (mse_improvement is not None and mse_improvement >= 0.10)))
    xor_ok = apqs_metrics["silhouetteXor"] <= qem_metrics["silhouetteXor"]
    surface_ok = (
        apqs_surface["chamfer_l1_mean"] <= qem_surface["chamfer_l1_mean"] and
        apqs_surface["normal_consistency_absdot"] >=
        qem_surface["normal_consistency_absdot"])
    time_ok = apqs_seconds <= MAX_SECONDS
    pass_gate = bool(
        exact_count and topology_ok and guard_ok and area_ok and image_pass and
        xor_ok and surface_ok and time_ok)
    report = {
        "scope": "exposed closed torus fixture; local surface-area-preserving QEM placement",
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
            "sqpIterations": SQP_ITERATIONS,
            "renderDirections": RENDER_DIRECTIONS,
            "renderGrid": RENDER_GRID,
            "constraint": "local surface area equality",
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
            "surfaceArea": qem_area,
            "cauchyMeanProjectedArea": qem_area / 4.0,
        },
        "apqs": {
            "faces": int(apqs_faces),
            "alive": int(len(apqs_alive)),
            "actions": len(apqs.actions),
            "rejected": int(apqs.rejected),
            "constraintEvaluations": int(apqs.constraint_evaluations),
            "degenerateConstraints": int(apqs.degenerate_constraints),
            "failedConstraints": int(apqs.failed_constraints),
            "maxConstraintResidual": float(apqs.max_constraint_residual),
            "seconds": apqs_seconds,
            "audit": apqs_audit,
            "image": apqs_metrics,
            "surface": apqs_surface,
            "surfaceArea": apqs_area,
            "cauchyMeanProjectedArea": apqs_area / 4.0,
        },
        "comparison": {
            "imageMseImprovement": mse_improvement,
            "psnrGain": psnr_gain,
            "exactCount": exact_count,
            "xorOk": xor_ok,
            "surfaceOk": surface_ok,
            "topologyOk": topology_ok,
            "guardOk": guard_ok,
            "areaOk": area_ok,
            "sourceSurfaceArea": source_area,
            "areaError": area_error,
            "areaRelativeError": area_relative_error,
            "sourceCauchyMeanProjectedArea": source_area / 4.0,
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
        "apqs": apqs_metrics,
        "psnrGain": psnr_gain,
        "mseImprovement": mse_improvement,
        "exactCount": exact_count,
        "topologyOk": topology_ok,
        "guardOk": guard_ok,
        "areaOk": area_ok,
        "areaRelativeError": area_relative_error,
        "xorOk": xor_ok,
        "surfaceOk": surface_ok,
        "pass": pass_gate,
        "qemSeconds": qem_seconds,
        "apqsSeconds": apqs_seconds,
    }, indent=2))


if __name__ == "__main__":
    main()

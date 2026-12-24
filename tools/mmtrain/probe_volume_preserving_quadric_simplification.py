#!/usr/bin/env python3
"""Development prototype for Volume-Preserving Quadric Simplification (VPQS)."""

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

CARD = HERE / "VOLUME_PRESERVING_QUADRIC_SIMPLIFICATION_CANDIDATE_CARD_20261224.md"
CAPTURE = ROOT / "out" / "filter-real-candidates" / "torus.json"
RESULT = ROOT / "out" / "vpqs-torus-20261224.json"
SOURCE_FACES = 1152
TARGET_FACES = 768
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


def signed_volume(positions, faces):
    faces = np.asarray(faces, dtype=np.int64)
    if not len(faces):
        return 0.0
    tri = np.asarray(positions, dtype=np.float64)[faces]
    return float(np.sum(np.einsum("ij,ij->i", tri[:, 0],
                                  np.cross(tri[:, 1], tri[:, 2]))) / 6.0)


def determinant_sum(positions, faces):
    tri = np.asarray(positions, dtype=np.float64)[np.asarray(faces, dtype=np.int64)]
    return float(np.sum(np.einsum("ij,ij->i", tri[:, 0],
                                  np.cross(tri[:, 1], tri[:, 2]))))


class VolumePreservingQEM(ProgressiveQEM):
    """ProgressiveQEM with an exact local signed-volume placement constraint."""

    def __init__(self, positions, triangles):
        self.constraint_evaluations = 0
        self.degenerate_constraints = 0
        self.max_constraint_residual = 0.0
        super().__init__(positions, triangles)

    def volume_constraint(self, u, v):
        affected = sorted(self.inc[u] | self.inc[v])
        shared = self.inc[u] & self.inc[v]
        if len(shared) != 2:
            return None, None
        old_sum = 0.0
        coefficient = np.zeros(3, dtype=np.float64)
        for face_index in affected:
            tri = self.f[face_index]
            old_tri = self.p[tri]
            old_sum += float(np.dot(old_tri[0], np.cross(old_tri[1], old_tri[2])))
            new_tri = tri.copy()
            new_tri[new_tri == v] = u
            if len(set(int(x) for x in new_tri)) < 3:
                continue
            position = int(np.where(new_tri == u)[0][0])
            if position == 0:
                coefficient += np.cross(self.p[new_tri[1]], self.p[new_tri[2]])
            elif position == 1:
                coefficient += np.cross(self.p[new_tri[2]], self.p[new_tri[0]])
            else:
                coefficient += np.cross(self.p[new_tri[0]], self.p[new_tri[1]])
        return coefficient, old_sum

    def push(self, u, v):
        u, v = sorted((int(u), int(v)))
        if u in self.locked or v in self.locked or not self.inc[u] or not self.inc[v]:
            return
        coefficient, old_sum = self.volume_constraint(u, v)
        if coefficient is None:
            return
        coefficient_norm = float(np.linalg.norm(coefficient))
        if coefficient_norm <= 1e-14:
            self.degenerate_constraints += 1
            return
        Q = self.q[u] + self.q[v]
        A = Q[:3, :3]
        b = Q[:3, 3]
        try:
            if np.linalg.cond(A) >= 1e10:
                self.degenerate_constraints += 1
                return
            unconstrained = np.linalg.solve(A, -b)
            z = np.linalg.solve(A, coefficient)
        except np.linalg.LinAlgError:
            self.degenerate_constraints += 1
            return
        denominator = float(np.dot(coefficient, z))
        if not math.isfinite(denominator) or denominator <= 1e-18:
            self.degenerate_constraints += 1
            return
        multiplier = float((np.dot(coefficient, unconstrained) - old_sum) /
                           denominator)
        target = unconstrained - multiplier * z
        residual = abs(float(np.dot(coefficient, target)) - old_sum)
        tolerance = 1e-8 * max(1.0, abs(old_sum),
                               coefficient_norm * float(np.linalg.norm(target)))
        if not np.isfinite(target).all() or residual > tolerance:
            self.degenerate_constraints += 1
            return
        h = np.r_[target, 1.0]
        cost = float(h @ Q @ h)
        if not math.isfinite(cost) or cost < -1e-8:
            self.degenerate_constraints += 1
            return
        self.constraint_evaluations += 1
        self.max_constraint_residual = max(self.max_constraint_residual, residual)
        heapq.heappush(self.heap, (
            max(0.0, cost), u, v, int(self.versions[u]), int(self.versions[v]),
            0, tuple(float(x) for x in target)))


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
    vpqs = VolumePreservingQEM(source_pos, source_faces)
    vpqs_start = time.perf_counter()
    vpqs_faces = vpqs.advance(TARGET_FACES)
    vpqs_seconds = time.perf_counter() - vpqs_start
    vpqs_alive = [tuple(int(v) for v in tri) for tri, alive in zip(vpqs.f, vpqs.alive)
                  if alive]
    exact_count = bool(len(qem_alive) == TARGET_FACES and
                       len(vpqs_alive) == TARGET_FACES)
    qem_audit = oriented_mesh_audit(qem.p, qem_alive)
    vpqs_audit = oriented_mesh_audit(vpqs.p, vpqs_alive)
    source_volume = signed_volume(source_pos, source_faces)
    qem_volume = signed_volume(qem.p, qem_alive)
    vpqs_volume = signed_volume(vpqs.p, vpqs_alive)
    render_directions = local.vsie.fibonacci_directions(RENDER_DIRECTIONS)
    source_image = local.render_mesh(source_pos, source_faces, source_pos,
                                     render_directions, RENDER_GRID)
    qem_image = local.render_mesh(qem.p, qem_alive, source_pos,
                                  render_directions, RENDER_GRID)
    vpqs_image = local.render_mesh(vpqs.p, vpqs_alive, source_pos,
                                   render_directions, RENDER_GRID)
    qem_metrics = local.image_metrics(source_image, qem_image)
    vpqs_metrics = local.image_metrics(source_image, vpqs_image)
    qem_surface = cmp.surface_metrics(
        (source_pos, source_faces), (qem.p, np.asarray(qem_alive)),
        20000, 20261221)
    vpqs_surface = cmp.surface_metrics(
        (source_pos, source_faces), (vpqs.p, np.asarray(vpqs_alive)),
        20000, 20261221)
    mse_improvement = None if qem_metrics["mse"] <= 0 else (
        qem_metrics["mse"] - vpqs_metrics["mse"]) / qem_metrics["mse"]
    psnr_gain = None
    if qem_metrics["psnr"] is not None and vpqs_metrics["psnr"] is not None:
        psnr_gain = vpqs_metrics["psnr"] - qem_metrics["psnr"]
    topology_ok = all(
        audit["allEdgesTwo"] and audit["boundaryEdges"] == 0 and
        audit["nonManifoldEdges"] == 0 and audit["degenerateFaces"] == 0 and
        audit["uniqueFaces"] == audit["faces"] and
        audit["orientationConsistent"]
        for audit in (qem_audit, vpqs_audit))
    guard_ok = bool(
        vpqs_audit["orientationConsistent"] and
        vpqs_audit["minFaceQuality"] > 0.0 and
        vpqs_audit["minFaceArea"] > 1e-14)
    volume_error = abs(vpqs_volume - source_volume)
    volume_relative_error = (volume_error / abs(source_volume)
                             if abs(source_volume) > 1e-30 else None)
    volume_ok = bool(volume_relative_error is not None and
                     volume_relative_error <= 1e-9)
    image_pass = (exact_count and psnr_gain is not None and
                  (psnr_gain >= 0.5 or
                   (mse_improvement is not None and mse_improvement >= 0.10)))
    xor_ok = vpqs_metrics["silhouetteXor"] <= qem_metrics["silhouetteXor"]
    surface_ok = (
        vpqs_surface["chamfer_l1_mean"] <= qem_surface["chamfer_l1_mean"] and
        vpqs_surface["normal_consistency_absdot"] >=
        qem_surface["normal_consistency_absdot"])
    time_ok = vpqs_seconds <= MAX_SECONDS
    pass_gate = bool(
        exact_count and topology_ok and guard_ok and volume_ok and image_pass and
        xor_ok and surface_ok and time_ok)
    report = {
        "scope": "exposed closed torus fixture; local signed-volume-preserving QEM collapse placement",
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
            "renderDirections": RENDER_DIRECTIONS,
            "renderGrid": RENDER_GRID,
            "constraint": "local signed determinant sum preserved exactly",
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
            "signedVolume": qem_volume,
        },
        "vpqs": {
            "faces": int(vpqs_faces),
            "alive": int(len(vpqs_alive)),
            "actions": len(vpqs.actions),
            "rejected": int(vpqs.rejected),
            "constraintEvaluations": int(vpqs.constraint_evaluations),
            "degenerateConstraints": int(vpqs.degenerate_constraints),
            "maxConstraintResidual": float(vpqs.max_constraint_residual),
            "seconds": vpqs_seconds,
            "audit": vpqs_audit,
            "image": vpqs_metrics,
            "surface": vpqs_surface,
            "signedVolume": vpqs_volume,
        },
        "comparison": {
            "imageMseImprovement": mse_improvement,
            "psnrGain": psnr_gain,
            "exactCount": exact_count,
            "xorOk": xor_ok,
            "surfaceOk": surface_ok,
            "topologyOk": topology_ok,
            "guardOk": guard_ok,
            "volumeOk": volume_ok,
            "sourceSignedVolume": source_volume,
            "volumeError": volume_error,
            "volumeRelativeError": volume_relative_error,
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
        "vpqs": vpqs_metrics,
        "psnrGain": psnr_gain,
        "mseImprovement": mse_improvement,
        "exactCount": exact_count,
        "topologyOk": topology_ok,
        "guardOk": guard_ok,
        "volumeOk": volume_ok,
        "volumeRelativeError": volume_relative_error,
        "xorOk": xor_ok,
        "surfaceOk": surface_ok,
        "pass": pass_gate,
        "qemSeconds": qem_seconds,
        "vpqsSeconds": vpqs_seconds,
    }, indent=2))


if __name__ == "__main__":
    main()

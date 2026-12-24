#!/usr/bin/env python3
"""Source-referenced VSIE local collapse priority prototype on the torus."""

import argparse
import heapq
import json
import math
from pathlib import Path
import platform
import sys
import time

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "mmgeo"))

import compare_refinement_meshopt as cmp
import probe_view_sphere_image_l2_exchange as vsie
import probe_vsie_local_simplification as local
from probe_refinement_support import require, sha256
from progressive_geometry_baseline import ProgressiveQEM

CARD = HERE / "SOURCE_AWARE_VSIE_LOCAL_CANDIDATE_CARD_20261224.md"
CAPTURE = ROOT / "out" / "filter-real-candidates" / "torus.json"
RESULT = ROOT / "out" / "source-aware-vsie-local-20261224.json"
TARGET_FACES = 768
LOCAL_DIRECTIONS = 12
LOCAL_GRID = 8
RENDER_DIRECTIONS = 24
RENDER_GRID = 32


def face_arrays(pos, faces):
    return np.asarray(pos, dtype=np.float64)[
        np.asarray(faces, dtype=np.int64)].reshape(len(faces), 3, 3)


def patch_energy_delta(source_pos, source_faces, old_pos, old_faces,
                       new_pos, new_faces, directions, grid, diagonal):
    """E(source,new) - E(source,old) over the view-sphere image model."""
    if not old_faces or not new_faces or not source_faces:
        return 1e9
    source_tri = face_arrays(source_pos, source_faces)
    old_tri = face_arrays(old_pos, old_faces)
    new_tri = face_arrays(new_pos, new_faces)
    total = 0.0
    for direction in directions:
        source_uv, source_depth, source_intensity = vsie.project_faces(
            source_tri, direction)
        old_uv, old_depth, old_intensity = vsie.project_faces(old_tri, direction)
        new_uv, new_depth, new_intensity = vsie.project_faces(new_tri, direction)
        uv_all = np.concatenate([source_uv, old_uv, new_uv], axis=0)
        low = uv_all.reshape(-1, 2).min(axis=0)
        high = uv_all.reshape(-1, 2).max(axis=0)
        span = high - low
        if span[0] <= 0.0 or span[1] <= 0.0:
            continue
        pad = 0.02 * max(float(span[0]), float(span[1]), 1e-12)
        low -= pad
        high += pad
        span = high - low
        if span[0] <= 0.0 or span[1] <= 0.0:
            continue
        xs = low[0] + (np.arange(grid) + 0.5) * span[0] / grid
        ys = low[1] + (np.arange(grid) + 0.5) * span[1] / grid
        px, py = np.meshgrid(xs, ys)
        image_source = local.raster_grid(
            source_uv, source_depth, source_intensity, px.ravel(), py.ravel(), grid)
        image_old = local.raster_grid(
            old_uv, old_depth, old_intensity, px.ravel(), py.ravel(), grid)
        image_new = local.raster_grid(
            new_uv, new_depth, new_intensity, px.ravel(), py.ravel(), grid)
        area = float(span[0] * span[1]) / (diagonal * diagonal)
        old_error = float(np.mean((image_old - image_source) ** 2))
        new_error = float(np.mean((image_new - image_source) ** 2))
        total += (new_error - old_error) * area
    return total / len(directions)


class SourceVSIEQEM(ProgressiveQEM):
    """ProgressiveQEM with a source-referenced VSIE collapse priority."""

    def __init__(self, positions, triangles, source_pos, source_faces,
                 directions, grid, diagonal):
        self.source_pos = np.asarray(source_pos, dtype=np.float64)
        self.source_faces = np.asarray(source_faces, dtype=np.int64)
        source_centers = face_arrays(self.source_pos, self.source_faces).mean(axis=1)
        self.source_tree = cKDTree(source_centers)
        self.vsie_directions = directions
        self.vsie_grid = grid
        self.vsie_diagonal = diagonal
        self.vsie_evaluations = 0
        super().__init__(positions, triangles)

    def edge_delta(self, u, v, target):
        affected = sorted(self.inc[u] | self.inc[v])
        old_faces = [tuple(int(x) for x in self.f[fi]) for fi in affected]
        new_faces = []
        for fi in affected:
            tri = self.f[fi].copy()
            tri[tri == v] = u
            if len(set(int(x) for x in tri)) == 3:
                new_faces.append(tuple(int(x) for x in tri))
        old_centers = face_arrays(self.p, old_faces).mean(axis=1)
        _, nearest = self.source_tree.query(old_centers, k=1)
        nearest = np.atleast_1d(nearest).astype(np.int64)
        source_patch = sorted({tuple(int(x) for x in self.source_faces[index])
                               for index in nearest})
        new_pos = self.p.copy()
        new_pos[u] = target
        self.vsie_evaluations += 1
        return patch_energy_delta(
            self.source_pos, source_patch, self.p, old_faces,
            new_pos, new_faces, self.vsie_directions, self.vsie_grid,
            self.vsie_diagonal)

    def push(self, u, v):
        u, v = sorted((int(u), int(v)))
        if u in self.locked or v in self.locked or not self.inc[u] or not self.inc[v]:
            return
        Q = self.q[u] + self.q[v]
        candidates = [(self.p[u] + self.p[v]) * 0.5]
        A = Q[:3, :3]
        if np.linalg.cond(A) < 1e10:
            target = np.linalg.solve(A, -Q[:3, 3])
            if np.isfinite(target).all():
                candidates.insert(0, target)
        target = None
        for point in candidates:
            if self.legal(u, v, point):
                target = point
                break
        if target is None:
            return
        cost = self.edge_delta(u, v, target)
        heapq.heappush(self.heap, (cost, u, v, int(self.versions[u]),
                                   int(self.versions[v]), 0, tuple(target)))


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
    require(len(source_faces) == 1152 and len(source_pos) == 576, "torus fixture")
    diagonal = float(np.linalg.norm(np.ptp(source_pos, axis=0)))
    directions = vsie.fibonacci_directions(LOCAL_DIRECTIONS)
    qem = ProgressiveQEM(source_pos, source_faces)
    qem_start = time.perf_counter()
    qem.advance(TARGET_FACES)
    qem_seconds = time.perf_counter() - qem_start
    qem_alive = [tuple(int(x) for x in tri) for tri, alive in zip(qem.f, qem.alive)
                 if alive]
    source_sim = SourceVSIEQEM(
        source_pos, source_faces, source_pos, source_faces,
        directions, LOCAL_GRID, diagonal)
    source_start = time.perf_counter()
    source_sim.advance(TARGET_FACES)
    source_seconds = time.perf_counter() - source_start
    source_alive = [tuple(int(x) for x in tri)
                    for tri, alive in zip(source_sim.f, source_sim.alive) if alive]
    require(len(qem_alive) == TARGET_FACES, "QEM target face count")
    require(len(source_alive) == TARGET_FACES, "source-aware target face count")
    qem_audit = local.audit_closed_mesh(source_pos, np.asarray(qem_alive))
    source_audit = local.audit_closed_mesh(source_pos, np.asarray(source_alive))
    render_directions = vsie.fibonacci_directions(RENDER_DIRECTIONS)
    source_image = local.render_mesh(source_pos, source_faces, source_pos,
                                     render_directions, RENDER_GRID)
    qem_image = local.render_mesh(qem.p, qem_alive, source_pos,
                                  render_directions, RENDER_GRID)
    source_aware_image = local.render_mesh(
        source_sim.p, source_alive, source_pos,
        render_directions, RENDER_GRID)
    qem_metrics = local.image_metrics(source_image, qem_image)
    source_metrics = local.image_metrics(source_image, source_aware_image)
    qem_surface = cmp.surface_metrics(
        (source_pos, source_faces), (qem.p, np.asarray(qem_alive)),
        20000, 20261221)
    source_surface = cmp.surface_metrics(
        (source_pos, source_faces), (source_sim.p, np.asarray(source_alive)),
        20000, 20261221)
    # The source-aware result is compared to QEM on image, silhouette, and surface.
    mse_improvement = None if qem_metrics["mse"] <= 0 else (
        qem_metrics["mse"] - source_metrics["mse"]) / qem_metrics["mse"]
    psnr_gain = None
    if qem_metrics["psnr"] is not None and source_metrics["psnr"] is not None:
        psnr_gain = source_metrics["psnr"] - qem_metrics["psnr"]
    topology_ok = all(
        audit["allEdgesTwo"] and audit["boundaryEdges"] == 0 and
        audit["nonManifoldEdges"] == 0 and audit["degenerateFaces"] == 0 and
        audit["uniqueFaces"] == audit["faces"]
        for audit in (qem_audit, source_audit))
    image_pass = (psnr_gain is not None and (psnr_gain >= 0.5 or
                  (mse_improvement is not None and mse_improvement >= 0.10)))
    xor_ok = source_metrics["silhouetteXor"] <= qem_metrics["silhouetteXor"]
    surface_ok = (source_surface["chamfer_l1_mean"] <= qem_surface["chamfer_l1_mean"] and
                  source_surface["normal_consistency_absdot"] >=
                  qem_surface["normal_consistency_absdot"])
    time_ok = source_seconds <= 300.0
    pass_gate = bool(topology_ok and image_pass and xor_ok and surface_ok and time_ok)
    report = {
        "scope": "exposed torus fixture; source-referenced VSIE local priority vs ProgressiveQEM",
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
            "localDirections": LOCAL_DIRECTIONS,
            "localGrid": LOCAL_GRID,
            "renderDirections": RENDER_DIRECTIONS,
            "renderGrid": RENDER_GRID,
            "sourcePatchMapping": "nearest source face centroid per affected current face",
            "placement": "first legal of QEM target, midpoint",
        },
        "qem": {
            "faces": len(qem_alive),
            "actions": len(qem.actions),
            "rejected": int(qem.rejected),
            "seconds": qem_seconds,
            "audit": qem_audit,
            "image": qem_metrics,
            "surface": qem_surface,
        },
        "sourceAware": {
            "faces": len(source_alive),
            "actions": len(source_sim.actions),
            "rejected": int(source_sim.rejected),
            "vsieEvaluations": int(source_sim.vsie_evaluations),
            "seconds": source_seconds,
            "audit": source_audit,
            "image": source_metrics,
            "surface": source_surface,
        },
        "comparison": {
            "imageMseImprovement": mse_improvement,
            "psnrGain": psnr_gain,
            "xorOk": xor_ok,
            "surfaceOk": surface_ok,
            "topologyOk": topology_ok,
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
        "sourceAware": source_metrics,
        "psnrGain": psnr_gain,
        "mseImprovement": mse_improvement,
        "topologyOk": topology_ok,
        "xorOk": xor_ok,
        "surfaceOk": surface_ok,
        "pass": pass_gate,
        "qemSeconds": qem_seconds,
        "sourceSeconds": source_seconds,
    }, indent=2))


if __name__ == "__main__":
    main()

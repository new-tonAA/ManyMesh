#!/usr/bin/env python3
"""Development VSIE-guided local edge-collapse prototype on the torus fixture.

This is a small legal-mesh prototype, not a production simplifier. It compares
the repository's ProgressiveQEM against a subclass whose queue priority is the
view-sphere image-L2 patch energy of a candidate collapse.
"""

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
import probe_view_sphere_image_l2_exchange as vsie
from probe_refinement_support import require, sha256
from progressive_geometry_baseline import ProgressiveQEM

CARD = HERE / "VSIE_LOCAL_SIMPLIFICATION_CANDIDATE_CARD_20261224.md"
CAPTURE = ROOT / "out" / "filter-real-candidates" / "torus.json"
RESULT = ROOT / "out" / "vsie-local-simplification-20261224.json"
TARGET_FACES = 768
LOCAL_DIRECTIONS = 16
LOCAL_GRID = 12
RENDER_DIRECTIONS = 24
RENDER_GRID = 32


def face_arrays(pos, faces):
    return np.asarray(pos, dtype=np.float64)[
        np.asarray(faces, dtype=np.int64)].reshape(len(faces), 3, 3)


def raster_grid(uv, depth, intensity, pixel_x, pixel_y, grid):
    p0 = uv[:, 0]
    p1 = uv[:, 1]
    p2 = uv[:, 2]
    e1 = p1 - p0
    e2 = p2 - p0
    denom = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    valid = np.abs(denom) > 1e-14
    safe = np.where(valid, denom, 1.0)
    qx = pixel_x[None, :] - p0[:, 0, None]
    qy = pixel_y[None, :] - p0[:, 1, None]
    b1 = (qx * e2[:, 1, None] - qy * e2[:, 0, None]) / safe[:, None]
    b2 = (e1[:, 0, None] * qy - e1[:, 1, None] * qx) / safe[:, None]
    b0 = 1.0 - b1 - b2
    inside = valid[:, None] & (b0 >= -1e-9) & (b1 >= -1e-9) & (b2 >= -1e-9)
    depths = (b0 * depth[:, 0, None] + b1 * depth[:, 1, None] +
              b2 * depth[:, 2, None])
    depths = np.where(inside, depths, -np.inf)
    front = np.argmax(depths, axis=0)
    hit = np.any(inside, axis=0)
    values = np.where(hit, intensity[front], 0.0)
    return values.reshape(grid, grid)


def patch_energy(pos_old, pos_new, old_faces, new_faces, directions, grid,
                 diagonal):
    """Local view-sphere image-L2 patch difference for one collapse."""
    tri_old = face_arrays(pos_old, old_faces)
    tri_new = face_arrays(pos_new, new_faces)
    old_uv, old_depth, old_intensity = [], [], []
    new_uv, new_depth, new_intensity = [], [], []
    for direction in directions:
        uv, depth, intensity = vsie.project_faces(tri_old, direction)
        old_uv.append(uv)
        old_depth.append(depth)
        old_intensity.append(intensity)
        uv, depth, intensity = vsie.project_faces(tri_new, direction)
        new_uv.append(uv)
        new_depth.append(depth)
        new_intensity.append(intensity)
    energy = 0.0
    for index in range(len(directions)):
        uv_all = np.concatenate([old_uv[index], new_uv[index]], axis=0)
        low = uv_all.reshape(-1, 2).min(axis=0)
        high = uv_all.reshape(-1, 2).max(axis=0)
        span = high - low
        pad = 0.02 * max(float(span[0]), float(span[1]), 1e-12)
        low -= pad
        high += pad
        span = high - low
        if span[0] <= 0.0 or span[1] <= 0.0:
            continue
        xs = low[0] + (np.arange(grid) + 0.5) * span[0] / grid
        ys = low[1] + (np.arange(grid) + 0.5) * span[1] / grid
        px, py = np.meshgrid(xs, ys)
        image_old = raster_grid(old_uv[index], old_depth[index],
                                old_intensity[index], px.ravel(), py.ravel(), grid)
        image_new = raster_grid(new_uv[index], new_depth[index],
                                new_intensity[index], px.ravel(), py.ravel(), grid)
        energy += float(np.mean((image_old - image_new) ** 2)) * (
            float(span[0] * span[1]) / (diagonal * diagonal))
    return energy / len(directions)


class VSIEQEM(ProgressiveQEM):
    """ProgressiveQEM with a VSIE local collapse priority."""

    def __init__(self, positions, triangles, directions, grid, diagonal):
        self.vsie_directions = directions
        self.vsie_grid = grid
        self.vsie_diagonal = diagonal
        self.vsie_evaluations = 0
        super().__init__(positions, triangles)

    def edge_vsie(self, u, v, target):
        affected = sorted(self.inc[u] | self.inc[v])
        old_faces = [tuple(self.f[fi]) for fi in affected]
        new_faces = []
        for fi in affected:
            tri = self.f[fi].copy()
            tri[tri == v] = u
            if len(set(int(x) for x in tri)) == 3:
                new_faces.append(tuple(int(x) for x in tri))
        pos_new = self.p.copy()
        pos_new[u] = target
        self.vsie_evaluations += 1
        return patch_energy(self.p, pos_new, old_faces, new_faces,
                            self.vsie_directions, self.vsie_grid,
                            self.vsie_diagonal)

    def push(self, u, v):
        u, v = sorted((int(u), int(v)))
        if u in self.locked or v in self.locked or not self.inc[u] or not self.inc[v]:
            return
        Q = self.q[u] + self.q[v]
        points = [self.p[u].copy(), self.p[v].copy(), (self.p[u] + self.p[v]) * 0.5]
        A = Q[:3, :3]
        if np.linalg.cond(A) < 1e10:
            target = np.linalg.solve(A, -Q[:3, 3])
            if np.isfinite(target).all():
                points.append(target)
        scored = []
        for index, point in enumerate(points):
            h = np.r_[point, 1.0]
            qem = max(0.0, float(h @ Q @ h))
            vsie_cost = self.edge_vsie(u, v, point)
            scored.append((vsie_cost, index, point, qem))
        vsie_cost, index, point, qem = min(scored, key=lambda row: (row[0], row[1]))
        heapq.heappush(self.heap, (vsie_cost, u, v, int(self.versions[u]),
                                   int(self.versions[v]), index, tuple(point)))


def render_mesh(pos, faces, source_pos, directions, grid):
    images = []
    for direction in directions:
        right, up = vsie.view_basis(direction)
        ref_uv = np.stack([source_pos @ right, source_pos @ up], axis=1)
        low = ref_uv.min(axis=0)
        high = ref_uv.max(axis=0)
        span = high - low
        pad = 0.02 * max(float(span[0]), float(span[1]), 1e-12)
        low -= pad
        high += pad
        span = high - low
        xs = low[0] + (np.arange(grid) + 0.5) * span[0] / grid
        ys = low[1] + (np.arange(grid) + 0.5) * span[1] / grid
        px, py = np.meshgrid(xs, ys)
        tri = face_arrays(pos, faces)
        uv, depth, intensity = vsie.project_faces(tri, direction)
        images.append(raster_grid(uv, depth, intensity,
                                  px.ravel(), py.ravel(), grid))
    return np.asarray(images, dtype=np.float64)


def audit_closed_mesh(pos, faces):
    faces = np.asarray(faces, dtype=np.int64)
    edges = {}
    for a, b, c in faces:
        for u, v in ((a, b), (b, c), (c, a)):
            key = (min(int(u), int(v)), max(int(u), int(v)))
            edges[key] = edges.get(key, 0) + 1
    return {
        "faces": int(len(faces)),
        "vertices": int(len(np.unique(faces))),
        "uniqueFaces": int(len({tuple(sorted(map(int, f))) for f in faces})),
        "boundaryEdges": int(sum(count == 1 for count in edges.values())),
        "nonManifoldEdges": int(sum(count > 2 for count in edges.values())),
        "degenerateFaces": int(sum(len(set(map(int, f))) < 3 for f in faces)),
        "allEdgesTwo": bool(all(count == 2 for count in edges.values())),
    }


def image_metrics(source_image, candidate_image):
    difference = source_image - candidate_image
    mse = float(np.mean(difference ** 2))
    psnr = None if mse <= 0.0 else float(-10.0 * math.log10(mse))
    xor = float(np.mean((source_image > 0.0) != (candidate_image > 0.0)))
    return {"mse": mse, "psnr": psnr, "silhouetteXor": xor}


def main():
    start = time.perf_counter()
    require(not RESULT.exists(), "output receipt is create-only")
    capture = json.loads(CAPTURE.read_text())
    unit = capture["units"][0]
    source_pos = np.asarray(unit["positions"], dtype=np.float64)
    source_faces = np.asarray(unit["triangles"], dtype=np.int64)
    require(len(source_faces) == 1152 and len(source_pos) == 576, "torus fixture")
    diagonal = float(np.linalg.norm(np.ptp(source_pos, axis=0)))
    local_directions = vsie.fibonacci_directions(LOCAL_DIRECTIONS)
    render_directions = vsie.fibonacci_directions(RENDER_DIRECTIONS)
    qem = ProgressiveQEM(source_pos, source_faces)
    qem_start = time.perf_counter()
    qem_faces = qem.advance(TARGET_FACES)
    qem_seconds = time.perf_counter() - qem_start
    qem_alive = [tuple(int(v) for v in tri) for tri, alive in zip(qem.f, qem.alive) if alive]
    vsie_sim = VSIEQEM(source_pos, source_faces, local_directions, LOCAL_GRID, diagonal)
    vsie_start = time.perf_counter()
    vsie_faces = vsie_sim.advance(TARGET_FACES)
    vsie_seconds = time.perf_counter() - vsie_start
    vsie_alive = [tuple(int(v) for v in tri) for tri, alive in zip(vsie_sim.f, vsie_sim.alive)
                  if alive]
    require(len(qem_alive) == TARGET_FACES, "QEM target face count")
    require(len(vsie_alive) == TARGET_FACES, "VSIE target face count")
    qem_audit = audit_closed_mesh(source_pos, qem_alive)
    vsie_audit = audit_closed_mesh(source_pos, vsie_alive)
    source_image = render_mesh(source_pos, source_faces, source_pos,
                               render_directions, RENDER_GRID)
    qem_image = render_mesh(qem.p, qem_alive, source_pos,
                            render_directions, RENDER_GRID)
    vsie_image = render_mesh(vsie_sim.p, vsie_alive, source_pos,
                             render_directions, RENDER_GRID)
    qem_image_metrics = image_metrics(source_image, qem_image)
    vsie_image_metrics = image_metrics(source_image, vsie_image)
    qem_surface = cmp.surface_metrics(
        (source_pos, source_faces), (source_pos, np.asarray(qem_alive)),
        20000, 20261221)
    vsie_surface = cmp.surface_metrics(
        (source_pos, source_faces), (source_pos, np.asarray(vsie_alive)),
        20000, 20261221)
    qem_mse = qem_image_metrics["mse"]
    vsie_mse = vsie_image_metrics["mse"]
    mse_improvement = None if qem_mse <= 0 else (qem_mse - vsie_mse) / qem_mse
    psnr_gain = None
    if qem_image_metrics["psnr"] is not None and vsie_image_metrics["psnr"] is not None:
        psnr_gain = vsie_image_metrics["psnr"] - qem_image_metrics["psnr"]
    topology_ok = all(
        audit["allEdgesTwo"] and audit["boundaryEdges"] == 0 and
        audit["nonManifoldEdges"] == 0 and audit["degenerateFaces"] == 0 and
        audit["uniqueFaces"] == audit["faces"]
        for audit in (qem_audit, vsie_audit))
    image_pass = (psnr_gain is not None and (psnr_gain >= 0.5 or
                  (mse_improvement is not None and mse_improvement >= 0.10)))
    xor_ok = vsie_image_metrics["silhouetteXor"] <= qem_image_metrics["silhouetteXor"]
    surface_ok = (vsie_surface["chamfer_l1_mean"] <= qem_surface["chamfer_l1_mean"] and
                  vsie_surface["normal_consistency_absdot"] >=
                  qem_surface["normal_consistency_absdot"])
    time_ok = (qem_seconds + vsie_seconds) <= 600.0
    pass_gate = bool(topology_ok and image_pass and xor_ok and surface_ok and time_ok)
    report = {
        "scope": "exposed torus fixture; VSIE local collapse priority vs ProgressiveQEM; no meshopt control yet",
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
            "shading": "32/255 + 223/255 * abs(n dot view)",
            "placement": "best VSIE among standard QEM placement points",
        },
        "qem": {
            "faces": int(qem_faces),
            "alive": int(len(qem_alive)),
            "actions": len(qem.actions),
            "rejected": int(qem.rejected),
            "seconds": qem_seconds,
            "audit": qem_audit,
            "image": qem_image_metrics,
            "surface": qem_surface,
        },
        "vsie": {
            "faces": int(vsie_faces),
            "alive": int(len(vsie_alive)),
            "actions": len(vsie_sim.actions),
            "rejected": int(vsie_sim.rejected),
            "vsieEvaluations": int(vsie_sim.vsie_evaluations),
            "seconds": vsie_seconds,
            "audit": vsie_audit,
            "image": vsie_image_metrics,
            "surface": vsie_surface,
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
    with RESULT.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps({
        "receipt": str(RESULT),
        "qem": qem_image_metrics,
        "vsie": vsie_image_metrics,
        "psnrGain": psnr_gain,
        "mseImprovement": mse_improvement,
        "topologyOk": topology_ok,
        "xorOk": xor_ok,
        "surfaceOk": surface_ok,
        "pass": pass_gate,
        "qemSeconds": qem_seconds,
        "vsieSeconds": vsie_seconds,
    }, indent=2))


if __name__ == "__main__":
    main()

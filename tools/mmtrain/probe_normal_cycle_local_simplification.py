#!/usr/bin/env python3
"""Development prototype for Normal-Cycle Local Simplification (NCLS)."""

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

CARD = HERE / "NORMAL_CYCLE_LOCAL_SIMPLIFICATION_CANDIDATE_CARD_20261224.md"
CAPTURE = ROOT / "out" / "filter-real-candidates" / "torus.json"
RESULT = ROOT / "out" / "ncls-torus-20261224.json"
SOURCE_FACES = 1152
TARGET_FACES = 768
NORMAL_SIGMA = 0.5
MAX_SECONDS = 120.0
RENDER_DIRECTIONS = 24
RENDER_GRID = 32


def face_geometry(positions, triangles):
    points = np.asarray(positions, dtype=np.float64)[np.asarray(triangles, dtype=np.int64)]
    cross = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    twice_area = np.linalg.norm(cross, axis=1)
    area = 0.5 * twice_area
    normal = cross / np.maximum(twice_area[:, None], 1e-30)
    center = points.mean(axis=1)
    return area, normal, center


def source_scales(positions, triangles):
    area, _, _ = face_geometry(positions, triangles)
    lengths = []
    for face in np.asarray(triangles, dtype=np.int64):
        for a, b in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0])):
            lengths.append(float(np.linalg.norm(positions[a] - positions[b])))
    return max(float(area.mean()), 1e-12), max(float(np.median(lengths)), 1e-12)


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


def unique_edges(triangles):
    result = set()
    for face in triangles:
        a, b, c = (int(face[0]), int(face[1]), int(face[2]))
        for u, v in ((a, b), (b, c), (c, a)):
            result.add((min(u, v), max(u, v)))
    return sorted(result)


def incidence_maps(triangles, alive):
    edge_rows = {}
    vertex_rows = {}
    for row, face in enumerate(triangles):
        if not alive[row]:
            continue
        a, b, c = (int(face[0]), int(face[1]), int(face[2]))
        for u, v in ((a, b), (b, c), (c, a)):
            edge = (min(u, v), max(u, v))
            edge_rows.setdefault(edge, []).append(row)
        for vertex in (a, b, c):
            vertex_rows.setdefault(vertex, []).append(row)
    return edge_rows, vertex_rows


def vertex_atom(vertex, triangles, alive, positions, normals, vertex_rows, scale):
    rows = [row for row in vertex_rows.get(vertex, []) if alive[row]]
    if not rows:
        return None
    angle_sum = 0.0
    normal_sum = np.zeros(3, dtype=np.float64)
    point = positions[vertex]
    for row in rows:
        face = triangles[row]
        local_index = int(np.where(face == vertex)[0][0])
        previous = face[(local_index - 1) % 3]
        following = face[(local_index + 1) % 3]
        first = positions[previous] - point
        second = positions[following] - point
        denominator = float(np.linalg.norm(first) * np.linalg.norm(second))
        if denominator <= 1e-30:
            return None
        cosine = float(np.clip(np.dot(first, second) / denominator, -1.0, 1.0))
        angle = math.acos(cosine)
        angle_sum += angle
        normal_sum += angle * normals[row]
    defect = 2.0 * math.pi - angle_sum
    normal_norm = float(np.linalg.norm(normal_sum))
    if normal_norm <= 1e-30 or abs(defect) <= 1e-14:
        return None
    return (
        float(defect) / scale,
        point.copy(),
        normal_sum / normal_norm,
    )


def edge_atom(edge, triangles, alive, positions, normals, area, edge_rows, scale):
    rows = [row for row in edge_rows.get(edge, []) if alive[row]]
    if len(rows) != 2:
        return None
    dot = float(np.clip(np.dot(normals[rows[0]], normals[rows[1]]), -1.0, 1.0))
    theta = math.acos(dot)
    if theta <= 1e-14:
        return None
    bisector = normals[rows[0]] + normals[rows[1]]
    norm = float(np.linalg.norm(bisector))
    if norm <= 1e-14:
        return None
    a, b = edge
    length = float(np.linalg.norm(positions[a] - positions[b]))
    if length <= 1e-14:
        return None
    return (
        length * theta / scale,
        0.5 * (positions[a] + positions[b]),
        bisector / norm,
    )


def atom_arrays(atoms):
    if not atoms:
        return (np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0))
    weights, positions, normals = zip(*atoms)
    return (
        np.asarray(weights, dtype=np.float64),
        np.asarray(positions, dtype=np.float64),
        np.asarray(normals, dtype=np.float64),
    )


def normal_cycle_energy(old_atoms, new_atoms, position_sigma):
    old_w, old_x, old_n = atom_arrays(old_atoms)
    new_w, new_x, new_n = atom_arrays(new_atoms)
    weights = np.concatenate([old_w, -new_w])
    positions = np.concatenate([old_x, new_x], axis=0)
    normals = np.concatenate([old_n, new_n], axis=0)
    if not len(weights):
        return 0.0
    delta = positions[:, None, :] - positions[None, :, :]
    distance_sq = np.einsum("ijk,ijk->ij", delta, delta)
    position_kernel = np.exp(-distance_sq / (2.0 * position_sigma * position_sigma))
    dot = np.clip(normals @ normals.T, -1.0, 1.0)
    normal_kernel = np.exp(-(1.0 - dot) / (NORMAL_SIGMA * NORMAL_SIGMA))
    energy = float(weights @ (position_kernel * normal_kernel) @ weights)
    return max(0.0, energy)


class NormalCycleQEM(ProgressiveQEM):
    """ProgressiveQEM with full local normal-cycle cost and placement."""

    def __init__(self, positions, triangles):
        self.face_scale, self.edge_scale = source_scales(
            np.asarray(positions, dtype=np.float64),
            np.asarray(triangles, dtype=np.int64))
        self.position_sigma = self.edge_scale
        self.normal_cycle_evaluations = 0
        self.max_combined_atoms = 0
        super().__init__(positions, triangles)

    def prepare_star(self, u, v):
        changed_ids = sorted(self.inc[u] | self.inc[v])
        changed_vertices = sorted({int(w) for fi in changed_ids for w in self.f[fi]})
        support_ids = sorted(set().union(*(self.inc[w] for w in changed_vertices)))
        row_of = {face_id: row for row, face_id in enumerate(support_ids)}
        changed_rows = np.asarray([row_of[face_id] for face_id in changed_ids], dtype=np.int64)
        old_triangles = self.f[support_ids].copy()
        old_alive = np.ones(len(support_ids), dtype=bool)
        old_area, old_normal, old_center = face_geometry(self.p, old_triangles)
        old_edge_rows, old_vertex_rows = incidence_maps(old_triangles, old_alive)
        old_changed_edges = unique_edges(old_triangles[changed_rows])
        old_atoms = []
        for row in changed_rows:
            old_atoms.append((
                float(old_area[row]) / self.face_scale,
                old_center[row].copy(),
                old_normal[row].copy(),
            ))
        for edge in old_changed_edges:
            atom = edge_atom(edge, old_triangles, old_alive, self.p,
                             old_normal, old_area, old_edge_rows, self.edge_scale)
            if atom is not None:
                old_atoms.append(atom)
        for vertex in changed_vertices:
            atom = vertex_atom(vertex, old_triangles, old_alive, self.p,
                               old_normal, old_vertex_rows, 1.0)
            if atom is not None:
                old_atoms.append(atom)
        return {
            "u": int(u),
            "v": int(v),
            "support_ids": support_ids,
            "changed_rows": changed_rows,
            "old_triangles": old_triangles,
            "old_area": old_area,
            "old_normal": old_normal,
            "old_center": old_center,
            "changed_vertices": changed_vertices,
            "old_atoms": old_atoms,
        }

    def candidate_atoms(self, data, point):
        u = data["u"]
        v = data["v"]
        support_ids = data["support_ids"]
        support_size = len(support_ids)
        positions = self.p.copy()
        positions[u] = point
        new_triangles = data["old_triangles"].copy()
        new_alive = np.ones(support_size, dtype=bool)
        changed_rows = data["changed_rows"]
        for row in changed_rows:
            face = new_triangles[row]
            if u in face or v in face:
                face[face == v] = u
                if len(set(int(x) for x in face)) < 3:
                    new_alive[row] = False
        new_area = data["old_area"].copy()
        new_normal = data["old_normal"].copy()
        new_center = data["old_center"].copy()
        live_changed_rows = np.asarray(
            [row for row in changed_rows if new_alive[row]], dtype=np.int64)
        if len(live_changed_rows):
            area, normal, center = face_geometry(positions, new_triangles[live_changed_rows])
            new_area[live_changed_rows] = area
            new_normal[live_changed_rows] = normal
            new_center[live_changed_rows] = center
        new_edge_rows, new_vertex_rows = incidence_maps(new_triangles, new_alive)
        new_changed_edges = unique_edges(new_triangles[live_changed_rows]) if len(
            live_changed_rows) else []
        new_atoms = []
        for row in live_changed_rows:
            new_atoms.append((
                float(new_area[row]) / self.face_scale,
                new_center[row].copy(),
                new_normal[row].copy(),
            ))
        for edge in new_changed_edges:
            atom = edge_atom(edge, new_triangles, new_alive, positions,
                             new_normal, new_area, new_edge_rows, self.edge_scale)
            if atom is not None:
                new_atoms.append(atom)
        new_vertices = sorted({u if vertex == v else vertex
                               for vertex in data["changed_vertices"]})
        for vertex in new_vertices:
            atom = vertex_atom(vertex, new_triangles, new_alive, positions,
                               new_normal, new_vertex_rows, 1.0)
            if atom is not None:
                new_atoms.append(atom)
        return new_atoms

    def push(self, u, v):
        u, v = sorted((int(u), int(v)))
        if u in self.locked or v in self.locked or not self.inc[u] or not self.inc[v]:
            return
        if len(self.inc[u] & self.inc[v]) != 2:
            return
        data = self.prepare_star(u, v)
        old_weights, old_positions, _ = atom_arrays(data["old_atoms"])
        mass = float(np.sum(np.abs(old_weights)))
        if mass > 1e-30:
            barycenter = (np.abs(old_weights)[:, None] * old_positions).sum(axis=0) / mass
        else:
            barycenter = 0.5 * (self.p[u] + self.p[v])
        candidates = [
            self.p[u].copy(),
            self.p[v].copy(),
            0.5 * (self.p[u] + self.p[v]),
            np.asarray(barycenter, dtype=np.float64),
        ]
        best = None
        for index, point in enumerate(candidates):
            if not np.isfinite(point).all():
                continue
            if not self.legal(u, v, point):
                continue
            new_atoms = self.candidate_atoms(data, point)
            energy = normal_cycle_energy(data["old_atoms"], new_atoms,
                                         self.position_sigma)
            self.normal_cycle_evaluations += 1
            self.max_combined_atoms = max(
                self.max_combined_atoms, len(data["old_atoms"]) + len(new_atoms))
            row = (energy, index, point)
            if best is None or (row[0], row[1]) < (best[0], best[1]):
                best = row
        if best is None:
            return
        energy, index, point = best
        heapq.heappush(self.heap, (energy, u, v, int(self.versions[u]),
                                   int(self.versions[v]), index,
                                   tuple(float(x) for x in point)))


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
    ncls = NormalCycleQEM(source_pos, source_faces)
    ncls_start = time.perf_counter()
    ncls_faces = ncls.advance(TARGET_FACES)
    ncls_seconds = time.perf_counter() - ncls_start
    ncls_alive = [tuple(int(v) for v in tri) for tri, alive in zip(ncls.f, ncls.alive)
                  if alive]
    require(len(qem_alive) == TARGET_FACES, "QEM target face count")
    require(len(ncls_alive) == TARGET_FACES, "NCLS target face count")
    qem_audit = oriented_mesh_audit(qem.p, qem_alive)
    ncls_audit = oriented_mesh_audit(ncls.p, ncls_alive)
    render_directions = local.vsie.fibonacci_directions(RENDER_DIRECTIONS)
    source_image = local.render_mesh(source_pos, source_faces, source_pos,
                                     render_directions, RENDER_GRID)
    qem_image = local.render_mesh(qem.p, qem_alive, source_pos,
                                  render_directions, RENDER_GRID)
    ncls_image = local.render_mesh(ncls.p, ncls_alive, source_pos,
                                   render_directions, RENDER_GRID)
    qem_metrics = local.image_metrics(source_image, qem_image)
    ncls_metrics = local.image_metrics(source_image, ncls_image)
    qem_surface = cmp.surface_metrics(
        (source_pos, source_faces), (qem.p, np.asarray(qem_alive)),
        20000, 20261221)
    ncls_surface = cmp.surface_metrics(
        (source_pos, source_faces), (ncls.p, np.asarray(ncls_alive)),
        20000, 20261221)
    mse_improvement = None if qem_metrics["mse"] <= 0 else (
        qem_metrics["mse"] - ncls_metrics["mse"]) / qem_metrics["mse"]
    psnr_gain = None
    if qem_metrics["psnr"] is not None and ncls_metrics["psnr"] is not None:
        psnr_gain = ncls_metrics["psnr"] - qem_metrics["psnr"]
    topology_ok = all(
        audit["allEdgesTwo"] and audit["boundaryEdges"] == 0 and
        audit["nonManifoldEdges"] == 0 and audit["degenerateFaces"] == 0 and
        audit["uniqueFaces"] == audit["faces"] and
        audit["orientationConsistent"]
        for audit in (qem_audit, ncls_audit))
    guard_ok = bool(
        ncls_audit["orientationConsistent"] and
        ncls_audit["minFaceQuality"] > 0.0 and
        ncls_audit["minFaceArea"] > 1e-14)
    image_pass = (psnr_gain is not None and (psnr_gain >= 0.5 or
                  (mse_improvement is not None and mse_improvement >= 0.10)))
    xor_ok = ncls_metrics["silhouetteXor"] <= qem_metrics["silhouetteXor"]
    surface_ok = (
        ncls_surface["chamfer_l1_mean"] <= qem_surface["chamfer_l1_mean"] and
        ncls_surface["normal_consistency_absdot"] >=
        qem_surface["normal_consistency_absdot"])
    time_ok = ncls_seconds <= MAX_SECONDS
    pass_gate = bool(
        topology_ok and guard_ok and image_pass and xor_ok and surface_ok and
        time_ok and len(ncls_alive) == TARGET_FACES)
    report = {
        "scope": "exposed torus fixture; full normal-cycle local edge-collapse priority and placement",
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
            "normalSigma": NORMAL_SIGMA,
            "positionSigmaMode": "median source edge length",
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
        "ncls": {
            "faces": int(ncls_faces),
            "alive": int(len(ncls_alive)),
            "actions": len(ncls.actions),
            "rejected": int(ncls.rejected),
            "normalCycleEvaluations": int(ncls.normal_cycle_evaluations),
            "maxCombinedAtoms": int(ncls.max_combined_atoms),
            "faceScale": float(ncls.face_scale),
            "edgeScale": float(ncls.edge_scale),
            "seconds": ncls_seconds,
            "audit": ncls_audit,
            "image": ncls_metrics,
            "surface": ncls_surface,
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
        "ncls": ncls_metrics,
        "psnrGain": psnr_gain,
        "mseImprovement": mse_improvement,
        "topologyOk": topology_ok,
        "guardOk": guard_ok,
        "xorOk": xor_ok,
        "surfaceOk": surface_ok,
        "pass": pass_gate,
        "qemSeconds": qem_seconds,
        "nclsSeconds": ncls_seconds,
    }, indent=2))


if __name__ == "__main__":
    main()

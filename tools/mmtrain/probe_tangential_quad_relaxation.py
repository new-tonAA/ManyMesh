#!/usr/bin/env python3
"""Minimal prototype: tangential raster-quad relaxation on QEM topology."""

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "mmgeo"))

import probe_endpoint_refinement as pe
import probe_view_sphere_image_l2_exchange as vsie
import probe_vsie_local_simplification as local
from probe_area_preserving_quadric_simplification import oriented_mesh_audit
from probe_raster_quad_cost_simplification import evaluate, compact_mesh
from probe_refinement_support import require, sha256
from progressive_geometry_baseline import ProgressiveQEM

CAPTURE = ROOT / "out" / "filter-real-candidates" / "torus.json"
RESULT = ROOT / "out" / "rqc-tangential-torus-20261224.json"
SOURCE_FACES = 1152
TARGET_FACES = 768
RENDER_DIRECTIONS = 24
RENDER_GRID = 32
ITERATIONS = 8
BASE_STEP = 0.5


def closest_point_on_mesh(points, source_pos, source_faces):
    tri = source_pos[np.asarray(source_faces, dtype=np.int64)]
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    ab = b - a
    ac = c - a
    normal = np.cross(ab, ac)
    normal_sq = np.einsum("ij,ij->i", normal, normal)
    out = np.empty_like(points)
    for index, point in enumerate(points):
        ap = point - a
        plane_t = np.einsum("ij,ij->i", ap, normal) / normal_sq
        projected = point - plane_t[:, None] * normal
        v2 = projected - a
        d00 = np.einsum("ij,ij->i", ab, ab)
        d01 = np.einsum("ij,ij->i", ab, ac)
        d11 = np.einsum("ij,ij->i", ac, ac)
        d20 = np.einsum("ij,ij->i", v2, ab)
        d21 = np.einsum("ij,ij->i", v2, ac)
        denom = d00 * d11 - d01 * d01
        v = (d11 * d20 - d01 * d21) / denom
        w = (d00 * d21 - d01 * d20) / denom
        u = 1.0 - v - w
        inside = (u >= -1e-9) & (v >= -1e-9) & (w >= -1e-9)
        best_q = projected.copy()
        best_d = np.where(inside,
                          np.einsum("ij,ij->i", point - projected, point - projected),
                          np.inf)
        for x, y in ((a, b), (b, c), (c, a)):
            edge = y - x
            edge_sq = np.einsum("ij,ij->i", edge, edge)
            t = np.clip(np.einsum("ij,ij->i", point - x, edge) / edge_sq, 0.0, 1.0)
            q = x + t[:, None] * edge
            d = np.einsum("ij,ij->i", point - q, point - q)
            better = d < best_d
            best_q = np.where(better[:, None], q, best_q)
            best_d = np.where(better, d, best_d)
        nearest = int(np.argmin(best_d))
        out[index] = best_q[nearest]
    return out


def unique_edges(faces):
    edges = set()
    for face in faces:
        a, b, c = (int(x) for x in face)
        for u, v in ((a, b), (b, c), (c, a)):
            edges.add((min(u, v), max(u, v)))
    return sorted(edges)


def triangle_quality(pos, faces):
    tri = pos[np.asarray(faces, dtype=np.int64)]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    twice_area = np.linalg.norm(cross, axis=1)
    edge_sq = (np.sum((tri[:, 1] - tri[:, 0]) ** 2, axis=1) +
               np.sum((tri[:, 2] - tri[:, 1]) ** 2, axis=1) +
               np.sum((tri[:, 0] - tri[:, 2]) ** 2, axis=1))
    quality = np.divide(2.0 * math.sqrt(3.0) * twice_area, edge_sq,
                        out=np.zeros_like(twice_area), where=edge_sq > 1e-30)
    return cross, quality


def tangential_relax(pos, faces, source_pos, source_faces, iterations=ITERATIONS,
                     base_step=BASE_STEP):
    pos, faces = compact_mesh(pos, faces)
    n = len(pos)
    neighbors = [set() for _ in range(n)]
    for a, b, c in faces:
        neighbors[a].update((b, c))
        neighbors[b].update((a, c))
        neighbors[c].update((a, b))
    edges = unique_edges(faces)
    history = []
    for iteration in range(iterations):
        target = pos.copy()
        for vertex in range(n):
            if neighbors[vertex]:
                target[vertex] = pos[sorted(neighbors[vertex])].mean(axis=0)
        old_cross, old_quality = triangle_quality(pos, faces)
        old_length = float(sum(np.linalg.norm(pos[a] - pos[b]) for a, b in edges))
        accepted = False
        for step in (base_step, base_step * 0.5, base_step * 0.25, base_step * 0.125):
            candidate = pos + step * (target - pos)
            candidate = closest_point_on_mesh(candidate, source_pos, source_faces)
            new_cross, new_quality = triangle_quality(candidate, faces)
            old_norm = np.linalg.norm(old_cross, axis=1)
            new_norm = np.linalg.norm(new_cross, axis=1)
            if np.any(new_norm <= 1e-15):
                continue
            dot = np.einsum("ij,ij->i", old_cross, new_cross)
            if np.any(dot < 0.1 * old_norm * new_norm):
                continue
            if np.any(new_quality < np.minimum(0.02, old_quality) - 1e-12):
                continue
            new_length = float(sum(
                np.linalg.norm(candidate[a] - candidate[b]) for a, b in edges))
            if new_length < old_length - 1e-12:
                pos = candidate
                history.append(dict(iteration=iteration, step=step,
                                    edgeLength=new_length, gain=old_length - new_length))
                accepted = True
                break
        if not accepted:
            break
    return pos, faces, history


def main():
    start = time.perf_counter()
    require(not RESULT.exists(), "output receipt is create-only")
    capture = json.loads(CAPTURE.read_text())
    unit = capture["units"][0]
    source_pos = np.asarray(unit["positions"], dtype=np.float64)
    source_faces = np.asarray(unit["triangles"], dtype=np.int64)
    require(len(source_faces) == SOURCE_FACES and len(source_pos) == 576, "torus fixture")
    directions = vsie.fibonacci_directions(RENDER_DIRECTIONS)
    source_image = local.render_mesh(source_pos, source_faces, source_pos, directions, RENDER_GRID)

    qem = ProgressiveQEM(source_pos, source_faces)
    qem_faces = qem.advance(TARGET_FACES)
    qem_alive = [tuple(int(v) for v in tri) for tri, alive in zip(qem.f, qem.alive) if alive]
    require(qem_faces == TARGET_FACES, "qem target")

    relaxed_pos, relaxed_faces, history = tangential_relax(
        qem.p, qem_alive, source_pos, source_faces)
    qem_eval = evaluate("qem", qem.p, qem_alive, source_pos, source_faces,
                        source_image, directions, RENDER_GRID)
    relax_eval = evaluate("tangential", relaxed_pos, relaxed_faces, source_pos,
                          source_faces, source_image, directions, RENDER_GRID)
    meshopt_response = pe.generate(source_pos, source_faces, [TARGET_FACES])[0]
    meshopt_faces = np.asarray(meshopt_response["indices"], dtype=np.int64).reshape(-1, 3).tolist()
    meshopt_eval = evaluate("meshopt", source_pos, meshopt_faces, source_pos,
                            source_faces, source_image, directions, RENDER_GRID)

    quad_gain_qem = (1.0 - relax_eval["projectedQuads"]["meanQuads"] /
                     qem_eval["projectedQuads"]["meanQuads"])
    quad_gain_meshopt = (1.0 - relax_eval["projectedQuads"]["meanQuads"] /
                         meshopt_eval["projectedQuads"]["meanQuads"])
    edge_gain = 1.0 - (relax_eval["edges"]["totalEdgeLength"] /
                       qem_eval["edges"]["totalEdgeLength"])
    psnr_delta = relax_eval["image"]["psnr"] - qem_eval["image"]["psnr"]
    xor_ok = relax_eval["image"]["silhouetteXor"] <= qem_eval["image"]["silhouetteXor"]
    surface_ok = (
        relax_eval["surface"]["chamfer_l1_mean"] <= qem_eval["surface"]["chamfer_l1_mean"] and
        relax_eval["surface"]["normal_consistency_absdot"] >=
        qem_eval["surface"]["normal_consistency_absdot"])
    topology_ok = bool(
        relax_eval["audit"]["allEdgesTwo"] and
        relax_eval["audit"]["orientationConsistent"] and
        relax_eval["audit"]["degenerateFaces"] == 0 and
        relax_eval["audit"]["uniqueFaces"] == relax_eval["faces"])
    guard_ok = bool(relax_eval["audit"]["minFaceQuality"] > 0.0)
    quad_ok = bool(quad_gain_qem >= 0.05 and quad_gain_meshopt >= 0.05)
    image_ok = bool(psnr_delta >= -0.25)
    pass_gate = bool(quad_ok and image_ok and xor_ok and surface_ok and topology_ok and guard_ok)
    report = dict(
        scope="exposed closed torus 1,152 -> 768; tangential raster-quad relaxation",
        scriptSha256=sha256(Path(__file__)),
        capture=str(CAPTURE.relative_to(ROOT)),
        captureSha256=sha256(CAPTURE),
        settings=dict(sourceFaces=SOURCE_FACES, targetFaces=TARGET_FACES,
                      directions=RENDER_DIRECTIONS, grid=RENDER_GRID,
                      iterations=ITERATIONS, baseStep=BASE_STEP),
        relaxationHistory=history,
        arms=dict(qem=qem_eval, tangential=relax_eval, meshopt=meshopt_eval),
        comparison=dict(
            quadGainVsQem=quad_gain_qem,
            quadGainVsMeshopt=quad_gain_meshopt,
            edgeLengthGainVsQem=edge_gain,
            psnrDeltaVsQem=psnr_delta,
            xorOk=xor_ok,
            surfaceOk=surface_ok,
            topologyOk=topology_ok,
            guardOk=guard_ok,
            quadOk=quad_ok,
            imageOk=image_ok,
            passGate=pass_gate,
            decision="continue_to_second_asset" if pass_gate else "close_prototype",
        ),
        runtimeSeconds=time.perf_counter() - start,
    )
    with RESULT.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps({
        "receipt": str(RESULT),
        "iterations": len(history),
        "qemQuads": qem_eval["projectedQuads"]["meanQuads"],
        "relaxQuads": relax_eval["projectedQuads"]["meanQuads"],
        "meshoptQuads": meshopt_eval["projectedQuads"]["meanQuads"],
        "qemEdge": qem_eval["edges"]["totalEdgeLength"],
        "relaxEdge": relax_eval["edges"]["totalEdgeLength"],
        "qemEdgeGap": qem_eval["edgeGapRatio"],
        "relaxEdgeGap": relax_eval["edgeGapRatio"],
        "qemPsnr": qem_eval["image"]["psnr"],
        "relaxPsnr": relax_eval["image"]["psnr"],
        "meshoptPsnr": meshopt_eval["image"]["psnr"],
        "quadGainVsQem": quad_gain_qem,
        "quadGainVsMeshopt": quad_gain_meshopt,
        "edgeLengthGainVsQem": edge_gain,
        "psnrDeltaVsQem": psnr_delta,
        "xorOk": xor_ok,
        "surfaceOk": surface_ok,
        "topologyOk": topology_ok,
        "guardOk": guard_ok,
        "passGate": pass_gate,
        "seconds": report["runtimeSeconds"],
    }, indent=2))


if __name__ == "__main__":
    main()

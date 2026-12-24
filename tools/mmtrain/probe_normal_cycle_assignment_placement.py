#!/usr/bin/env python3
"""Development prototype for Normal-Cycle Assignment Placement (NCAP)."""

import argparse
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
import probe_normal_cycle_ot_placement as otp
import probe_vsie_local_simplification as local
from probe_refinement_support import require, sha256
from progressive_geometry_baseline import ProgressiveQEM

CARD = HERE / "NORMAL_CYCLE_ASSIGNMENT_PLACEMENT_CANDIDATE_CARD_20261224.md"
CAPTURE = ROOT / "out" / "filter-real-candidates" / "torus.json"
RESULT = ROOT / "out" / "ncap-placement-20261224.json"
SOURCE_FACES = 1152
TARGET_FACES = 768
OUTER_ITERATIONS = 2
NORMAL_WEIGHT = 0.25
PLANE_ALPHA = 0.25
EDGE_BETA = 0.05
POSITION_GAMMA = 1e-6


def assignment_moments(source_pos, source_faces, target_pos, target_faces, diagonal):
    source_center, source_normal, source_area = otp.face_atoms(source_pos, source_faces)
    target_center, target_normal, target_area = otp.face_atoms(target_pos, target_faces)
    distance = np.sum(
        (source_center[:, None, :] - target_center[None, :, :]) ** 2, axis=2)
    normal_dot = np.einsum("ik,jk->ij", source_normal, target_normal)
    cost = distance / (diagonal * diagonal) + NORMAL_WEIGHT * (1.0 - normal_dot)
    nearest = np.argmin(cost, axis=1)
    assigned = []
    total_source = float(source_area.sum())
    for target_index in range(len(target_faces)):
        mask = nearest == target_index
        if not np.any(mask):
            assigned.append((0.0, np.zeros(3), np.zeros(3)))
            continue
        weights = source_area[mask]
        mass = float(weights.sum())
        center = (weights[:, None] * source_center[mask]).sum(axis=0) / mass
        normal = (weights[:, None] * source_normal[mask]).sum(axis=0)
        norm = float(np.linalg.norm(normal))
        if norm <= 1e-12:
            normal = target_normal[target_index]
        else:
            normal = normal / norm
        assigned.append((mass / total_source, center, normal))
    return assigned


def solve_qp(target_pos, target_faces, assigned, alpha, beta_relative, gamma_relative):
    target_faces = np.asarray(target_faces, dtype=np.int64)
    used = sorted({int(v) for face in target_faces for v in face})
    edges = {}
    for face in target_faces:
        for a, b in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0])):
            key = (int(min(a, b)), int(max(a, b)))
            edges[key] = edges.get(key, 0) + 1
    boundary = {v for (u, v), count in edges.items() if count == 1 for v in (u, v)}
    free = [v for v in used if v not in boundary]
    free_index = {v: index for index, v in enumerate(free)}
    n = len(free)
    h = np.zeros((3 * n, 3 * n), dtype=np.float64)
    rhs = np.zeros(3 * n, dtype=np.float64)
    masses = np.asarray([row[0] for row in assigned], dtype=np.float64)
    mean_mass = float(np.mean(masses)) if len(masses) else 1.0
    beta = beta_relative * mean_mass
    gamma = gamma_relative * mean_mass
    for v in free:
        index = 3 * free_index[v]
        h[index:index + 3, index:index + 3] += gamma * np.eye(3)
        rhs[index:index + 3] -= gamma * target_pos[v]
    for face_index, face in enumerate(target_faces):
        mass, target_center, target_normal = assigned[face_index]
        if mass <= 0.0:
            continue
        local = [int(v) for v in face]
        locked_sum = np.zeros(3, dtype=np.float64)
        for vertex in local:
            if vertex in boundary:
                locked_sum += target_pos[vertex]
        effective_target = target_center - locked_sum / 3.0
        for a, b in ((0, 1), (1, 2), (2, 0)):
            ai, bi = local[a], local[b]
            if ai in free_index and bi in free_index:
                ia = 3 * free_index[ai]
                ib = 3 * free_index[bi]
                h[ia:ia + 3, ib:ib + 3] += (mass / 9.0) * np.eye(3)
                h[ib:ib + 3, ia:ia + 3] += (mass / 9.0) * np.eye(3)
        plane_constant = float(target_normal @ target_center)
        plane_block = alpha * mass * np.outer(target_normal, target_normal)
        plane_rhs = alpha * mass * plane_constant * target_normal
        for ai in local:
            if ai in free_index:
                ia = 3 * free_index[ai]
                h[ia:ia + 3, ia:ia + 3] += (mass / 9.0) * np.eye(3)
                h[ia:ia + 3, ia:ia + 3] += plane_block
                rhs[ia:ia + 3] -= mass * effective_target / 3.0
                rhs[ia:ia + 3] -= plane_rhs
    for (u, v), count in edges.items():
        if count != 2:
            continue
        delta0 = target_pos[u] - target_pos[v]
        u_free, v_free = u in free_index, v in free_index
        if u_free and v_free:
            iu, iv = 3 * free_index[u], 3 * free_index[v]
            h[iu:iu + 3, iu:iu + 3] += beta * np.eye(3)
            h[iv:iv + 3, iv:iv + 3] += beta * np.eye(3)
            h[iu:iu + 3, iv:iv + 3] -= beta * np.eye(3)
            h[iv:iv + 3, iu:iu + 3] -= beta * np.eye(3)
            rhs[iu:iu + 3] -= beta * delta0
            rhs[iv:iv + 3] += beta * delta0
        elif u_free:
            iu = 3 * free_index[u]
            h[iu:iu + 3, iu:iu + 3] += beta * np.eye(3)
            rhs[iu:iu + 3] -= beta * (target_pos[v] + delta0)
        elif v_free:
            iv = 3 * free_index[v]
            h[iv:iv + 3, iv:iv + 3] += beta * np.eye(3)
            rhs[iv:iv + 3] += beta * (target_pos[u] - delta0)
    require(n > 0, "no free vertices")
    solution = np.linalg.solve(h, -rhs)
    require(bool(np.all(np.isfinite(solution))), "non-finite placement")
    out = target_pos.copy()
    for v, index in free_index.items():
        out[v] = solution[3 * index:3 * index + 3]
    return out, {"freeVertices": n, "boundaryVertices": len(boundary),
                 "edges": len(edges)}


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
    diagonal = float(np.linalg.norm(np.ptp(source_pos, axis=0)))
    qem = ProgressiveQEM(source_pos, source_faces)
    qem_start = time.perf_counter()
    qem.advance(TARGET_FACES)
    qem_seconds = time.perf_counter() - qem_start
    target_faces = np.asarray(
        [tuple(int(v) for v in tri) for tri, alive in zip(qem.f, qem.alive)
         if alive], dtype=np.int64)
    require(len(target_faces) == TARGET_FACES, "QEM target face count")
    initial_pos = qem.p.copy()
    positions = initial_pos.copy()
    iterations = []
    for iteration in range(OUTER_ITERATIONS):
        assigned = assignment_moments(
            source_pos, source_faces, positions, target_faces, diagonal)
        before = positions.copy()
        positions, placement = solve_qp(
            positions, target_faces, assigned, PLANE_ALPHA,
            EDGE_BETA, POSITION_GAMMA)
        iterations.append({
            "iteration": iteration,
            "assignedFaces": sum(1 for row in assigned if row[0] > 0),
            "placement": placement,
            "maxStep": float(np.linalg.norm(positions - before, axis=1).max()),
        })
    seconds = time.perf_counter() - start
    qem_audit = local.audit_closed_mesh(initial_pos, target_faces)
    ncap_audit = local.audit_closed_mesh(positions, target_faces)
    guards = otp.quality_guards(initial_pos, positions, target_faces)
    render_directions = local.vsie.fibonacci_directions(local.RENDER_DIRECTIONS)
    source_image = local.render_mesh(source_pos, source_faces, source_pos,
                                     render_directions, local.RENDER_GRID)
    qem_image = local.render_mesh(initial_pos, target_faces, source_pos,
                                  render_directions, local.RENDER_GRID)
    ncap_image = local.render_mesh(positions, target_faces, source_pos,
                                   render_directions, local.RENDER_GRID)
    qem_metrics = local.image_metrics(source_image, qem_image)
    ncap_metrics = local.image_metrics(source_image, ncap_image)
    qem_surface = cmp.surface_metrics(
        (source_pos, source_faces), (initial_pos, target_faces),
        20000, 20261221)
    ncap_surface = cmp.surface_metrics(
        (source_pos, source_faces), (positions, target_faces),
        20000, 20261221)
    mse_improvement = None if qem_metrics["mse"] <= 0 else (
        qem_metrics["mse"] - ncap_metrics["mse"]) / qem_metrics["mse"]
    psnr_gain = None
    if qem_metrics["psnr"] is not None and ncap_metrics["psnr"] is not None:
        psnr_gain = ncap_metrics["psnr"] - qem_metrics["psnr"]
    topology_ok = all(
        audit["allEdgesTwo"] and audit["boundaryEdges"] == 0 and
        audit["nonManifoldEdges"] == 0 and audit["degenerateFaces"] == 0 and
        audit["uniqueFaces"] == audit["faces"]
        for audit in (qem_audit, ncap_audit))
    image_pass = (psnr_gain is not None and (psnr_gain >= 0.5 or
                  (mse_improvement is not None and mse_improvement >= 0.10)))
    xor_ok = ncap_metrics["silhouetteXor"] <= qem_metrics["silhouetteXor"]
    surface_ok = (ncap_surface["chamfer_l1_mean"] <= qem_surface["chamfer_l1_mean"] and
                  ncap_surface["normal_consistency_absdot"] >=
                  qem_surface["normal_consistency_absdot"])
    guard_ok = guards["foldedFaces"] == 0 and guards["degenerateFaces"] == 0
    time_ok = seconds <= 120.0
    pass_gate = bool(topology_ok and image_pass and xor_ok and surface_ok and
                     guard_ok and time_ok)
    report = {
        "scope": "exposed torus fixture; fixed-topology NCAP placement from QEM topology",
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
            "outerIterations": OUTER_ITERATIONS,
            "normalWeight": NORMAL_WEIGHT,
            "planeAlpha": PLANE_ALPHA,
            "edgeBeta": EDGE_BETA,
            "positionGamma": POSITION_GAMMA,
            "renderDirections": local.RENDER_DIRECTIONS,
            "renderGrid": local.RENDER_GRID,
        },
        "qem": {
            "audit": qem_audit,
            "image": qem_metrics,
            "surface": qem_surface,
            "seconds": qem_seconds,
        },
        "ncap": {
            "audit": ncap_audit,
            "guards": guards,
            "image": ncap_metrics,
            "surface": ncap_surface,
            "iterations": iterations,
            "seconds": seconds,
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
        "ncap": ncap_metrics,
        "psnrGain": psnr_gain,
        "mseImprovement": mse_improvement,
        "guards": guards,
        "topologyOk": topology_ok,
        "xorOk": xor_ok,
        "surfaceOk": surface_ok,
        "pass": pass_gate,
        "seconds": seconds,
    }, indent=2))


if __name__ == "__main__":
    main()

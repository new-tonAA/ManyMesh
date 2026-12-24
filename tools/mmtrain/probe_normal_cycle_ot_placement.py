#!/usr/bin/env python3
"""Development prototype for Normal-Cycle OT Placement (NCOTP)."""

import argparse
import json
import math
from pathlib import Path
import platform
import sys
import time

import numpy as np
from scipy.special import logsumexp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "mmgeo"))

import compare_refinement_meshopt as cmp
from probe_refinement_support import require, sha256
from progressive_geometry_baseline import ProgressiveQEM
import probe_vsie_local_simplification as local

CARD = HERE / "NORMAL_CYCLE_OT_PLACEMENT_CANDIDATE_CARD_20261224.md"
CAPTURE = ROOT / "out" / "filter-real-candidates" / "torus.json"
RESULT = ROOT / "out" / "ncotp-placement-20261224-v2.json"
SOURCE_FACES = 1152
TARGET_FACES = 768
OUTER_ITERATIONS = 3
SINKHORN_ITERATIONS = 50
SINKHORN_EPSILON = 0.05
NORMAL_WEIGHT = 0.25
EDGE_BETA = 0.05
POSITION_GAMMA = 1e-6


def face_atoms(pos, faces):
    tri = local.face_arrays(pos, faces)
    a, b, c = tri.transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(cross, axis=1)
    require(bool(np.all(area > 1e-15)), "degenerate face atom")
    normal = cross / (2.0 * area[:, None])
    center = tri.mean(axis=1)
    return center, normal, area


def sinkhorn(cost, source_mass, target_mass, epsilon, iterations):
    log_k = -cost / epsilon
    log_a = np.log(source_mass)
    log_b = np.log(target_mass)
    f = np.zeros(len(source_mass), dtype=np.float64)
    g = np.zeros(len(target_mass), dtype=np.float64)
    for _ in range(iterations):
        f = epsilon * (log_a - logsumexp(log_k + g[None, :], axis=1))
        g = epsilon * (log_b - logsumexp(log_k + f[:, None], axis=0))
    log_p = (f[:, None] + g[None, :] - cost) / epsilon
    p = np.exp(log_p)
    col = p.sum(axis=0)
    require(bool(np.all(col > 1e-12)), "empty Sinkhorn column")
    # Preserve normalized target mass exactly after finite iterations.
    p *= target_mass[None, :] / col[None, :]
    return p, {
        "rowResidual": float(np.max(np.abs(p.sum(axis=1) - source_mass))),
        "colResidual": float(np.max(np.abs(p.sum(axis=0) - target_mass))),
    }


def build_atom_cost(source_pos, source_faces, target_pos, target_faces, diagonal):
    source_center, source_normal, source_area = face_atoms(source_pos, source_faces)
    target_center, target_normal, target_area = face_atoms(target_pos, target_faces)
    position = np.sum(
        (source_center[:, None, :] - target_center[None, :, :]) ** 2, axis=2)
    normal = 1.0 - np.einsum("ik,jk->ij", source_normal, target_normal)
    cost = position / (diagonal * diagonal) + NORMAL_WEIGHT * normal
    return {
        "cost": cost,
        "sourceCenter": source_center,
        "sourceNormal": source_normal,
        "sourceArea": source_area,
        "targetCenter": target_center,
        "targetNormal": target_normal,
        "targetArea": target_area,
    }


def solve_placement(target_pos, target_faces, target_center):
    """Solve the centroid + edge + prior quadratic for free target vertices."""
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
    masses = np.asarray(target_center[1], dtype=np.float64)
    mean_mass = float(np.mean(masses))
    gamma = POSITION_GAMMA * mean_mass
    for v in free:
        index = 3 * free_index[v]
        h[index:index + 3, index:index + 3] += gamma * np.eye(3)
        rhs[index:index + 3] -= gamma * target_pos[v]
    target_centers = target_center[0]
    for face_index, face in enumerate(target_faces):
        mass = float(masses[face_index])
        local = [int(v) for v in face]
        locked_sum = np.zeros(3, dtype=np.float64)
        for vertex in local:
            if vertex in boundary:
                locked_sum += target_pos[vertex]
        effective_target = target_centers[face_index] - locked_sum / 3.0
        for a, b in ((0, 1), (1, 2), (2, 0)):
            ai, bi = local[a], local[b]
            if ai in free_index and bi in free_index:
                ia = 3 * free_index[ai]
                ib = 3 * free_index[bi]
                h[ia:ia + 3, ib:ib + 3] += (mass / 9.0) * np.eye(3)
                h[ib:ib + 3, ia:ia + 3] += (mass / 9.0) * np.eye(3)
        for ai in local:
            if ai in free_index:
                ia = 3 * free_index[ai]
                h[ia:ia + 3, ia:ia + 3] += (mass / 9.0) * np.eye(3)
                rhs[ia:ia + 3] -= mass * effective_target / 3.0
    beta = EDGE_BETA * mean_mass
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
    return out, {
        "freeVertices": n,
        "boundaryVertices": len(boundary),
        "edges": len(edges),
    }


def quality_guards(original_pos, new_pos, faces):
    old_tri = local.face_arrays(original_pos, faces)
    new_tri = local.face_arrays(new_pos, faces)
    old_cross = np.cross(old_tri[:, 1] - old_tri[:, 0],
                         old_tri[:, 2] - old_tri[:, 0])
    new_cross = np.cross(new_tri[:, 1] - new_tri[:, 0],
                         new_tri[:, 2] - new_tri[:, 0])
    old_area = np.linalg.norm(old_cross, axis=1)
    new_area = np.linalg.norm(new_cross, axis=1)
    dot = np.einsum("ij,ij->i", old_cross, new_cross)
    denom = old_area * new_area
    cosine = np.divide(dot, denom, out=np.zeros_like(dot), where=denom > 0)
    displacement = np.linalg.norm(new_pos - original_pos, axis=1)
    return {
        "minOrientationCosine": float(cosine.min()),
        "minAreaRatio": float((new_area / np.where(old_area > 0, old_area, 1.0)).min()),
        "maxAreaRatio": float((new_area / np.where(old_area > 0, old_area, 1.0)).max()),
        "foldedFaces": int(np.sum(dot <= 0.0)),
        "degenerateFaces": int(np.sum(new_area <= 1e-14)),
        "maxDisplacement": float(displacement.max()),
    }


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
        [tuple(int(v) for v in tri) for tri, alive in zip(qem.f, qem.alive) if alive],
        dtype=np.int64)
    require(len(target_faces) == TARGET_FACES, "QEM target face count")
    initial_pos = qem.p.copy()
    positions = initial_pos.copy()
    iterations = []
    for iteration in range(OUTER_ITERATIONS):
        data = build_atom_cost(source_pos, source_faces, positions, target_faces,
                               diagonal)
        source_mass = data["sourceArea"] / data["sourceArea"].sum()
        target_mass = data["targetArea"] / data["targetArea"].sum()
        plan, sinkhorn_stats = sinkhorn(
            data["cost"], source_mass, target_mass,
            SINKHORN_EPSILON, SINKHORN_ITERATIONS)
        target_centers = (plan.T @ data["sourceCenter"]) / target_mass[:, None]
        before = positions.copy()
        positions, placement_stats = solve_placement(
            positions, target_faces, (target_centers, target_mass))
        iterations.append({
            "iteration": iteration,
            "beforeCostMean": float(np.sum(
                plan * data["cost"]).astype(float)),
            "sinkhorn": sinkhorn_stats,
            "placement": placement_stats,
            "maxStep": float(np.linalg.norm(positions - before, axis=1).max()),
        })
    ncotp_seconds = time.perf_counter() - start
    source_audit = local.audit_closed_mesh(source_pos, source_faces)
    qem_audit = local.audit_closed_mesh(initial_pos, target_faces)
    ncotp_audit = local.audit_closed_mesh(positions, target_faces)
    guards = quality_guards(initial_pos, positions, target_faces)
    source_image = local.render_mesh(source_pos, source_faces, source_pos,
                                     local.vsie.fibonacci_directions(
                                         local.RENDER_DIRECTIONS),
                                     local.RENDER_GRID)
    qem_image = local.render_mesh(initial_pos, target_faces, source_pos,
                                  local.vsie.fibonacci_directions(
                                      local.RENDER_DIRECTIONS),
                                  local.RENDER_GRID)
    ncotp_image = local.render_mesh(positions, target_faces, source_pos,
                                    local.vsie.fibonacci_directions(
                                        local.RENDER_DIRECTIONS),
                                    local.RENDER_GRID)
    qem_image_metrics = local.image_metrics(source_image, qem_image)
    ncotp_image_metrics = local.image_metrics(source_image, ncotp_image)
    qem_surface = cmp.surface_metrics(
        (source_pos, source_faces), (initial_pos, target_faces), 20000, 20261221)
    ncotp_surface = cmp.surface_metrics(
        (source_pos, source_faces), (positions, target_faces), 20000, 20261221)
    qem_mse = qem_image_metrics["mse"]
    ncotp_mse = ncotp_image_metrics["mse"]
    mse_improvement = None if qem_mse <= 0 else (qem_mse - ncotp_mse) / qem_mse
    psnr_gain = None
    if qem_image_metrics["psnr"] is not None and ncotp_image_metrics["psnr"] is not None:
        psnr_gain = ncotp_image_metrics["psnr"] - qem_image_metrics["psnr"]
    topology_ok = all(
        audit["allEdgesTwo"] and audit["boundaryEdges"] == 0 and
        audit["nonManifoldEdges"] == 0 and audit["degenerateFaces"] == 0 and
        audit["uniqueFaces"] == audit["faces"]
        for audit in (source_audit, qem_audit, ncotp_audit))
    image_pass = (psnr_gain is not None and (psnr_gain >= 0.5 or
                  (mse_improvement is not None and mse_improvement >= 0.10)))
    xor_ok = ncotp_image_metrics["silhouetteXor"] <= qem_image_metrics["silhouetteXor"]
    surface_ok = (ncotp_surface["chamfer_l1_mean"] <= qem_surface["chamfer_l1_mean"] and
                  ncotp_surface["normal_consistency_absdot"] >=
                  qem_surface["normal_consistency_absdot"])
    guard_ok = guards["foldedFaces"] == 0 and guards["degenerateFaces"] == 0
    time_ok = ncotp_seconds <= 120.0
    pass_gate = bool(topology_ok and image_pass and xor_ok and surface_ok and
                     guard_ok and time_ok)
    report = {
        "scope": "exposed torus fixture; fixed-topology NCOTP placement over a QEM target",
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
            "sinkhornIterations": SINKHORN_ITERATIONS,
            "sinkhornEpsilon": SINKHORN_EPSILON,
            "normalWeight": NORMAL_WEIGHT,
            "edgeBeta": EDGE_BETA,
            "positionGamma": POSITION_GAMMA,
            "renderDirections": local.RENDER_DIRECTIONS,
            "renderGrid": local.RENDER_GRID,
        },
        "sourceAudit": source_audit,
        "qem": {
            "audit": qem_audit,
            "image": qem_image_metrics,
            "surface": qem_surface,
            "seconds": qem_seconds,
        },
        "ncotp": {
            "audit": ncotp_audit,
            "guards": guards,
            "image": ncotp_image_metrics,
            "surface": ncotp_surface,
            "iterations": iterations,
            "seconds": ncotp_seconds,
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
        "qem": qem_image_metrics,
        "ncotp": ncotp_image_metrics,
        "psnrGain": psnr_gain,
        "mseImprovement": mse_improvement,
        "guards": guards,
        "topologyOk": topology_ok,
        "xorOk": xor_ok,
        "surfaceOk": surface_ok,
        "pass": pass_gate,
        "seconds": ncotp_seconds,
    }, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Diagnostic prototype: surface-constrained exchange repair (SCER)."""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "mmgeo"))

import probe_endpoint_refinement as pe
import probe_endpoint_second_asset as second
import score_endpoint_refinement as score
from audit_endpoint_surface import Surface, directed
from probe_refinement_support import require, sha256

CAPTURE = ROOT / "out/endpoint-second-asset-20261230.json"
ASSET = ROOT / "assets/models/torus/torus.obj"
STAGE = (0, 12)
VIEW = 0
MAX_ITER = 20
REG = 0.001


def continuous_pair(full, mesh, pos):
    cut = Surface(mesh, pos)
    forward = directed(full, cut)
    reverse = directed(cut, full)
    return dict(distance=(forward["distance"] + reverse["distance"]) / 2.0,
                normal=(forward["normal"] + reverse["normal"]) / 2.0,
                forward=forward, reverse=reverse)


def build_selected():
    archived = json.loads(CAPTURE.read_text())
    row = archived["assets"]["torus"]["stages"][f"{STAGE[0]}-{STAGE[1]}"]
    chosen_archived = row["views"][VIEW]["chosen"]
    pos, faces0 = second.read_obj(ASSET)
    faces = len(faces0)
    rim = pe.audit(faces0, pos)
    step = (faces // 2) // 16
    step -= step % 2
    targets = [faces - step * i for i in range(1, 17)]
    raw = pe.generate(pos, faces0, targets)
    levels = {0: set(map(pe.canonical, faces0))}
    for i, (target, response) in enumerate(zip(targets, raw, strict=True), 1):
        tri = np.asarray(response["indices"]).reshape(-1, 3).tolist()
        require(len(tri) == target and response["outputTriangles"] == target, "quota")
        require(pe.audit(tri, pos) == rim, "snapshot audit")
        levels[i] = set(map(pe.canonical, tri))
    parts, _ = pe.components(levels[STAGE[0]], levels[STAGE[1]])
    group = sorted(((sorted(left), sorted(right)) for left, right in parts),
                   key=lambda part: (part[0][0], len(part[0]), len(part[1])))
    require(len(group) == row["operations"], "group count")
    savings = [len(a) - len(b) for a, b in group]
    require(sum(savings) == row["savingsSum"], "savings sum")
    target_faces = row["targetFaces"]
    stock_response = pe.generate(pos, faces0, [target_faces])[0]
    stock = np.asarray(stock_response["indices"]).reshape(-1, 3).tolist()
    require(len(stock) == target_faces and pe.audit(stock, pos) == rim, "stock")
    source_set = levels[0]
    mesh = levels[STAGE[0]].copy()
    chosen_a, chosen_b = set(), set()
    for index in chosen_archived:
        left, right = group[index]
        require(mesh.issuperset(left) and mesh.isdisjoint(right), "patch")
        mesh.difference_update(left)
        mesh.update(right)
        chosen_a.update(left)
        chosen_b.update(right)
    require(len(mesh) == target_faces and pe.audit(sorted(mesh), pos) == rim,
            "selected eligibility")
    unchanged = levels[STAGE[0]] - chosen_a
    fine_vertices = {v for face in unchanged for v in face}
    added_vertices = {v for face in chosen_b for v in face}
    free = sorted(added_vertices - fine_vertices)
    return dict(pos=pos, faces0=faces0, rim=rim, source_set=source_set,
                selected=mesh, stock=set(map(pe.canonical, stock)),
                chosen=chosen_archived, free=free, target_faces=target_faces,
                row=row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnose-only", action="store_true")
    parser.add_argument("--max-iter", type=int, default=MAX_ITER)
    args = parser.parse_args()
    start = time.perf_counter()
    case = build_selected()
    pos = case["pos"]
    full = Surface(case["source_set"], pos)
    t0 = time.perf_counter()
    stock_pair = continuous_pair(full, case["stock"], pos)
    t1 = time.perf_counter()
    selected_pair = continuous_pair(full, case["selected"], pos)
    t2 = time.perf_counter()
    diagnostic = dict(
        targetFaces=case["target_faces"],
        freeVertices=len(case["free"]),
        stockDistance=stock_pair["distance"],
        stockNormal=stock_pair["normal"],
        selectedDistance=selected_pair["distance"],
        selectedNormal=selected_pair["normal"],
        distanceRatio=selected_pair["distance"] / stock_pair["distance"],
        normalLossRatio=(1.0 - selected_pair["normal"]) /
                        (1.0 - stock_pair["normal"]),
        stockPairSeconds=t1 - t0,
        selectedPairSeconds=t2 - t1,
        totalSeconds=time.perf_counter() - start,
    )
    if args.diagnose_only:
        print(json.dumps(diagnostic, indent=2))
        return

    base_pos = case["pos"].copy()
    free = case["free"]
    initial = base_pos[free].copy()
    selected_faces = np.asarray(sorted(case["selected"]), dtype=np.int64)
    initial_tri = base_pos[selected_faces]
    initial_cross = np.cross(initial_tri[:, 1] - initial_tri[:, 0],
                             initial_tri[:, 2] - initial_tri[:, 0])
    initial_norm = np.linalg.norm(initial_cross, axis=1)
    require(np.all(initial_norm > 1e-12), "initial area")
    initial_unit = initial_cross / initial_norm[:, None]
    edges = set()
    for face in selected_faces:
        for u, v in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0])):
            edges.add((int(min(u, v)), int(max(u, v))))
    mean_edge = float(np.mean([np.linalg.norm(base_pos[u] - base_pos[v])
                               for u, v in edges]))
    stock_distance = stock_pair["distance"]
    stock_normal_loss = max(1e-12, 1.0 - stock_pair["normal"])
    evaluations = [0]

    def objective(flat):
        evaluations[0] += 1
        pos = base_pos.copy()
        pos[free] = flat.reshape(-1, 3)
        tri = pos[selected_faces]
        cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        norm = np.linalg.norm(cross, axis=1)
        if np.any(norm <= 1e-12):
            return 1e6
        unit = cross / norm[:, None]
        dot = np.einsum("ij,ij->i", unit, initial_unit)
        if np.any(dot < 0.1):
            return 1e6 + float(np.sum(np.maximum(0.0, 0.1 - dot) ** 2)) * 1e3
        pair = continuous_pair(full, case["selected"], pos)
        reg = REG * float(np.mean((flat.reshape(-1, 3) - initial) ** 2)) / (mean_edge ** 2)
        return (pair["distance"] / stock_distance +
                (1.0 - pair["normal"]) / stock_normal_loss + reg)

    initial_objective = objective(initial.ravel())
    opt_start = time.perf_counter()
    result = minimize(objective, initial.ravel(), method="L-BFGS-B",
                      options=dict(maxiter=args.max_iter, ftol=1e-10, gtol=1e-8,
                                   eps=1e-4))
    opt_seconds = time.perf_counter() - opt_start
    repaired_pos = base_pos.copy()
    repaired_pos[free] = result.x.reshape(-1, 3)
    repaired_pair = continuous_pair(full, case["selected"], repaired_pos)
    topology_ok = pe.audit(sorted(case["selected"]), repaired_pos) == case["rim"]
    displacement = repaired_pos[free] - initial
    max_displacement = float(np.linalg.norm(displacement, axis=1).max())

    directions = second.DIAGONALS
    signs = directions[VIEW]
    xyz, proj, box = second.camera(pos, signs)
    need = set(case["source_set"]) | set(case["stock"]) | set(case["selected"])
    cache = {face: score.raster([face], xyz, proj, box) for face in need}
    reference = score.samples(score.render(case["source_set"], cache))
    stock_image = score.metrics(reference, score.samples(score.render(case["stock"], cache)))
    selected_image = score.metrics(reference, score.samples(score.render(case["selected"], cache)))
    # Re-render repaired mesh explicitly from its moved positions.
    repaired_faces = sorted(case["selected"])
    direction = np.asarray(signs, dtype=np.float64) / np.sqrt(3.0)
    right = np.cross([0.0, 0.0, 1.0], direction)
    right /= np.linalg.norm(right)
    up = np.cross(direction, right)
    repaired_xyz = repaired_pos @ np.stack([right, up, direction]).T
    x0, y0, x1, y1 = box
    repaired_proj = [((x - x0) * (48.0 / (x1 - x0)),
                      (y1 - y) * (48.0 / (y1 - y0)))
                     for x, y, _ in repaired_xyz.tolist()]
    repaired_cache = {face: score.raster([face], repaired_xyz, repaired_proj, box)
                      for face in repaired_faces}
    repaired_image = score.metrics(reference, score.samples(score.render(
        set(repaired_faces), repaired_cache)))

    improved_distance = repaired_pair["distance"] <= stock_pair["distance"]
    improved_normal = repaired_pair["normal"] >= stock_pair["normal"]
    image_strict = repaired_image["sse"] < stock_image["sse"]
    gate = dict(
        topologyOk=bool(topology_ok),
        distanceOk=bool(improved_distance),
        normalOk=bool(improved_normal),
        imageStrictSSE=bool(image_strict),
        passGate=bool(topology_ok and improved_distance and improved_normal and image_strict),
    )
    report = dict(
        scope="exposed torus 0-12, view 0; SCER continuous geometry repair of exchange selection",
        scriptSha256=sha256(Path(__file__)),
        capture=str(CAPTURE.relative_to(ROOT)),
        captureSha256=sha256(CAPTURE),
        settings=dict(stage=STAGE, view=VIEW, targetFaces=case["target_faces"],
                      freeVertices=len(free), maxIter=args.max_iter, reg=REG),
        diagnostic=diagnostic,
        optimization=dict(initialObjective=initial_objective,
                          finalObjective=float(result.fun), success=bool(result.success),
                          message=str(result.message), iterations=int(result.nit),
                          functionEvaluations=int(result.nfev), evaluations=evaluations[0],
                          seconds=opt_seconds, maxDisplacement=max_displacement,
                          meanEdgeLength=mean_edge),
        stockPair=stock_pair,
        selectedPair=selected_pair,
        repairedPair=repaired_pair,
        images=dict(stock=stock_image, selected=selected_image, repaired=repaired_image),
        gate=gate,
        runtimeSeconds=time.perf_counter() - start,
    )
    out = ROOT / "out/scer-torus-0-12-view0-20261224.json"
    require(not out.exists(), "output receipt is create-only")
    with out.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps(dict(
        freeVertices=len(free),
        initialObjective=initial_objective,
        finalObjective=float(result.fun),
        iterations=int(result.nit),
        evaluations=evaluations[0],
        optSeconds=opt_seconds,
        maxDisplacement=max_displacement,
        stockDistance=stock_pair["distance"],
        selectedDistance=selected_pair["distance"],
        repairedDistance=repaired_pair["distance"],
        stockNormal=stock_pair["normal"],
        selectedNormal=selected_pair["normal"],
        repairedNormal=repaired_pair["normal"],
        stockSSE=stock_image["sse"],
        selectedSSE=selected_image["sse"],
        repairedSSE=repaired_image["sse"],
        gate=gate,
        receipt=str(out),
    ), indent=2))


if __name__ == "__main__":
    main()

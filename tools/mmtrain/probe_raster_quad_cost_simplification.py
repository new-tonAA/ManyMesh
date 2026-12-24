#!/usr/bin/env python3
"""Minimal prototype for raster-quad-cost-aware simplification (RQC)."""

import argparse
import heapq
import json
import math
import platform
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "mmgeo"))

import compare_refinement_meshopt as cmp
import probe_endpoint_refinement as pe
import probe_view_sphere_image_l2_exchange as vsie
import probe_vsie_local_simplification as local
from probe_area_preserving_quadric_simplification import oriented_mesh_audit, surface_area
from probe_refinement_support import require, sha256
from progressive_geometry_baseline import ProgressiveQEM

CARD = HERE / "RASTER_QUAD_COST_SIMPLIFICATION_CANDIDATE_CARD_20261224.md"
CAPTURE = ROOT / "out" / "filter-real-candidates" / "torus.json"
RESULT = ROOT / "out" / "rqc-torus-20261224.json"
SOURCE_FACES = 1152
TARGET_FACES = 768
RENDER_DIRECTIONS = 24
RENDER_GRID = 32
LAM = 0.25
DIRICHLET_MU = 1.0


def clip_rect_area(tri, x0, y0, x1, y1):
    poly = [tuple(map(float, point)) for point in tri]
    for axis, bound, keep_greater in ((0, x0, True), (0, x1, False),
                                      (1, y0, True), (1, y1, False)):
        if not poly:
            return 0.0
        out = []
        for i in range(len(poly)):
            p = poly[i]
            q = poly[(i + 1) % len(poly)]
            pin = p[axis] >= bound if keep_greater else p[axis] <= bound
            qin = q[axis] >= bound if keep_greater else q[axis] <= bound
            if pin:
                out.append(p)
            if pin != qin:
                denominator = q[axis] - p[axis]
                if abs(denominator) <= 1e-18:
                    continue
                t = (bound - p[axis]) / denominator
                other = 1 - axis
                out.append((p[0] + t * (q[0] - p[0]),
                            p[1] + t * (q[1] - p[1])))
        poly = out
    if len(poly) < 3:
        return 0.0
    area = 0.0
    for i in range(len(poly)):
        x0p, y0p = poly[i]
        x1p, y1p = poly[(i + 1) % len(poly)]
        area += x0p * y1p - x1p * y0p
    return 0.5 * abs(area)


def count_grid_cells(triangle, qx, qy, offset_x, offset_y):
    xs = [float(p[0]) for p in triangle]
    ys = [float(p[1]) for p in triangle]
    i0 = int(math.floor((min(xs) - offset_x) / qx)) - 1
    i1 = int(math.ceil((max(xs) - offset_x) / qx)) + 1
    j0 = int(math.floor((min(ys) - offset_y) / qy)) - 1
    j1 = int(math.ceil((max(ys) - offset_y) / qy)) + 1
    count = 0
    for i in range(i0, i1 + 1):
        x0 = offset_x + i * qx
        for j in range(j0, j1 + 1):
            y0 = offset_y + j * qy
            if clip_rect_area(triangle, x0, y0, x0 + qx, y0 + qy) > 1e-12:
                count += 1
    return count


def verify_expected_cell_formula():
    rng = np.random.default_rng(20261224)
    max_error_2d = 0.0
    for _ in range(4):
        tri = rng.uniform(0.0, 4.0, size=(3, 2))
        a = tri[1] - tri[0]
        b = tri[2] - tri[0]
        area = 0.5 * abs(a[0] * b[1] - a[1] * b[0])
        wx = float(tri[:, 0].max() - tri[:, 0].min())
        wy = float(tri[:, 1].max() - tri[:, 1].min())
        empirical = []
        for offset_x in np.arange(32) / 32.0:
            for offset_y in np.arange(32) / 32.0:
                empirical.append(count_grid_cells(tri, 1.0, 1.0, offset_x, offset_y))
        predicted = 1.0 + area + wx + wy
        max_error_2d = max(max_error_2d, abs(float(np.mean(empirical)) - predicted))

    tri3 = rng.uniform(-1.0, 1.0, size=(3, 3))
    edges = [tri3[(i + 1) % 3] - tri3[i] for i in range(3)]
    perimeter = float(sum(np.linalg.norm(edge) for edge in edges))
    area3 = 0.5 * float(np.linalg.norm(np.cross(tri3[1] - tri3[0], tri3[2] - tri3[0])))
    samples = []
    for _ in range(2000):
        q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        if np.linalg.det(q) < 0:
            q[:, 0] = -q[:, 0]
        uv = tri3 @ q[:, :2]
        a = uv[1] - uv[0]
        b = uv[2] - uv[0]
        projected_area = 0.5 * abs(a[0] * b[1] - a[1] * b[0])
        width_sum = float(uv[:, 0].max() - uv[:, 0].min() +
                          uv[:, 1].max() - uv[:, 1].min())
        samples.append(1.0 + projected_area + width_sum)
    mc_mean = float(np.mean(samples))
    mc_se = float(np.std(samples, ddof=1) / math.sqrt(len(samples)))
    predicted3 = 1.0 + area3 / 2.0 + perimeter / 2.0
    return dict(
        maxAbsError2D=max_error_2d,
        triangleArea3D=area3,
        trianglePerimeter3D=perimeter,
        predicted3D=predicted3,
        monteCarloMean3D=mc_mean,
        monteCarloStandardError3D=mc_se,
        absError3D=abs(mc_mean - predicted3),
        samples=len(samples),
    )


class RasterQuadQEM(ProgressiveQEM):
    """ProgressiveQEM with a Steiner/Crofton expected-quad cost penalty."""

    def __init__(self, positions, triangles, lam=LAM):
        source = np.asarray(positions, dtype=np.float64)
        faces = np.asarray(triangles, dtype=np.int64)
        tri = source[faces]
        cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        self.mean_area = float(0.5 * np.linalg.norm(cross, axis=1).mean())
        edges = set()
        for face in faces:
            for u, v in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0])):
                edges.add((int(min(u, v)), int(max(u, v))))
        self.edge_ref = float(np.mean([
            np.linalg.norm(source[u] - source[v]) for u, v in sorted(edges)]))
        self.qem_scale = self.mean_area * self.edge_ref ** 2
        span = source.max(axis=0) - source.min(axis=0)
        self.q_ref = 2.0 * float(max(span[0], span[1])) / RENDER_GRID
        self.lam = float(lam)
        self.quad_delta_evaluations = 0
        super().__init__(positions, triangles)

    def star_delta(self, u, v, point):
        affected = sorted(self.inc[u] | self.inc[v])
        before_edges = set()
        after_edges = set()
        before_area = 0.0
        after_area = 0.0
        for face_index in affected:
            tri = tuple(int(x) for x in self.f[face_index])
            pts = [self.p[x] for x in tri]
            before_area += 0.5 * float(np.linalg.norm(np.cross(
                pts[1] - pts[0], pts[2] - pts[0])))
            for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
                before_edges.add((min(a, b), max(a, b)))
            new_tri = tuple(u if x == v else x for x in tri)
            if len(set(new_tri)) < 3:
                continue
            for a, b in ((new_tri[0], new_tri[1]), (new_tri[1], new_tri[2]),
                         (new_tri[2], new_tri[0])):
                after_edges.add((min(a, b), max(a, b)))
            new_pts = [point if x == u else self.p[x] for x in new_tri]
            after_area += 0.5 * float(np.linalg.norm(np.cross(
                new_pts[1] - new_pts[0], new_pts[2] - new_pts[0])))

        def length(edge):
            a, b = edge
            pa = point if a == u else self.p[a]
            pb = point if b == u else self.p[b]
            return float(np.linalg.norm(pa - pb))

        before_length = float(sum(
            np.linalg.norm(self.p[a] - self.p[b]) for a, b in before_edges))
        after_length = float(sum(length(edge) for edge in after_edges))
        return after_area - before_area, after_length - before_length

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
        neighbors = (self.neighbors(u) | self.neighbors(v)) - {u, v}
        if neighbors:
            points.append(self.p[sorted(neighbors)].mean(axis=0))
        scored = []
        for index, point in enumerate(points):
            h = np.r_[point, 1.0]
            qem = max(0.0, float(h @ Q @ h))
            delta_area, delta_length = self.star_delta(u, v, point)
            self.quad_delta_evaluations += 1
            quad_delta = (delta_area / (2.0 * self.q_ref ** 2) +
                          delta_length / self.q_ref)
            score = qem / self.qem_scale + self.lam * quad_delta
            scored.append((score, index, point, qem, quad_delta))
        for score, index, point, _, _ in scored:
            heapq.heappush(self.heap, (score, u, v, int(self.versions[u]),
                                       int(self.versions[v]), index, tuple(point)))


def compact_mesh(positions, faces):
    faces = np.asarray(faces, dtype=np.int64)
    used = sorted(set(int(v) for face in faces for v in face))
    mapping = {vertex: index for index, vertex in enumerate(used)}
    pos = np.asarray(positions, dtype=np.float64)[used]
    out = np.asarray([[mapping[int(v)] for v in face] for face in faces], dtype=np.int64)
    return pos, out


def dirichlet_smooth(positions, faces, mu=DIRICHLET_MU):
    pos, faces = compact_mesh(positions, faces)
    n = len(pos)
    adjacency = np.zeros((n, n), dtype=np.float64)
    for a, b, c in faces:
        for u, v in ((a, b), (b, c), (c, a)):
            if u != v:
                adjacency[u, v] = 1.0
                adjacency[v, u] = 1.0
    degree = adjacency.sum(axis=1)
    laplacian = np.diag(degree) - adjacency
    system = laplacian + mu * np.eye(n)
    smoothed = np.linalg.solve(system, mu * pos)
    return smoothed, faces


def mesh_edge_stats(pos, faces):
    faces = np.asarray(faces, dtype=np.int64)
    edges = set()
    for face in faces:
        for u, v in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0])):
            edges.add((int(min(u, v)), int(max(u, v))))
    lengths = [float(np.linalg.norm(pos[u] - pos[v])) for u, v in sorted(edges)]
    return dict(
        uniqueEdges=int(len(edges)),
        totalEdgeLength=float(sum(lengths)),
        meanEdgeLength=float(np.mean(lengths)) if lengths else 0.0,
        minEdgeLength=float(min(lengths)) if lengths else 0.0,
        maxEdgeLength=float(max(lengths)) if lengths else 0.0,
    )


def projected_quad_cost(pos, faces, source_pos, directions, grid):
    pos = np.asarray(pos, dtype=np.float64)
    faces = np.asarray(faces, dtype=np.int64)
    per_view = []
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
        qx = 2.0 * float(span[0]) / grid
        qy = 2.0 * float(span[1]) / grid
        uv = np.stack([pos @ right, pos @ up], axis=1)[faces]
        a, b, c = uv[:, 0], uv[:, 1], uv[:, 2]
        area = 0.5 * np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) -
                            (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]))
        wx = uv[:, :, 0].max(axis=1) - uv[:, :, 0].min(axis=1)
        wy = uv[:, :, 1].max(axis=1) - uv[:, :, 1].min(axis=1)
        cells = 1.0 + area / (qx * qy) + wx / qx + wy / qy
        per_view.append(float(cells.sum()))
    return dict(
        meanQuads=float(np.mean(per_view)),
        totalQuads=float(np.sum(per_view)),
        perView=per_view,
    )


def empirical_blocks(images, grid):
    mask = (images > 0.0).reshape(len(images), grid // 2, 2, grid // 2, 2)
    blocks = mask.any(axis=(2, 4)).sum(axis=(1, 2))
    return dict(
        meanBlocks=float(blocks.mean()),
        totalBlocks=float(blocks.sum()),
        perView=[int(x) for x in blocks],
    )


def evaluate(name, pos, faces, source_pos, source_faces, source_image,
             directions, grid):
    start = time.perf_counter()
    audit = oriented_mesh_audit(pos, faces)
    area = surface_area(pos, faces)
    edges = mesh_edge_stats(pos, faces)
    faces_count = int(len(faces))
    lower_bound = math.sqrt(3.0 * math.sqrt(3.0) * faces_count * area)
    span = source_pos.max(axis=0) - source_pos.min(axis=0)
    q_ref = 2.0 * float(max(span[0], span[1])) / grid
    view_average_model = (faces_count + area / (2.0 * q_ref ** 2) +
                          edges["totalEdgeLength"] / q_ref)
    quad = projected_quad_cost(pos, faces, source_pos, directions, grid)
    images = local.render_mesh(pos, faces, source_pos, directions, grid)
    image = local.image_metrics(source_image, images)
    blocks = empirical_blocks(images, grid)
    surface = cmp.surface_metrics((source_pos, source_faces), (pos, np.asarray(faces)),
                                  20000, 20261221)
    return dict(
        name=name,
        faces=faces_count,
        audit=audit,
        surfaceArea=area,
        edges=edges,
        equilateralEdgeLowerBound=lower_bound,
        edgeGapRatio=(edges["totalEdgeLength"] / lower_bound
                      if lower_bound > 0 else None),
        viewAverageQuadModel=float(view_average_model),
        projectedQuads=quad,
        empiricalBlocks=blocks,
        image=image,
        surface=surface,
        seconds=time.perf_counter() - start,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULT)
    args = parser.parse_args()
    start = time.perf_counter()
    require(not args.output.exists(), "output receipt is create-only")
    formula = verify_expected_cell_formula()
    capture = json.loads(CAPTURE.read_text())
    unit = capture["units"][0]
    source_pos = np.asarray(unit["positions"], dtype=np.float64)
    source_faces = np.asarray(unit["triangles"], dtype=np.int64)
    require(len(source_faces) == SOURCE_FACES and len(source_pos) == 576, "torus fixture")
    directions = vsie.fibonacci_directions(RENDER_DIRECTIONS)
    source_image = local.render_mesh(source_pos, source_faces, source_pos,
                                     directions, RENDER_GRID)

    qem = ProgressiveQEM(source_pos, source_faces)
    qem_faces = qem.advance(TARGET_FACES)
    qem_alive = [tuple(int(v) for v in tri) for tri, alive in zip(qem.f, qem.alive) if alive]

    rqc = RasterQuadQEM(source_pos, source_faces, LAM)
    rqc_faces = rqc.advance(TARGET_FACES)
    rqc_alive = [tuple(int(v) for v in tri) for tri, alive in zip(rqc.f, rqc.alive) if alive]

    smoothed_pos, smoothed_faces = dirichlet_smooth(qem.p, qem_alive, DIRICHLET_MU)

    meshopt_response = pe.generate(source_pos, source_faces, [TARGET_FACES])[0]
    meshopt_faces = np.asarray(meshopt_response["indices"], dtype=np.int64).reshape(-1, 3).tolist()

    arms = {
        "qem": evaluate("qem", qem.p, qem_alive, source_pos, source_faces,
                        source_image, directions, RENDER_GRID),
        "rqc": evaluate("rqc", rqc.p, rqc_alive, source_pos, source_faces,
                        source_image, directions, RENDER_GRID),
        "dirichletQem": evaluate("dirichletQem", smoothed_pos, smoothed_faces,
                                 source_pos, source_faces, source_image,
                                 directions, RENDER_GRID),
        "meshopt": evaluate("meshopt", source_pos, meshopt_faces, source_pos,
                            source_faces, source_image, directions, RENDER_GRID),
    }
    require(qem_faces == TARGET_FACES and rqc_faces == TARGET_FACES, "exact face count")
    require(len(meshopt_faces) == TARGET_FACES, "meshopt face count")
    qem_row = arms["qem"]
    rqc_row = arms["rqc"]
    quad_gain = (1.0 - rqc_row["projectedQuads"]["meanQuads"] /
                 qem_row["projectedQuads"]["meanQuads"])
    meshopt_quad_gain = (1.0 - rqc_row["projectedQuads"]["meanQuads"] /
                         arms["meshopt"]["projectedQuads"]["meanQuads"])
    edge_gain = 1.0 - (rqc_row["edges"]["totalEdgeLength"] /
                       qem_row["edges"]["totalEdgeLength"])
    psnr_delta = rqc_row["image"]["psnr"] - qem_row["image"]["psnr"]
    xor_ok = rqc_row["image"]["silhouetteXor"] <= qem_row["image"]["silhouetteXor"]
    surface_ok = (
        rqc_row["surface"]["chamfer_l1_mean"] <= qem_row["surface"]["chamfer_l1_mean"] and
        rqc_row["surface"]["normal_consistency_absdot"] >=
        qem_row["surface"]["normal_consistency_absdot"])
    topology_ok = all(
        row["audit"]["allEdgesTwo"] and row["audit"]["orientationConsistent"] and
        row["audit"]["degenerateFaces"] == 0 and row["audit"]["uniqueFaces"] == row["faces"]
        for row in arms.values())
    guard_ok = all(row["audit"]["minFaceQuality"] > 0.0 for row in arms.values())
    formula_ok = bool(formula["maxAbsError2D"] <= 0.03 and
                      formula["absError3D"] <= max(0.1, 3.0 * formula["monteCarloStandardError3D"]))
    quad_ok = bool(quad_gain >= 0.05 and meshopt_quad_gain >= 0.05)
    image_ok = bool(psnr_delta >= -0.25)
    pass_gate = bool(formula_ok and quad_ok and image_ok and xor_ok and surface_ok and
                     topology_ok and guard_ok)
    report = dict(
        scope="exposed closed torus 1,152 -> 768; RQC minimal prototype",
        candidateCard=str(CARD.relative_to(ROOT)),
        cardSha256=sha256(CARD),
        scriptSha256=sha256(Path(__file__)),
        capture=str(CAPTURE.relative_to(ROOT)),
        captureSha256=sha256(CAPTURE),
        settings=dict(sourceFaces=SOURCE_FACES, targetFaces=TARGET_FACES,
                      directions=RENDER_DIRECTIONS, grid=RENDER_GRID,
                      lambdaQuad=LAM, dirichletMu=DIRICHLET_MU),
        formulaVerification=formula,
        arms=arms,
        comparison=dict(
            quadGainVsQem=quad_gain,
            quadGainVsMeshopt=meshopt_quad_gain,
            edgeLengthGainVsQem=edge_gain,
            psnrDeltaVsQem=psnr_delta,
            xorOk=xor_ok,
            surfaceOk=surface_ok,
            topologyOk=topology_ok,
            guardOk=guard_ok,
            formulaOk=formula_ok,
            quadOk=quad_ok,
            imageOk=image_ok,
            passGate=pass_gate,
            decision="continue_to_second_asset" if pass_gate else "close_prototype",
        ),
        rqcQuadDeltaEvaluations=int(rqc.quad_delta_evaluations),
        rqcRejected=int(rqc.rejected),
        qemRejected=int(qem.rejected),
        runtimeSeconds=time.perf_counter() - start,
        platform=dict(python=platform.python_version(), numpy=np.__version__,
                      system=platform.platform()),
    )
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    summary = {
        "receipt": str(args.output),
        "formula": formula,
        "qemQuads": qem_row["projectedQuads"]["meanQuads"],
        "rqcQuads": rqc_row["projectedQuads"]["meanQuads"],
        "meshoptQuads": arms["meshopt"]["projectedQuads"]["meanQuads"],
        "dirichletQuads": arms["dirichletQem"]["projectedQuads"]["meanQuads"],
        "qemEdgeLength": qem_row["edges"]["totalEdgeLength"],
        "rqcEdgeLength": rqc_row["edges"]["totalEdgeLength"],
        "edgeGapQem": qem_row["edgeGapRatio"],
        "edgeGapRqc": rqc_row["edgeGapRatio"],
        "qemPsnr": qem_row["image"]["psnr"],
        "rqcPsnr": rqc_row["image"]["psnr"],
        "dirichletPsnr": arms["dirichletQem"]["image"]["psnr"],
        "meshoptPsnr": arms["meshopt"]["image"]["psnr"],
        "quadGainVsQem": quad_gain,
        "quadGainVsMeshopt": meshopt_quad_gain,
        "edgeLengthGainVsQem": edge_gain,
        "psnrDeltaVsQem": psnr_delta,
        "xorOk": xor_ok,
        "surfaceOk": surface_ok,
        "topologyOk": topology_ok,
        "guardOk": guard_ok,
        "passGate": pass_gate,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Cheap rank gate for View-Sphere Image-L2 Exchange (VSIE).

The probe computes a deterministic fixed-direction approximation to the
view-sphere integrated L2 difference of orthographic flat-shaded patch images.
It uses local z-buffered patch rasters, common projected bounds per group/view,
projected-area weighting, and 32 Fibonacci view directions unrelated to the
eight archived scoring views. No scoring view image is rendered.
"""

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
import pack_endpoint_refinement as pack
import score_endpoint_refinement as score
from probe_refinement_support import require, sha256
from screen_endpoint_geometric_selection import spearman

CARD = HERE / "VIEW_SPHERE_IMAGE_L2_EXCHANGE_CANDIDATE_CARD_20261224.md"
RESULT = pack.base.OUT / "view-sphere-image-l2-exchange-20261224.json"
BUCKET = pack.base.OUT / "endpoint-bucket-20261221.json"
BASELINE = pack.base.OUT / "endpoint-geometric-selection-20261226.json"
GRID = 16
DIRECTIONS = 32
C0 = 32.0 / 255.0
C1 = 223.0 / 255.0


def fibonacci_directions(count):
    golden = math.pi * (3.0 - math.sqrt(5.0))
    directions = []
    for index in range(count):
        z = 1.0 - (2.0 * index + 1.0) / count
        radius = math.sqrt(max(0.0, 1.0 - z * z))
        angle = index * golden + 0.137
        directions.append([radius * math.cos(angle), radius * math.sin(angle), z])
    return np.asarray(directions, dtype=np.float64)


def view_basis(direction):
    zaxis = np.array([0.0, 0.0, 1.0])
    right = np.cross(zaxis, direction)
    norm = np.linalg.norm(right)
    if norm < 1e-12:
        right = np.array([1.0, 0.0, 0.0])
    else:
        right = right / norm
    up = np.cross(direction, right)
    return right, up


def face_arrays(pos, faces):
    tri = pos[np.asarray(faces, dtype=np.int64)].reshape(len(faces), 3, 3)
    return tri


def project_faces(tri, direction):
    right, up = view_basis(direction)
    uv = np.stack([tri @ right, tri @ up], axis=2)
    depth = tri @ direction
    a, b, c = tri.transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    norm = np.linalg.norm(cross, axis=1)
    require(bool(np.all(norm > 0.0)), "degenerate projected source face")
    normals = cross / norm[:, None]
    intensity = C0 + C1 * np.abs(normals @ direction)
    return uv, depth, intensity


def raster_patch(uv, depth, intensity, pixel_x, pixel_y):
    """Z-buffer a small patch on a common pixel grid."""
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
    # cross(q, e2) and cross(e1, q)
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
    return values.reshape(GRID, GRID)


def patch_pair_energy(face_index, pos, all_faces, direction, source_diagonal):
    uv, depth, intensity = project_faces(
        face_arrays(pos, all_faces), direction)
    a_idx, b_idx = face_index
    uv_a, depth_a, intensity_a = uv[a_idx], depth[a_idx], intensity[a_idx]
    uv_b, depth_b, intensity_b = uv[b_idx], depth[b_idx], intensity[b_idx]
    uv_all = np.concatenate([uv_a, uv_b], axis=0)
    low = uv_all.reshape(-1, 2).min(axis=0)
    high = uv_all.reshape(-1, 2).max(axis=0)
    span = high - low
    pad = 0.02 * max(float(span[0]), float(span[1]), 1e-12)
    low -= pad
    high += pad
    span = high - low
    if span[0] <= 0.0 or span[1] <= 0.0:
        return 0.0
    xs = low[0] + (np.arange(GRID) + 0.5) * span[0] / GRID
    ys = low[1] + (np.arange(GRID) + 0.5) * span[1] / GRID
    pixel_x, pixel_y = np.meshgrid(xs, ys)
    pixel_x = pixel_x.ravel()
    pixel_y = pixel_y.ravel()
    image_a = raster_patch(uv_a, depth_a, intensity_a, pixel_x, pixel_y)
    image_b = raster_patch(uv_b, depth_b, intensity_b, pixel_x, pixel_y)
    mse = float(np.mean((image_a - image_b) ** 2))
    area_weight = float(span[0] * span[1]) / (source_diagonal * source_diagonal)
    return mse * area_weight


def main():
    start = time.perf_counter()
    require(not RESULT.exists(), "output receipt is create-only")
    prior, pos, rim, levels = pack.fan.get_levels()
    packed = json.loads(pack.RESULT.read_text())
    require(packed["binary"] == sha256(pack.BINARY) and
            packed["script"] == sha256(Path(pack.__file__)), "stream identity")
    coarse, source, events, _ = pack.decode(pack.BINARY.read_bytes())
    require(source == levels[0] and coarse == levels[16], "stream ends")
    bucket = json.loads(BUCKET.read_text())
    baseline = json.loads(BASELINE.read_text())
    path = packed["path"]
    tasks = {}
    for stage, (i, j) in enumerate(zip(path, path[1:])):
        if j - i <= 1:
            continue
        k = (i + j) // 2
        group = [(a, b) for s, a, b in events if s == stage]
        tasks[k] = (i, group)
    require(list(tasks) == [1, 3, 6, 9, 13], "budget grid")
    require(sum(len(group) for _, group in tasks.values()) == 1709,
            "unexpected exchange group count")
    directions = fibonacci_directions(DIRECTIONS)
    require(np.allclose(np.linalg.norm(directions, axis=1), 1.0), "directions")
    source_diagonal = float(np.linalg.norm(np.ptp(pos, axis=0)))
    # Collect all faces referenced by any group, then compute projections once.
    all_faces = sorted({
        face for _, group in tasks.values()
        for a, b in group for face in (set(a) | set(b))
    })
    face_index = {face: index for index, face in enumerate(all_faces)}
    all_tri = face_arrays(pos, all_faces)
    projected = [project_faces(all_tri, direction) for direction in directions]
    # Check that the Fibonacci quadrature does not use scoring cube diagonals.
    scoring = np.asarray([
        [sx, sy, sz] for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)
    ], dtype=np.float64) / math.sqrt(3.0)
    max_dot = float(np.max(np.abs(directions @ scoring.T)))
    require(max_dot < 0.999, "view-sphere quadrature contains a scoring view")

    all_costs = {}
    rank_rows = {}
    for k, (fine_index, group) in tasks.items():
        bucket_row = bucket["results"][str(k)]
        require(len(bucket_row["weights"]) == len(group), "weight count")
        linear = np.zeros(len(group), dtype=np.float64)
        for key, value in bucket_row["terms"]:
            if len(key) == 1:
                linear[key[0]] += float(value)
        costs = np.zeros(len(group), dtype=np.float64)
        for index, (a, b) in enumerate(group):
            a_idx = [face_index[face] for face in sorted(a)]
            b_idx = [face_index[face] for face in sorted(b)]
            energy = 0.0
            for view_index, direction in enumerate(directions):
                uv, depth, intensity = projected[view_index]
                uv_a, depth_a, intensity_a = uv[a_idx], depth[a_idx], intensity[a_idx]
                uv_b, depth_b, intensity_b = uv[b_idx], depth[b_idx], intensity[b_idx]
                uv_all = np.concatenate([uv_a, uv_b], axis=0)
                low = uv_all.reshape(-1, 2).min(axis=0)
                high = uv_all.reshape(-1, 2).max(axis=0)
                span = high - low
                pad = 0.02 * max(float(span[0]), float(span[1]), 1e-12)
                low -= pad
                high += pad
                span = high - low
                if span[0] <= 0.0 or span[1] <= 0.0:
                    continue
                xs = low[0] + (np.arange(GRID) + 0.5) * span[0] / GRID
                ys = low[1] + (np.arange(GRID) + 0.5) * span[1] / GRID
                pixel_x, pixel_y = np.meshgrid(xs, ys)
                image_a = raster_patch(uv_a, depth_a, intensity_a,
                                       pixel_x.ravel(), pixel_y.ravel())
                image_b = raster_patch(uv_b, depth_b, intensity_b,
                                       pixel_x.ravel(), pixel_y.ravel())
                energy += float(np.mean((image_a - image_b) ** 2)) * (
                    float(span[0] * span[1]) / (source_diagonal * source_diagonal))
            costs[index] = energy / DIRECTIONS
        require(bool(np.all(np.isfinite(costs))) and bool(np.all(costs >= 0.0)),
                "non-finite VSIE cost")
        all_costs[k] = costs
        rho = spearman(costs, linear)
        require(rho is not None, "undefined rank correlation")
        baselines = baseline["results"][str(k)]["diagnostic"]["spearman"]
        rank_rows[str(k)] = {
            "groups": len(group),
            "vsieSpearman": rho,
            "baselineSpearman": baselines,
            "beatsD": rho > baselines["D"],
            "beatsN": rho > baselines["N"],
            "beatsXYZ": rho > baselines["XYZ"],
            "costMin": float(costs.min()),
            "costMax": float(costs.max()),
            "costMean": float(costs.mean()),
        }
        print(k, len(group), round(rho, 6), "D", round(baselines["D"], 6),
              "XYZ", round(baselines["XYZ"], 6), flush=True)

    cost_seconds = time.perf_counter() - start
    mean_rho = float(np.mean([rank_rows[str(k)]["vsieSpearman"] for k in tasks]))
    beats_d = sum(rank_rows[str(k)]["beatsD"] for k in tasks)
    beats_xyz = sum(rank_rows[str(k)]["beatsXYZ"] for k in tasks)
    runtime_ok = cost_seconds <= 60.0
    rank_pass = mean_rho > 0.35 and beats_d >= 4 and beats_xyz >= 3
    pass_gate = rank_pass and runtime_ok
    report = {
        "scope": "exposed Monkey exchange trace; fixed-Dirichlet quadrature rank gate; no scoring-view image",
        "candidateCard": str(CARD.relative_to(ROOT)),
        "cardSha256": sha256(CARD),
        "scriptSha256": sha256(Path(__file__)),
        "inputs": {
            "bucket": str(BUCKET.relative_to(ROOT)),
            "bucketSha256": sha256(BUCKET),
            "baseline": str(BASELINE.relative_to(ROOT)),
            "baselineSha256": sha256(BASELINE),
            "streamBinary": str(pack.BINARY.relative_to(ROOT)),
            "streamBinarySha256": sha256(pack.BINARY),
        },
        "settings": {
            "directions": DIRECTIONS,
            "grid": GRID,
            "flatShading": "32/255 + 223/255 * abs(n dot view)",
            "zBuffer": "local patch",
            "weighting": "projected bounding-box area / source-diagonal^2",
            "maxAbsDotWithScoringDirections": max_dot,
            "allFaces": len(all_faces),
            "faceCountPerView": len(all_faces),
        },
        "rankRows": rank_rows,
        "summary": {
            "meanSpearman": mean_rho,
            "budgetsBeatingD": beats_d,
            "budgetsBeatingXYZ": beats_xyz,
            "meanBaselineSpearman": {
                name: float(np.mean([
                    rank_rows[str(k)]["baselineSpearman"][name] for k in tasks
                ])) for name in ("D", "N", "A", "C", "XYZ")
            },
            "costSeconds": cost_seconds,
            "runtimeLimitSeconds": 60.0,
            "runtimeOk": runtime_ok,
            "rankPass": rank_pass,
            "pass": pass_gate,
            "decision": "open_development_prototype" if pass_gate else "close_metric",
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
        "meanSpearman": mean_rho,
        "beatsD": beats_d,
        "beatsXYZ": beats_xyz,
        "costSeconds": cost_seconds,
        "runtimeOk": runtime_ok,
        "pass": pass_gate,
        "decision": report["summary"]["decision"],
    }, indent=2))


if __name__ == "__main__":
    main()

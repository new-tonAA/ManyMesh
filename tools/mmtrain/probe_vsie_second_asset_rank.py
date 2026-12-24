#!/usr/bin/env python3
"""Replicate the VSIE exchange-rank gate on torus and rounded_cube."""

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

import probe_endpoint_refinement as pe
import probe_endpoint_second_asset as second
import score_endpoint_refinement as score
import screen_endpoint_geometric_selection as sgeo
import probe_view_sphere_image_l2_exchange as vsie
from probe_refinement_support import require, sha256

RESULT = ROOT / "out" / "vsie-second-asset-rank-20261224.json"
GRID = 16
DIRECTIONS = 32


def face_arrays(pos, faces):
    return np.asarray(pos, dtype=np.float64)[
        np.asarray(faces, dtype=np.int64)].reshape(len(faces), 3, 3)


def patch_energy_from_projection(uv, depth, intensity, a_idx, b_idx, direction_span):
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
        return 0.0, 0.0
    xs = low[0] + (np.arange(GRID) + 0.5) * span[0] / GRID
    ys = low[1] + (np.arange(GRID) + 0.5) * span[1] / GRID
    px, py = np.meshgrid(xs, ys)
    image_a = vsie.raster_patch(uv_a, depth_a, intensity_a,
                                px.ravel(), py.ravel())
    image_b = vsie.raster_patch(uv_b, depth_b, intensity_b,
                                px.ravel(), py.ravel())
    mse = float(np.mean((image_a - image_b) ** 2))
    area = float(span[0] * span[1]) / (direction_span * direction_span)
    return mse * area, 1.0


def vsie_costs(pos, source_faces, levels, stage_group, directions):
    all_faces = sorted({face for a, b in stage_group for face in (set(a) | set(b))})
    index = {face: i for i, face in enumerate(all_faces)}
    tri = face_arrays(pos, all_faces)
    projected = [vsie.project_faces(tri, direction) for direction in directions]
    diagonal = float(np.linalg.norm(np.ptp(pos, axis=0)))
    costs = np.zeros(len(stage_group), dtype=np.float64)
    for group_index, (a, b) in enumerate(stage_group):
        a_idx = [index[face] for face in sorted(a)]
        b_idx = [index[face] for face in sorted(b)]
        total = 0.0
        for uv, depth, intensity in projected:
            value, _ = patch_energy_from_projection(
                uv, depth, intensity, a_idx, b_idx, diagonal)
            total += value
        costs[group_index] = total / len(directions)
    require(bool(np.all(np.isfinite(costs))) and bool(np.all(costs >= 0.0)),
            "non-finite VSIE cost")
    return costs


def main():
    start = time.perf_counter()
    require(not RESULT.exists(), "output receipt is create-only")
    directions = vsie.fibonacci_directions(DIRECTIONS)
    rows = {}
    all_stages = []
    for asset_index, (name, relative, stages) in enumerate(second.ASSETS):
        path = ROOT / relative
        pos, faces0 = second.read_obj(path)
        faces_count = len(faces0)
        rim = pe.audit(faces0, pos)
        step = (faces_count // 2) // 16
        step -= step % 2
        targets = [faces_count - step * i for i in range(1, 17)]
        raw = pe.generate(pos, faces0, targets)
        levels = {0: set(map(pe.canonical, faces0))}
        for level_index, (target, response) in enumerate(zip(targets, raw), 1):
            triangles = np.asarray(response["indices"]).reshape(-1, 3).tolist()
            require(len(triangles) == target, f"quota on {name} level {level_index}")
            require(pe.audit(triangles, pos) == rim,
                    f"snapshot audit on {name} level {level_index}")
            levels[level_index] = set(map(pe.canonical, triangles))
        # Shared geometric scale used by the archived geometric-selection control.
        tri_source, area_source, _ = sgeo.triangle_arrays(pos, sorted(levels[0]))
        edges = np.stack([tri_source[:, 1] - tri_source[:, 0],
                          tri_source[:, 2] - tri_source[:, 1],
                          tri_source[:, 0] - tri_source[:, 2]], axis=1)
        h2 = float((area_source * (np.einsum("smk,smk->s", edges, edges) / 3.0)).sum()
                   / area_source.sum())
        asset_rows = {}
        for stage_index, (a, b) in enumerate(stages):
            parts, _ = pe.components(levels[a], levels[b])
            group = sorted(((sorted(left), sorted(right)) for left, right in parts),
                           key=lambda part: (part[0][0], len(part[0]), len(part[1])))
            reverse = {pe.canonical((x, z, y)) for x, y, z in levels[a]} & levels[b]
            savings = [len(left) - len(right) for left, right in group]
            require(not reverse and all(value > 0 for value in savings),
                    f"stage eligibility {name} {a}-{b}")
            # Eight diagonal scoring views, exactly as the archived second-asset screen.
            linear = np.zeros(len(group), dtype=np.float64)
            all_level_faces = sorted(set().union(*levels.values()))
            for signs in second.DIAGONALS:
                xyz, proj, box = second.camera(pos, signs)
                cache = {face: score.raster([face], xyz, proj, box)
                         for face in all_level_faces}
                reference = score.samples(score.render(levels[0], cache))
                linear += score.deltas(group, levels[a], cache, reference).astype(float)
            vsie_costs_values = vsie_costs(pos, faces0, levels, group, directions)
            geometric = [sgeo.operation_costs(pos, left, right, h2)
                         for left, right in group]
            d_values = np.asarray([row["D"] for row in geometric], dtype=np.float64)
            n_values = np.asarray([row["N"] for row in geometric], dtype=np.float64)
            rho_vsie = sgeo.spearman(vsie_costs_values, linear)
            rho_d = sgeo.spearman(d_values, linear)
            rho_n = sgeo.spearman(n_values, linear)
            require(rho_vsie is not None and rho_d is not None and rho_n is not None,
                    "undefined rank correlation")
            key = f"{name}:{a}-{b}"
            asset_rows[key] = {
                "asset": name,
                "stage": f"{a}-{b}",
                "groups": len(group),
                "vsieSpearman": rho_vsie,
                "dSpearman": rho_d,
                "nSpearman": rho_n,
                "beatsD": rho_vsie > rho_d,
                "beatsN": rho_vsie > rho_n,
            }
            all_stages.append(asset_rows[key])
            print(key, len(group), round(rho_vsie, 6), "D", round(rho_d, 6),
                  "N", round(rho_n, 6), flush=True)
        rows[name] = asset_rows
    mean_vsie = float(np.mean([row["vsieSpearman"] for row in all_stages]))
    beats_d = sum(row["beatsD"] for row in all_stages)
    beats_n = sum(row["beatsN"] for row in all_stages)
    rank_pass = (mean_vsie > 0.35 and beats_d >= math.ceil(len(all_stages) * 0.8)
                 and beats_n >= math.ceil(len(all_stages) * 0.8))
    time_ok = (time.perf_counter() - start) <= 180.0
    pass_gate = bool(rank_pass and time_ok)
    report = {
        "scope": "exposed torus and rounded_cube endpoint stages; VSIE rank replication; no selection or rendering",
        "scriptSha256": sha256(Path(__file__)),
        "assets": rows,
        "summary": {
            "stages": len(all_stages),
            "meanVsieSpearman": mean_vsie,
            "stagesBeatingD": beats_d,
            "stagesBeatingN": beats_n,
            "rankPass": rank_pass,
            "timeOk": time_ok,
            "pass": pass_gate,
            "decision": "replicate_on_second_asset" if pass_gate else "close_metric_lead",
        },
        "runtimeSeconds": time.perf_counter() - start,
        "settings": {
            "directions": DIRECTIONS,
            "grid": GRID,
            "shading": "32/255 + 223/255 * abs(n dot view)",
            "scoringViews": len(second.DIAGONALS),
        },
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
        "meanVsieSpearman": mean_vsie,
        "stages": len(all_stages),
        "beatsD": beats_d,
        "beatsN": beats_n,
        "pass": pass_gate,
        "runtimeSeconds": report["runtimeSeconds"],
    }, indent=2))


if __name__ == "__main__":
    main()

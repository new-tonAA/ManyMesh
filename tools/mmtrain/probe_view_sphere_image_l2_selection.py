#!/usr/bin/env python3
"""Development selection/scoring test for VSIE on the frozen Monkey trace.

This is the follow-up allowed by the VSIE candidate card after its rank gate:
compute the same 32-direction view-sphere image cost, solve exact-budget
knapsack selections, audit the resulting legal meshes, and score the eight
archived oblique views plus sampled surface metrics. It is development
evidence on one reused fixture, not a confirmation result.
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
import compare_refinement_meshopt as cmp
import pack_endpoint_refinement as pack
import score_endpoint_refinement as score
from probe_refinement_support import require, sha256
import probe_view_sphere_image_l2_exchange as vsie
from screen_endpoint_geometric_selection import scale_costs, spearman

CARD = HERE / "VIEW_SPHERE_IMAGE_L2_EXCHANGE_CANDIDATE_CARD_20261224.md"
RESULT = pack.base.OUT / "view-sphere-image-l2-selection-20261224.json"
BUCKET = pack.base.OUT / "endpoint-bucket-20261221.json"
QUALITY = pack.base.OUT / "endpoint-quality-20261221.json"
BASELINE = pack.base.OUT / "endpoint-geometric-selection-20261226.json"


def compute_costs(tasks, pos, all_faces):
    directions = vsie.fibonacci_directions(vsie.DIRECTIONS)
    tri = vsie.face_arrays(pos, all_faces)
    projected = [vsie.project_faces(tri, direction) for direction in directions]
    source_diagonal = float(np.linalg.norm(np.ptp(pos, axis=0)))
    face_index = {face: index for index, face in enumerate(all_faces)}
    costs = {}
    for k, (_, group) in tasks.items():
        values = np.zeros(len(group), dtype=np.float64)
        for index, (a, b) in enumerate(group):
            a_idx = [face_index[face] for face in sorted(a)]
            b_idx = [face_index[face] for face in sorted(b)]
            energy = 0.0
            for uv, depth, intensity in projected:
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
                xs = low[0] + (np.arange(vsie.GRID) + 0.5) * span[0] / vsie.GRID
                ys = low[1] + (np.arange(vsie.GRID) + 0.5) * span[1] / vsie.GRID
                pixel_x, pixel_y = np.meshgrid(xs, ys)
                image_a = vsie.raster_patch(
                    uv_a, depth_a, intensity_a, pixel_x.ravel(), pixel_y.ravel())
                image_b = vsie.raster_patch(
                    uv_b, depth_b, intensity_b, pixel_x.ravel(), pixel_y.ravel())
                energy += float(np.mean((image_a - image_b) ** 2)) * (
                    float(span[0] * span[1]) / (source_diagonal * source_diagonal))
            values[index] = energy / vsie.DIRECTIONS
        require(bool(np.all(np.isfinite(values))) and bool(np.all(values >= 0.0)),
                "non-finite VSIE cost")
        costs[k] = values
    return costs


def main():
    start = time.perf_counter()
    require(not RESULT.exists(), "output receipt is create-only")
    prior, pos, rim, levels = pack.fan.get_levels()
    packed = json.loads(pack.RESULT.read_text())
    require(packed["binary"] == sha256(pack.BINARY) and
            packed["script"] == sha256(Path(pack.__file__)), "stream identity")
    coarse, source, events, _ = pack.decode(pack.BINARY.read_bytes())
    require(source == levels[0] and coarse == levels[16], "stream ends")
    quality = json.loads(QUALITY.read_text())
    baseline = json.loads(BASELINE.read_text())
    bucket = json.loads(BUCKET.read_text())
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
    all_faces = sorted({
        face for _, group in tasks.values()
        for a, b in group for face in (set(a) | set(b))
    })
    costs = compute_costs(tasks, pos, all_faces)
    # Confirm the recomputed rank gate against the archived receipt.
    rank_rows = {}
    for k, (_, group) in tasks.items():
        linear = np.zeros(len(group), dtype=np.float64)
        for key, value in bucket["results"][str(k)]["terms"]:
            if len(key) == 1:
                linear[key[0]] += float(value)
        rho = spearman(costs[k], linear)
        require(rho is not None, "undefined recomputed rank correlation")
        rank_rows[str(k)] = {
            "costMean": float(costs[k].mean()),
            "costMax": float(costs[k].max()),
            "approxRankCheck": rho,
        }
    require(
        all(np.isfinite(row["costMean"]) for row in rank_rows.values()),
        "cost rows")
    # Build selections and audit them before rendering.
    selected = {}
    choices = {}
    for k, (fine_index, group) in tasks.items():
        target = len(levels[fine_index]) - len(levels[k])
        chosen = score.choose(group, scale_costs(costs[k]), target)
        require(chosen is not None, f"infeasible VSIE selection on budget {k}")
        mesh = levels[fine_index].copy()
        for index in chosen:
            a, b = group[index]
            require(mesh.issuperset(a) and mesh.isdisjoint(b), "invalid exchange")
            mesh.difference_update(a)
            mesh.update(b)
        require(len(mesh) == len(levels[k]), "target face count")
        require(pack.base.audit(sorted(mesh), pos) == rim, "topology/boundary audit")
        choices[k] = list(chosen)
        selected[k] = sorted(mesh)
    oblique = json.loads(cmp.DIAGONALS.read_text())["views"]
    all_level_faces = sorted(set().union(*levels))
    views = {}
    for view in range(3, 11):
        args = score.camera(pos, view, [], oblique)
        cache = {triangle: score.raster([triangle], *args)
                 for triangle in all_level_faces}
        reference = score.samples(score.render(source, cache))
        views[view] = (cache, reference)
    results = {}
    for k, (fine_index, group) in tasks.items():
        row = quality["results"][str(k)]
        stock = row["stock"]
        stock_views = stock["views"][3:]
        stock_surface = stock["surface"]
        selected_views = []
        for view in range(3, 11):
            cache, reference = views[view]
            image = score.samples(score.render(selected[k], cache))
            selected_views.append(score.metrics(reference, image))
        transfer = score.aggregate(selected_views)
        surface = cmp.surface_metrics(
            (pos, sorted(source)), (pos, selected[k]), 20000, 20261221)
        wins = sum(a["sse"] < b["sse"] for a, b in zip(selected_views, stock_views))
        checks = {
            "sse95": 100 * transfer["sse"] <= 95 * stock["transfer"]["sse"],
            "wins6": wins >= 6,
            "ssim": transfer["ssim"] >= stock["transfer"]["ssim"],
            "flip": transfer["grayFlip"] <= stock["transfer"]["grayFlip"],
            "xor": transfer["xor"] <= stock["transfer"]["xor"],
            "distance": surface["chamfer_l1_mean"] <= stock_surface["chamfer_l1_mean"],
            "normal": (surface["normal_consistency_absdot"] >=
                       stock_surface["normal_consistency_absdot"]),
        }
        passed = all(checks.values())
        results[str(k)] = {
            "target": len(levels[k]),
            "groups": len(group),
            "chosen": choices[k],
            "views": selected_views,
            "transfer": transfer,
            "surface": surface,
            "stock": {
                "transfer": stock["transfer"],
                "surface": stock_surface,
                "views": stock_views,
            },
            "wins": wins,
            "checks": {key: bool(value) for key, value in checks.items()},
            "pass": bool(passed),
            "sseChangePercent": 100.0 * transfer["sse"] / stock["transfer"]["sse"] - 100.0,
        }
        print(k, len(levels[k]), "sse%", round(results[str(k)]["sseChangePercent"], 2),
              "wins", wins, "pass", passed, flush=True)
    passed_budgets = sum(results[str(k)]["pass"] for k in tasks)
    report = {
        "scope": "exposed Monkey trace; VSIE rank-gate pass followed by development selection/scoring",
        "candidateCard": str(CARD.relative_to(ROOT)),
        "cardSha256": sha256(CARD),
        "scriptSha256": sha256(Path(__file__)),
        "inputs": {
            "quality": str(QUALITY.relative_to(ROOT)),
            "qualitySha256": sha256(QUALITY),
            "bucket": str(BUCKET.relative_to(ROOT)),
            "bucketSha256": sha256(BUCKET),
            "baseline": str(BASELINE.relative_to(ROOT)),
            "baselineSha256": sha256(BASELINE),
            "streamBinary": str(pack.BINARY.relative_to(ROOT)),
            "streamBinarySha256": sha256(pack.BINARY),
        },
        "settings": {
            "directions": vsie.DIRECTIONS,
            "grid": vsie.GRID,
            "viewWeighting": "projected bounding-box area / source-diagonal^2",
            "scoringViews": 8,
            "scoringViewIndices": list(range(3, 11)),
        },
        "rankRows": rank_rows,
        "results": results,
        "summary": {
            "passedBudgets": int(passed_budgets),
            "budgets": len(tasks),
            "archivedBaselinePasses": {
                "D": sum(
                    baseline["results"][str(k)]["selectors"]["D"]["pass_gate"]
                    for k in tasks),
                "N": sum(
                    baseline["results"][str(k)]["selectors"]["N"]["pass_gate"]
                    for k in tasks),
                "XYZ": sum(
                    quality["results"][str(k)]["pass"] for k in tasks),
            },
            "advance": passed_budgets >= 4,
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
        "passedBudgets": int(passed_budgets),
        "budgets": len(tasks),
        "advance": report["summary"]["advance"],
        "runtimeSeconds": report["runtimeSeconds"],
    }, indent=2))


if __name__ == "__main__":
    main()

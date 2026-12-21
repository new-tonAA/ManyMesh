"""Frozen static 48-direction Fibonacci + N(0.01) rule on Monkey-pattern second-asset stages."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_refinement_meshopt as cmp
import probe_endpoint_refinement as pe
import score_endpoint_refinement as score
import screen_endpoint_geometric_selection as sgeo
from audit_endpoint_surface import Surface, directed
from probe_endpoint_second_asset import (DIAGONALS, ROOT, camera, read_obj, subset_near,
                                         scale as sscale)
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
RESULT = pe.OUT / "endpoint-static-fibonacci-transfer-20261222.json"
WEIGHT_N = 0.01
PATH = (0, 2, 4, 8, 11, 15)
ASSETS = (
    ("torus", "assets/models/torus/torus.obj"),
    ("rounded_cube", "assets/models/rounded_cube/rounded_cube.obj"),
)


def norm(values):
    values = np.asarray(values, dtype=np.float64)
    peak = float(np.max(np.abs(values)))
    return values / peak if peak > 0.0 else values * 0.0


def fibonacci(count=48):
    index = np.arange(count) + 0.5
    polar = np.arccos(1.0 - 2.0 * index / count)
    azimuth = np.pi * (1.0 + 5.0 ** 0.5) * index
    directions = [np.array([np.cos(t) * np.sin(p), np.sin(t) * np.sin(p), np.cos(p)])
                  for t, p in zip(azimuth, polar)]
    scoring = [np.asarray(s, float) / np.sqrt(3.0) for s in DIAGONALS]
    cutoff = np.cos(np.radians(2.0))
    return [d for d in directions if max(abs(float(d @ s)) for s in scoring) < cutoff]


def camera_direction(pos, direction):
    right = np.cross([0.0, 0.0, 1.0], direction)
    if np.linalg.norm(right) < 1e-9:
        right = np.array([1.0, 0.0, 0.0])
    right /= np.linalg.norm(right)
    up = np.cross(direction, right)
    xyz = pos @ np.stack([right, up, direction]).T
    low, high = xyz.min(axis=0), xyz.max(axis=0)
    pad = 0.04 * max(high[0] - low[0], high[1] - low[1])
    x0, y0, x1, y1 = low[0] - pad, low[1] - pad, high[0] + pad, high[1] + pad
    proj = [((x - x0) * (48.0 / (x1 - x0)), (y1 - y) * (48.0 / (y1 - y0)))
            for x, y, _ in xyz.tolist()]
    return xyz.tolist(), proj, (x0, y0, x1, y1)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    directions = fibonacci()
    totals = dict(cells=0, strictSSE=0, sse95=0, ssim=0, flip=0, xor=0, distance=0,
                  normal=0, allChecks=0)
    assets_out = {}
    for name, relative in ASSETS:
        pos, faces0 = read_obj(ROOT / relative)
        faces = len(faces0)
        rim = pe.audit(faces0, pos)
        step = (faces // 2) // 16
        step -= step % 2
        targets = [faces - step * i for i in range(1, 17)]
        raw = pe.generate(pos, faces0, targets)
        levels = {0: set(map(pe.canonical, faces0))}
        for i, (target, response) in enumerate(zip(targets, raw, strict=True), 1):
            tri = np.asarray(response["indices"]).reshape(-1, 3).tolist()
            require(len(tri) == target and pe.audit(tri, pos) == rim, "snapshot")
            levels[i] = set(map(pe.canonical, tri))
        tri_s, area_s, _ = sgeo.triangle_arrays(pos, sorted(levels[0]))
        edges = np.stack([tri_s[:, 1] - tri_s[:, 0], tri_s[:, 2] - tri_s[:, 1],
                          tri_s[:, 0] - tri_s[:, 2]], axis=1)
        h2 = float((area_s * (np.einsum("smk,smk->s", edges, edges) / 3.0)).sum() /
                   area_s.sum())
        full = Surface(sorted(levels[0]), pos)

        def pair(mesh):
            cut = Surface(sorted(mesh), pos)
            forward = directed(full, cut)
            reverse = directed(cut, full)
            return ((forward["distance"] + reverse["distance"]) / 2.0,
                    (forward["normal"] + reverse["normal"]) / 2.0)

        assets_out[name] = dict(stages={})
        for a, b in zip(PATH, PATH[1:]):
            parts, _ = pe.components(levels[a], levels[b])
            group = sorted(((sorted(x), sorted(y)) for x, y in parts),
                           key=lambda part: (part[0][0], len(part[0]), len(part[1])))
            savings = [len(x) - len(y) for x, y in group]
            analysis = pe.analyze(levels[a], levels[b])
            eligible = bool(savings) and min(savings) > 0 and analysis["peak"] <= 128 \
                and analysis["failedDisks"] == 0
            key = f"{a}-{b}"
            if not eligible:
                assets_out[name]["stages"][key] = dict(
                    fineFaces=len(levels[a]), coarseFaces=len(levels[b]), eligible=False,
                    minSaving=min(savings) if savings else None, peak=analysis["peak"],
                    failedDisks=analysis["failedDisks"])
                print(name, key, "ineligible", flush=True)
                continue
            saving, _ = subset_near(savings, sum(savings) // 2)
            target = len(levels[a]) - saving
            n_raw = [sgeo.operation_costs(pos, x, y, h2)["N"] for x, y in group]
            N = np.asarray(n_raw, float)
            n_min = N[score.choose(group, sscale(N), saving)].sum()
            n_rel = N / n_min
            stock = np.asarray(pe.generate(pos, faces0, [target])[0]["indices"]
                               ).reshape(-1, 3).tolist()
            stock_set = set(map(pe.canonical, stock))
            require(len(stock) == target and pe.audit(stock, pos) == rim, "stock")
            stock_distance, stock_normal = pair(stock_set)
            stock_surface = cmp.surface_metrics((pos, sorted(levels[0])),
                                                (pos, sorted(stock_set)), 20000, 20261221)
            need = set(levels[a]) | {f for _, y in group for f in y} | levels[0] | stock_set
            lin_avg = np.zeros(len(group))
            for direction in directions:
                xyz, proj, box = camera_direction(pos, direction)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(levels[0], cache))
                lin_avg += score.deltas(group, levels[a], cache, reference).astype(float)
            chosen = score.choose(group, sscale(norm(lin_avg) + WEIGHT_N * n_rel), saving)
            mesh = levels[a].copy()
            for n in chosen:
                x, y = group[n]
                require(mesh.issuperset(x) and mesh.isdisjoint(y), "patch")
                mesh.difference_update(x)
                mesh.update(y)
            require(len(mesh) == target and pe.audit(sorted(mesh), pos) == rim,
                    "eligibility")
            row = dict(cells=0, strictSSE=0, sse95=0, ssim=0, flip=0, xor=0,
                       distance=0, normal=0, allChecks=0)
            for signs in DIAGONALS:
                xyz, proj, box = camera(pos, signs)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(levels[0], cache))
                image = score.metrics(reference, score.samples(score.render(mesh, cache)))
                stock_image = score.metrics(reference,
                                            score.samples(score.render(stock_set, cache)))
                distance, normal = pair(mesh)
                surface = cmp.surface_metrics((pos, sorted(levels[0])), (pos, sorted(mesh)),
                                              20000, 20261221)
                checks = dict(
                    strictSSE=bool(image["sse"] < stock_image["sse"]),
                    sse95=bool(100 * image["sse"] <= 95 * stock_image["sse"]),
                    ssim=bool(image["ssim"] >= stock_image["ssim"]),
                    flip=bool(image["grayFlip"] <= stock_image["grayFlip"]),
                    xor=bool(image["xor"] <= stock_image["xor"]),
                    distance=bool(distance <= stock_distance and
                                  surface["chamfer_l1_mean"] <= stock_surface["chamfer_l1_mean"]),
                    normal=bool(normal >= stock_normal and
                                surface["normal_consistency_absdot"] >=
                                stock_surface["normal_consistency_absdot"]))
                all_checks = all(checks[x] for x in ("strictSSE", "ssim", "flip", "xor",
                                                     "distance", "normal"))
                row["cells"] += 1
                for ck in ("strictSSE", "sse95", "ssim", "flip", "xor", "distance", "normal"):
                    row[ck] += int(checks[ck])
                    totals[ck] += int(checks[ck])
                row["allChecks"] += int(all_checks)
                totals["allChecks"] += int(all_checks)
                totals["cells"] += 1
            assets_out[name]["stages"][key] = dict(
                fineFaces=len(levels[a]), coarseFaces=len(levels[b]), eligible=True,
                operations=len(group), targetFaces=target, totals=row)
            print(name, key, row, flush=True)
    report = dict(weightN=WEIGHT_N, path=PATH, directions=len(directions), totals=totals,
                  assets=assets_out,
                  script=sha256(Path(__file__)), python=sys.version,
                  numpy=np.__version__, psutil=psutil.__version__,
                  seconds=perf_counter() - start)
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("totals", totals, "seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

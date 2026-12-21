"""Exploratory geometric-regularized in-view endpoint selection (not pre-registered)."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_refinement_meshopt as cmp
import pack_endpoint_refinement as pack
import probe_endpoint_refinement as pe
import score_endpoint_refinement as score
import screen_endpoint_geometric_selection as geo
from audit_endpoint_surface import Surface, directed
from probe_endpoint_second_asset import (DIAGONALS, ROOT, camera, read_obj, subset_near,
                                         scale as scale_signed)
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
RESULT = pack.base.OUT / "endpoint-regularized-selection-20261231.json"
GEOMETRIC = pack.base.OUT / "endpoint-geometric-selection-20261226.json"
SURFACE = pack.base.OUT / "endpoint-view-dependent-surface-20261230.json"
MONKEY_CONFIGS = ((0.5, 0.0), (0.5, 0.1), (0.5, 0.25), (0.5, 0.5), (0.5, 1.0))
SECOND_ASSETS = (
    ("torus", "assets/models/torus/torus.obj", ((0, 12), (12, 16))),
    ("rounded_cube", "assets/models/rounded_cube/rounded_cube.obj",
     ((0, 6), (6, 7), (7, 16))),
)


def norm(values):
    values = np.asarray(values, dtype=np.float64)
    peak = float(np.max(np.abs(values)))
    return values / peak if peak > 0.0 else values * 0.0


def continuous_pair(full, pos, faces):
    cut = Surface(faces, pos)
    forward = directed(full, cut)
    reverse = directed(cut, full)
    return ((forward["distance"] + reverse["distance"]) / 2.0,
            (forward["normal"] + reverse["normal"]) / 2.0)


def checks_for(image, stock_image, distance, normal, stock_distance, stock_normal):
    checks = dict(
        strictSSE=bool(image["sse"] < stock_image["sse"]),
        sse95=bool(100 * image["sse"] <= 95 * stock_image["sse"]),
        ssim=bool(image["ssim"] >= stock_image["ssim"]),
        flip=bool(image["grayFlip"] <= stock_image["grayFlip"]),
        xor=bool(image["xor"] <= stock_image["xor"]),
        distance=bool(distance <= stock_distance),
        normal=bool(normal >= stock_normal))
    all_checks = all(checks[x] for x in ("strictSSE", "ssim", "flip", "xor",
                                         "distance", "normal"))
    return checks, all_checks


def monkey_section(start):
    prior, pos, rim, levels = pack.fan.get_levels()
    packed = json.loads(pack.RESULT.read_text())
    require(packed["binary"] == sha256(pack.BINARY) and
            packed["script"] == sha256(Path(pack.__file__)), "stream identity")
    coarse, source, events, _ = pack.decode(pack.BINARY.read_bytes())
    require(source == levels[0] and coarse == levels[16], "stream ends")
    q = json.loads(score.RESULT.read_text())
    geom = json.loads(GEOMETRIC.read_text())
    surf = json.loads(SURFACE.read_text())
    require(geom["script"] == sha256(Path(geo.__file__)), "geometric receipt")
    require(surf["prior"] == sha256(pack.base.OUT / "endpoint-view-dependent-selection-20261228.json"),
            "surface receipt")
    oblique = json.loads(cmp.DIAGONALS.read_text())["views"]
    path = packed["path"]
    tasks = {}
    for stage, (i, j) in enumerate(zip(path, path[1:])):
        if j - i <= 1:
            continue
        tasks[str((i + j) // 2)] = (i, [(a, b) for s, a, b in events if s == stage])
    all_faces = sorted(set().union(*levels))
    views = []
    for j in range(3, 11):
        args = score.camera(pos, j, [], oblique)
        cache = {t: score.raster([t], *args) for t in all_faces}
        views.append((cache, score.samples(score.render(source, cache))))
    full = Surface(source, pos)
    configs = {}
    for ld, ln in MONKEY_CONFIGS:
        key = f"D{ld:g}N{ln:g}"
        totals = dict(cells=0, strictSSE=0, sse95=0, ssim=0, flip=0, xor=0,
                      distance=0, normal=0, allChecks=0)
        by_budget = {}
        for sk, (i, group) in tasks.items():
            k = int(sk)
            target = len(levels[i]) - len(levels[k])
            D = norm(np.asarray(geom["results"][sk]["selectors"]["D"]["costs"], float))
            N = norm(np.asarray(geom["results"][sk]["selectors"]["N"]["costs"], float))
            stock = q["results"][sk]["stock"]["views"][3:]
            stc = surf["results"][sk]["stock"]
            passed = 0
            for v in range(8):
                cache, ref = views[v]
                lin = norm(score.deltas(group, levels[i], cache, ref).astype(float))
                chosen = score.choose(group, scale_signed(lin + ld * D + ln * N), target)
                mesh = levels[i].copy()
                for n in chosen:
                    a, b = group[n]
                    require(mesh.issuperset(a) and mesh.isdisjoint(b), "patch")
                    mesh.difference_update(a)
                    mesh.update(b)
                require(len(mesh) == len(levels[k]) and
                        pack.base.audit(sorted(mesh), pos) == rim, "eligibility")
                image = score.metrics(ref, score.samples(score.render(mesh, cache)))
                distance, normal = continuous_pair(full, pos, sorted(mesh))
                checks, all_checks = checks_for(image, stock[v], distance, normal,
                                                stc["distance"], stc["normal"])
                for ck in ("strictSSE", "sse95", "ssim", "flip", "xor", "distance", "normal"):
                    totals[ck] += int(checks[ck])
                totals["allChecks"] += int(all_checks)
                totals["cells"] += 1
                passed += int(all_checks)
            by_budget[sk] = passed
        configs[key] = dict(lambdaD=ld, lambdaN=ln, totals=totals, allChecksByBudget=by_budget)
        print("monkey", key, totals, by_budget, flush=True)
    return dict(configs=configs, seconds=perf_counter() - start)


def second_asset_section(start):
    configs = ("linear", "D0.5N0.25", "Donly", "Nonly")
    out = {}
    for name, relative, stages in SECOND_ASSETS:
        path = ROOT / relative
        pos, faces0 = read_obj(path)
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
        tri_s, area_s, _ = geo.triangle_arrays(pos, sorted(levels[0]))
        edges = np.stack([tri_s[:, 1] - tri_s[:, 0], tri_s[:, 2] - tri_s[:, 1],
                          tri_s[:, 0] - tri_s[:, 2]], axis=1)
        h2 = float((area_s * (np.einsum("smk,smk->s", edges, edges) / 3.0)).sum() / area_s.sum())
        full = Surface(sorted(levels[0]), pos)
        asset_row = dict(stages={})
        for a, b in stages:
            parts, _ = pe.components(levels[a], levels[b])
            group = sorted(((sorted(left), sorted(right)) for left, right in parts),
                           key=lambda part: (part[0][0], len(part[0]), len(part[1])))
            reverse = {pe.canonical((x, z, y)) for x, y, z in levels[a]} & levels[b]
            savings = [len(x) - len(y) for x, y in group]
            require(not reverse and all(s > 0 for s in savings), "stage")
            saving, _ = subset_near(savings, sum(savings) // 2)
            target_faces = len(levels[a]) - saving
            stock = np.asarray(pe.generate(pos, faces0, [target_faces])[0]["indices"]
                               ).reshape(-1, 3).tolist()
            stock_set = set(map(pe.canonical, stock))
            require(len(stock) == target_faces and pe.audit(stock, pos) == rim, "stock")
            stock_distance, stock_normal = continuous_pair(full, pos, sorted(stock_set))
            d_raw, n_raw = [], []
            for x, y in group:
                costs = geo.operation_costs(pos, x, y, h2)
                d_raw.append(costs["D"])
                n_raw.append(costs["N"])
            D, N = norm(d_raw), norm(n_raw)
            need = set(levels[a]) | {f for _, y in group for f in y} | levels[0] | stock_set
            row = dict(fine=a, coarse=b, targetFaces=target_faces, operations=len(group),
                       stockContinuous=dict(distance=stock_distance, normal=stock_normal),
                       stockContinuousFaces=len(stock_set), configs={})
            cached = []
            for signs in DIAGONALS:
                xyz, proj, box = camera(pos, signs)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(levels[0], cache))
                lin = norm(score.deltas(group, levels[a], cache, reference).astype(float))
                cached.append((cache, reference, lin))
            for cfg in configs:
                totals = dict(cells=0, strictSSE=0, sse95=0, ssim=0, flip=0, xor=0,
                              distance=0, normal=0, allChecks=0)
                for v, (cache, reference, lin) in enumerate(cached):
                    if cfg == "linear":
                        cost = lin
                    elif cfg == "D0.5N0.25":
                        cost = lin + 0.5 * D + 0.25 * N
                    elif cfg == "Donly":
                        cost = D
                    else:
                        cost = N
                    chosen = score.choose(group, scale_signed(cost), saving)
                    mesh = levels[a].copy()
                    for n in chosen:
                        x, y = group[n]
                        require(mesh.issuperset(x) and mesh.isdisjoint(y), "patch")
                        mesh.difference_update(x)
                        mesh.update(y)
                    require(len(mesh) == target_faces and pe.audit(sorted(mesh), pos) == rim,
                            "eligibility")
                    image = score.metrics(reference, score.samples(score.render(mesh, cache)))
                    stock_image = score.metrics(reference,
                                                score.samples(score.render(stock_set, cache)))
                    distance, normal = continuous_pair(full, pos, sorted(mesh))
                    checks, all_checks = checks_for(image, stock_image, distance, normal,
                                                    stock_distance, stock_normal)
                    for ck in ("strictSSE", "sse95", "ssim", "flip", "xor", "distance", "normal"):
                        totals[ck] += int(checks[ck])
                    totals["allChecks"] += int(all_checks)
                    totals["cells"] += 1
                row["configs"][cfg] = totals
                print(name, f"{a}-{b}", cfg, totals, flush=True)
            asset_row["stages"][f"{a}-{b}"] = row
        out[name] = asset_row
    return dict(assets=out, seconds=perf_counter() - start)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    report = dict(monkey=monkey_section(start), secondAssets=second_asset_section(start),
                  script=sha256(Path(__file__)), python=sys.version,
                  numpy=np.__version__, psutil=psutil.__version__)
    report["seconds"] = perf_counter() - start
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

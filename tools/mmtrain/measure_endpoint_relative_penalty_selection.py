"""Exploratory relative-scaled geometric penalty (a=5, b=0.5) on three assets."""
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
                                         scale as sscale)
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
RESULT = pack.base.OUT / "endpoint-relative-penalty-20261231.json"
GEOMETRIC = pack.base.OUT / "endpoint-geometric-selection-20261226.json"
SURFACE = pack.base.OUT / "endpoint-view-dependent-surface-20261230.json"
A_WEIGHT = 5.0
B_WEIGHT = 0.5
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
    cut = Surface(sorted(faces), pos)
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
    totals = dict(cells=0, strictSSE=0, sse95=0, ssim=0, flip=0, xor=0, distance=0,
                  normal=0, allChecks=0)
    changes, by_budget = [], {}
    for sk, (i, group) in tasks.items():
        k = int(sk)
        target = len(levels[i]) - len(levels[k])
        D = np.asarray(geom["results"][sk]["selectors"]["D"]["costs"], float)
        N = np.asarray(geom["results"][sk]["selectors"]["N"]["costs"], float)
        d_min = D[score.choose(group, sscale(D), target)].sum()
        n_min = N[score.choose(group, sscale(N), target)].sum()
        d_rel, n_rel = D / d_min, N / n_min
        stock = q["results"][sk]["stock"]["views"][3:]
        stc = surf["results"][sk]["stock"]
        passed = 0
        for v in range(8):
            cache, ref = views[v]
            lin = norm(score.deltas(group, levels[i], cache, ref).astype(float))
            chosen = score.choose(group, sscale(lin + A_WEIGHT * d_rel + B_WEIGHT * n_rel),
                                  target)
            mesh = levels[i].copy()
            for n in chosen:
                a, b = group[n]
                require(mesh.issuperset(a) and mesh.isdisjoint(b), "patch")
                mesh.difference_update(a)
                mesh.update(b)
            require(len(mesh) == len(levels[k]) and
                    pack.base.audit(sorted(mesh), pos) == rim, "eligibility")
            image = score.metrics(ref, score.samples(score.render(mesh, cache)))
            distance, normal = continuous_pair(full, pos, mesh)
            checks, all_checks = checks_for(image, stock[v], distance, normal,
                                            stc["distance"], stc["normal"])
            for ck in ("strictSSE", "sse95", "ssim", "flip", "xor", "distance", "normal"):
                totals[ck] += int(checks[ck])
            totals["allChecks"] += int(all_checks)
            totals["cells"] += 1
            passed += int(all_checks)
            changes.append(100.0 * image["sse"] / stock[v]["sse"] - 100.0)
        by_budget[sk] = passed
    return dict(totals=totals, allChecksByBudget=by_budget,
                meanSSEChangePercent=float(np.mean(changes)),
                seconds=perf_counter() - start)


def second_asset_section(start):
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
        h2 = float((area_s * (np.einsum("smk,smk->s", edges, edges) / 3.0)).sum() /
                   area_s.sum())
        full = Surface(sorted(levels[0]), pos)
        assets_row = dict(stages={})
        for a, b in stages:
            parts, _ = pe.components(levels[a], levels[b])
            group = sorted(((sorted(left), sorted(right)) for left, right in parts),
                           key=lambda part: (part[0][0], len(part[0]), len(part[1])))
            savings = [len(x) - len(y) for x, y in group]
            saving, _ = subset_near(savings, sum(savings) // 2)
            target_faces = len(levels[a]) - saving
            stock = np.asarray(pe.generate(pos, faces0, [target_faces])[0]["indices"]
                               ).reshape(-1, 3).tolist()
            stock_set = set(map(pe.canonical, stock))
            stock_distance, stock_normal = continuous_pair(full, pos, stock_set)
            d_raw, n_raw = [], []
            for x, y in group:
                costs = geo.operation_costs(pos, x, y, h2)
                d_raw.append(costs["D"])
                n_raw.append(costs["N"])
            D, N = np.asarray(d_raw, float), np.asarray(n_raw, float)
            d_min = D[score.choose(group, sscale(D), saving)].sum()
            n_min = N[score.choose(group, sscale(N), saving)].sum()
            need = set(levels[a]) | {f for _, y in group for f in y} | levels[0] | stock_set
            totals = dict(cells=0, strictSSE=0, sse95=0, ssim=0, flip=0, xor=0,
                          distance=0, normal=0, allChecks=0)
            changes = []
            for signs in DIAGONALS:
                xyz, proj, box = camera(pos, signs)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(levels[0], cache))
                lin = norm(score.deltas(group, levels[a], cache, reference).astype(float))
                chosen = score.choose(
                    group, sscale(lin + A_WEIGHT * (D / d_min) + B_WEIGHT * (N / n_min)),
                    saving)
                mesh = levels[a].copy()
                for n in chosen:
                    x, y = group[n]
                    require(mesh.issuperset(x) and mesh.isdisjoint(y), "patch")
                    mesh.difference_update(x)
                    mesh.update(y)
                require(len(mesh) == target_faces and pe.audit(sorted(mesh), pos) == rim,
                        "eligibility")
                image = score.metrics(reference, score.samples(score.render(mesh, cache)))
                stock_image = score.metrics(reference, score.samples(score.render(stock_set, cache)))
                distance, normal = continuous_pair(full, pos, mesh)
                checks, all_checks = checks_for(image, stock_image, distance, normal,
                                                stock_distance, stock_normal)
                for ck in ("strictSSE", "sse95", "ssim", "flip", "xor", "distance", "normal"):
                    totals[ck] += int(checks[ck])
                totals["allChecks"] += int(all_checks)
                totals["cells"] += 1
                changes.append(100.0 * image["sse"] / stock_image["sse"] - 100.0)
            assets_row["stages"][f"{a}-{b}"] = dict(
                targetFaces=target_faces, operations=len(group), totals=totals,
                meanSSEChangePercent=float(np.mean(changes)))
            print(name, f"{a}-{b}", totals, round(float(np.mean(changes)), 1), flush=True)
        out[name] = assets_row
    return dict(assets=out, seconds=perf_counter() - start)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    monkey = monkey_section(start)
    print("monkey", monkey["totals"], monkey["allChecksByBudget"],
          round(monkey["meanSSEChangePercent"], 1), flush=True)
    second = second_asset_section(start)
    report = dict(aWeight=A_WEIGHT, bWeight=B_WEIGHT, monkey=monkey, secondAssets=second,
                  script=sha256(Path(__file__)), python=sys.version,
                  numpy=np.__version__, psutil=psutil.__version__)
    report["seconds"] = perf_counter() - start
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

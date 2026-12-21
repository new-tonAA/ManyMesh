"""Exploratory geometry-penalized in-view endpoint selection grid (not pre-registered)."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil
import scipy
import skimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_refinement_meshopt as cmp
import pack_endpoint_refinement as pack
import score_endpoint_refinement as score
import screen_endpoint_geometric_selection as geo
from probe_refinement_support import require, sha256

RESULT = pack.base.OUT / "endpoint-constrained-selection-20261229.json"
GEOMETRIC = pack.base.OUT / "endpoint-geometric-selection-20261226.json"
LAMBDAS = (0.02, 0.05, 0.1, 0.2)
PENALTIES = ("N", "D")


def scaled(cost):
    cost = np.asarray(cost, dtype=np.float64)
    peak = float(np.max(np.abs(cost))) if cost.size else 0.0
    if peak == 0.0:
        return np.zeros(cost.shape, dtype=np.int64)
    return np.rint(cost / peak * 1e12).astype(np.int64)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    prior, pos, rim, levels = pack.fan.get_levels()
    packed = json.loads(pack.RESULT.read_text())
    require(packed["binary"] == sha256(pack.BINARY) and
            packed["script"] == sha256(Path(pack.__file__)), "stream identity")
    coarse, source, events, _ = pack.decode(pack.BINARY.read_bytes())
    require(source == levels[0] and coarse == levels[16], "stream ends")
    q = json.loads(score.RESULT.read_text())
    require(sha256(Path(score.__file__)) == q["script"], "scoring identity")
    geo_receipt = json.loads(GEOMETRIC.read_text())
    require(geo_receipt["script"] == sha256(Path(geo.__file__)), "geometric receipt")
    oblique = json.loads(cmp.DIAGONALS.read_text())["views"]
    path = packed["path"]
    tasks = {}
    for stage, (i, j) in enumerate(zip(path, path[1:])):
        if j - i <= 1:
            continue
        k = (i + j) // 2
        tasks[k] = (i, [(a, b) for s, a, b in events if s == stage])
    require(list(tasks) == [1, 3, 6, 9, 13], "budget grid")
    all_faces = sorted(set().union(*levels))
    views = []
    for j in range(3, 11):
        args = score.camera(pos, j, [], oblique)
        cache = {t: score.raster([t], *args) for t in all_faces}
        reference = score.samples(score.render(source, cache))
        views.append((cache, reference))
    stock = {k: q["results"][str(k)]["stock"] for k in tasks}
    lins = {k: [score.deltas(group, levels[i], cache, ref).astype(np.float64)
                for cache, ref in views] for k, (i, group) in tasks.items()}
    totals = {}
    rows = {}
    for name in PENALTIES:
        for lam in LAMBDAS:
            key = f"{name}:{lam:g}"
            row = dict(penalty=name, lambdaValue=lam, cells=0, strictSSE=0, sse95=0,
                       ssim=0, flip=0, xor=0, distance=0, normal=0, allChecks=0,
                       byBudget={})
            for k, (i, group) in tasks.items():
                target = len(levels[i]) - len(levels[k])
                pen = np.asarray(geo_receipt["results"][str(k)]["selectors"][name]["costs"],
                                 dtype=np.float64)
                pen = pen / (np.max(np.abs(pen)) or 1.0)
                cells = []
                for v in range(8):
                    lin = lins[k][v]
                    norm = lin / (np.max(np.abs(lin)) or 1.0)
                    chosen = score.choose(group, scaled(norm + lam * pen), target)
                    require(chosen is not None, "infeasible selection")
                    mesh = levels[i].copy()
                    for n in chosen:
                        a, b = group[n]
                        require(mesh.issuperset(a) and mesh.isdisjoint(b), "patch")
                        mesh.difference_update(a)
                        mesh.update(b)
                    require(len(mesh) == len(levels[k]) and
                            pack.base.audit(sorted(mesh), pos) == rim, "eligibility")
                    cache, ref = views[v]
                    image = score.metrics(ref, score.samples(score.render(mesh, cache)))
                    surface = cmp.surface_metrics((pos, sorted(source)), (pos, sorted(mesh)),
                                                  20000, 20261221)
                    base = stock[k]["views"][3 + v]
                    surf0 = stock[k]["surface"]
                    checks = dict(
                        strictSSE=bool(image["sse"] < base["sse"]),
                        sse95=bool(100 * image["sse"] <= 95 * base["sse"]),
                        ssim=bool(image["ssim"] >= base["ssim"]),
                        flip=bool(image["grayFlip"] <= base["grayFlip"]),
                        xor=bool(image["xor"] <= base["xor"]),
                        distance=bool(surface["chamfer_l1_mean"] <= surf0["chamfer_l1_mean"]),
                        normal=bool(surface["normal_consistency_absdot"] >=
                                    surf0["normal_consistency_absdot"]))
                    all_checks = all(checks[x] for x in ("strictSSE", "ssim", "flip", "xor",
                                                         "distance", "normal"))
                    for ck in ("strictSSE", "sse95", "ssim", "flip", "xor", "distance", "normal"):
                        row[ck] += int(checks[ck])
                    row["allChecks"] += int(all_checks)
                    row["cells"] += 1
                    cells.append(dict(view=v, sseChangePercent=100.0 * image["sse"] / base["sse"] - 100.0,
                                      checks=checks, allChecks=all_checks))
                passed = sum(int(c["allChecks"]) for c in cells)
                row["byBudget"][str(k)] = dict(allChecks=passed,
                                               sseWins=sum(int(c["checks"]["strictSSE"]) for c in cells),
                                               distancePass=sum(int(c["checks"]["distance"]) for c in cells),
                                               normalPass=sum(int(c["checks"]["normal"]) for c in cells))
            totals[key] = {x: row[x] for x in ("cells", "strictSSE", "sse95", "ssim", "flip",
                                               "xor", "distance", "normal", "allChecks")}
            rows[key] = row
            print(key, totals[key], flush=True)
    report = dict(rows=rows, totals=totals, script=sha256(Path(__file__)),
                  helpers={p.name: sha256(p) for p in (
                      pack.RESULT, pack.BINARY, score.RESULT, Path(score.__file__),
                      Path(geo.__file__), GEOMETRIC, cmp.DIAGONALS,
                      pack.base.HERE / "gray_flip.py",
                      pack.base.HERE / "cluster_decoder_surface_quality.py")},
                  scipy=scipy.__version__, skimage=skimage.__version__,
                  python=sys.version, numpy=np.__version__, psutil=psutil.__version__,
                  seconds=perf_counter() - start)
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)


if __name__ == "__main__":
    main()

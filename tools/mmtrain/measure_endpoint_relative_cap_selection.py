"""Exploratory relative geometric-cost cap selection on the frozen Monkey trace."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_refinement_meshopt as cmp
import pack_endpoint_refinement as pack
import score_endpoint_refinement as score
from audit_endpoint_surface import Surface, directed
from probe_endpoint_second_asset import scale as sscale
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
RESULT = pack.base.OUT / "endpoint-relative-cap-20261231.json"
GEOMETRIC = pack.base.OUT / "endpoint-geometric-selection-20261226.json"
SURFACE = pack.base.OUT / "endpoint-view-dependent-surface-20261230.json"
EPSILONS = (0.05, 0.1, 0.2, 0.4)
LAMBDAS = np.geomspace(1e-3, 1e4, 60)


def norm(values):
    values = np.asarray(values, dtype=np.float64)
    peak = float(np.max(np.abs(values)))
    return values / peak if peak > 0.0 else values * 0.0


def pair(full, pos, mesh):
    cut = Surface(mesh, pos)
    forward = directed(full, cut)
    reverse = directed(cut, full)
    return ((forward["distance"] + reverse["distance"]) / 2.0,
            (forward["normal"] + reverse["normal"]) / 2.0)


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
    stage = {}
    for sk, (i, group) in tasks.items():
        k = int(sk)
        target = len(levels[i]) - len(levels[k])
        D = np.asarray(geom["results"][sk]["selectors"]["D"]["costs"], float)
        N = np.asarray(geom["results"][sk]["selectors"]["N"]["costs"], float)
        d_min = D[score.choose(group, sscale(D), target)].sum()
        n_min = N[score.choose(group, sscale(N), target)].sum()
        G = D / d_min + N / n_min
        g_min = G[score.choose(group, sscale(G), target)].sum()
        stage[sk] = dict(i=i, group=group, target=target, D=D, N=N, G=G, Gmin=float(g_min),
                         Dmin=float(d_min), Nmin=float(n_min), Gnorm=norm(G))
    totals = {eps: dict(cells=0, feasible=0, strictSSE=0, sse95=0, ssim=0, flip=0, xor=0,
                        distance=0, normal=0, allChecks=0) for eps in EPSILONS}
    by_budget = {eps: {} for eps in EPSILONS}
    for eps in EPSILONS:
        row = totals[eps]
        for sk, info in stage.items():
            i, group, target = info["i"], info["group"], info["target"]
            k = int(sk)
            stock = q["results"][sk]["stock"]["views"][3:]
            stc = surf["results"][sk]["stock"]
            budget_all = 0
            for v in range(8):
                cache, ref = views[v]
                lin = score.deltas(group, levels[i], cache, ref).astype(float)
                lnorm = norm(lin)
                candidates = []
                for lam in LAMBDAS:
                    chosen = score.choose(group, sscale(lnorm + lam * info["Gnorm"]), target)
                    if info["G"][chosen].sum() <= (1.0 + eps) * info["Gmin"]:
                        candidates.append((lin[chosen].sum(), chosen))
                feasible = bool(candidates)
                if feasible:
                    _, chosen = min(candidates, key=lambda item: item[0])
                else:
                    chosen = score.choose(group, sscale(lnorm + 1e4 * info["Gnorm"]), target)
                mesh = levels[i].copy()
                for n in chosen:
                    a, b = group[n]
                    require(mesh.issuperset(a) and mesh.isdisjoint(b), "patch")
                    mesh.difference_update(a)
                    mesh.update(b)
                require(len(mesh) == len(levels[k]) and
                        pack.base.audit(sorted(mesh), pos) == rim, "eligibility")
                image = score.metrics(ref, score.samples(score.render(mesh, cache)))
                distance, normal = pair(full, pos, sorted(mesh))
                checks = dict(
                    strictSSE=bool(image["sse"] < stock[v]["sse"]),
                    sse95=bool(100 * image["sse"] <= 95 * stock[v]["sse"]),
                    ssim=bool(image["ssim"] >= stock[v]["ssim"]),
                    flip=bool(image["grayFlip"] <= stock[v]["grayFlip"]),
                    xor=bool(image["xor"] <= stock[v]["xor"]),
                    distance=bool(distance <= stc["distance"]),
                    normal=bool(normal >= stc["normal"]))
                all_checks = all(checks[x] for x in ("strictSSE", "ssim", "flip", "xor",
                                                     "distance", "normal"))
                row["cells"] += 1
                row["feasible"] += int(feasible)
                for ck in ("strictSSE", "sse95", "ssim", "flip", "xor", "distance", "normal"):
                    row[ck] += int(checks[ck])
                row["allChecks"] += int(all_checks)
                budget_all += int(all_checks)
            by_budget[eps][sk] = budget_all
        print("eps", eps, totals[eps], by_budget[eps], flush=True)
    report = dict(totals=totals, allChecksByBudget={f"{e:g}": b for e, b in by_budget.items()},
                  stageGmin={sk: info["Gmin"] for sk, info in stage.items()},
                  script=sha256(Path(__file__)), python=sys.version,
                  numpy=np.__version__, psutil=psutil.__version__)
    report["seconds"] = perf_counter() - start
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

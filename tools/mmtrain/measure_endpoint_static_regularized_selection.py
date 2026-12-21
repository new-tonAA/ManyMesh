"""Exploratory static (view-independent) D/N-regularized exchange selection."""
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
RESULT = pack.base.OUT / "endpoint-static-regularized-20261231.json"
GEOMETRIC = pack.base.OUT / "endpoint-geometric-selection-20261226.json"
SURFACE = pack.base.OUT / "endpoint-view-dependent-surface-20261230.json"
BETAS = (0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08)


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

    def pair(mesh):
        cut = Surface(sorted(mesh), pos)
        forward = directed(full, cut)
        reverse = directed(cut, full)
        return ((forward["distance"] + reverse["distance"]) / 2.0,
                (forward["normal"] + reverse["normal"]) / 2.0)

    results = {}
    for beta in BETAS:
        key = f"{beta:g}"
        rows = {}
        passed_continuous = passed_sampled = 0
        for sk, (i, group) in tasks.items():
            k = int(sk)
            target = len(levels[i]) - len(levels[k])
            D = np.asarray(geom["results"][sk]["selectors"]["D"]["costs"], float)
            N = np.asarray(geom["results"][sk]["selectors"]["N"]["costs"], float)
            d_min = D[score.choose(group, sscale(D), target)].sum()
            n_min = N[score.choose(group, sscale(N), target)].sum()
            chosen = score.choose(group, sscale(D / d_min + beta * (N / n_min)), target)
            mesh = levels[i].copy()
            for n in chosen:
                a, b = group[n]
                require(mesh.issuperset(a) and mesh.isdisjoint(b), "patch")
                mesh.difference_update(a)
                mesh.update(b)
            require(len(mesh) == len(levels[k]) and
                    pack.base.audit(sorted(mesh), pos) == rim, "eligibility")
            stq = q["results"][sk]["stock"]["views"][3:]
            vals = [score.metrics(ref, score.samples(score.render(mesh, cache)))
                    for cache, ref in views]
            pool_stock = sum(row["sse"] for row in stq)
            pool_mix = sum(row["sse"] for row in vals)
            change = 100.0 * pool_mix / pool_stock - 100.0
            wins = sum(1 for a, b in zip(vals, stq) if a["sse"] < b["sse"])
            ssim = float(np.mean([a["ssim"] for a in vals])) >= float(np.mean([b["ssim"] for b in stq]))
            flip = float(np.mean([a["grayFlip"] for a in vals])) <= float(np.mean([b["grayFlip"] for b in stq]))
            xor = sum(a["xor"] for a in vals) <= sum(b["xor"] for b in stq)
            base_ok = change <= -5.0 and wins >= 6 and ssim and flip and xor
            cd, cn = pair(mesh)
            stc = surf["results"][sk]["stock"]
            cont_dist = cd <= stc["distance"]
            cont_norm = cn >= stc["normal"]
            sm = cmp.surface_metrics((pos, sorted(source)), (pos, sorted(mesh)), 20000, 20261221)
            s0 = q["results"][sk]["stock"]["surface"]
            samp_dist = sm["chamfer_l1_mean"] <= s0["chamfer_l1_mean"]
            samp_norm = sm["normal_consistency_absdot"] >= s0["normal_consistency_absdot"]
            ok_continuous = bool(base_ok and cont_dist and cont_norm)
            ok_sampled = bool(base_ok and samp_dist and samp_norm)
            passed_continuous += int(ok_continuous)
            passed_sampled += int(ok_sampled)
            rows[sk] = dict(sseChangePercent=change, wins=wins, baseOk=bool(base_ok),
                            continuousDistance=bool(cont_dist), continuousNormal=bool(cont_norm),
                            sampledDistance=bool(samp_dist), sampledNormal=bool(samp_norm),
                            passContinuous=ok_continuous, passSampled=ok_sampled,
                            chosen=chosen)
            print("beta", beta, "k", sk, round(change, 1), wins, ok_continuous, ok_sampled,
                  flush=True)
        results[key] = dict(beta=beta, passedContinuous=passed_continuous,
                            passedSampled=passed_sampled, budgets=rows)
    report = dict(results=results, script=sha256(Path(__file__)), python=sys.version,
                  numpy=np.__version__, psutil=psutil.__version__,
                  seconds=perf_counter() - start)
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

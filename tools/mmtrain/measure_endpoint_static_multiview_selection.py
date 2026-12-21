"""Static multi-view (non-scoring direction) exact-budget selection on the frozen trace."""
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
RESULT = pack.base.OUT / "endpoint-static-multiview-20261222.json"
GEOMETRIC = pack.base.OUT / "endpoint-geometric-selection-20261226.json"
SURFACE = pack.base.OUT / "endpoint-view-dependent-surface-20261230.json"
CONFIGS = (("ico12", "none", 0.0), ("ico12", "N", 0.01), ("ico12", "DN", 0.02),
           ("cube18", "none", 0.0))


def direction_sets():
    phi = (1.0 + 5.0 ** 0.5) / 2.0
    ico = []
    for a in (-1.0, 1.0):
        for b in (-1.0, 1.0):
            ico += [(0, a, phi), (0, a, -phi), (a, phi, 0), (a, -phi, 0),
                    (phi, 0, a), (-phi, 0, a)]
    ico = [np.asarray(v, float) / np.linalg.norm(v) for v in ico]
    cube = []
    for s in (-1.0, 1.0):
        for axis in range(3):
            v = np.zeros(3)
            v[axis] = s
            cube.append(v)
    for s1 in (-1.0, 1.0):
        for s2 in (-1.0, 1.0):
            for a, b in ((0, 1), (0, 2), (1, 2)):
                v = np.zeros(3)
                v[a], v[b] = s1, s2
                cube.append(v / np.sqrt(2.0))
    return dict(ico12=ico, cube18=cube)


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


def norm(values):
    values = np.asarray(values, dtype=np.float64)
    peak = float(np.max(np.abs(values)))
    return values / peak if peak > 0.0 else values * 0.0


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
    pos_arr = np.asarray(pos)
    views = []
    for j in range(3, 11):
        args = score.camera(pos, j, [], oblique)
        cache = {t: score.raster([t], *args) for t in all_faces}
        views.append((cache, score.samples(score.render(source, cache))))
    sets = direction_sets()
    averages = {}
    for name, directions in sets.items():
        per_task = {sk: np.zeros(len(group))
                    for sk, (i, group) in tasks.items()}
        for direction in directions:
            xyz, proj, box = camera_direction(pos_arr, direction)
            cache = {t: score.raster([t], xyz, proj, box) for t in all_faces}
            reference = score.samples(score.render(source, cache))
            for sk, (i, group) in tasks.items():
                per_task[sk] += score.deltas(group, levels[i], cache, reference).astype(float)
        averages[name] = {sk: norm(value) for sk, value in per_task.items()}
    full = Surface(source, pos)

    def pair(mesh):
        cut = Surface(sorted(mesh), pos)
        forward = directed(full, cut)
        reverse = directed(cut, full)
        return ((forward["distance"] + reverse["distance"]) / 2.0,
                (forward["normal"] + reverse["normal"]) / 2.0)

    base = {}
    for sk, (i, group) in tasks.items():
        k = int(sk)
        target = len(levels[i]) - len(levels[k])
        D = np.asarray(geom["results"][sk]["selectors"]["D"]["costs"], float)
        N = np.asarray(geom["results"][sk]["selectors"]["N"]["costs"], float)
        d_min = D[score.choose(group, sscale(D), target)].sum()
        n_min = N[score.choose(group, sscale(N), target)].sum()
        base[sk] = dict(i=i, group=group, target=target, k=k,
                        d_rel=D / d_min, n_rel=N / n_min)
    results = {}
    for set_name, penalty, weight in CONFIGS:
        key = f"{set_name}:{penalty}:{weight:g}"
        budgets = {}
        passed_sampled = passed_continuous = 0
        for sk, info in base.items():
            group, target, i, k = info["group"], info["target"], info["i"], info["k"]
            if penalty == "none":
                cost = averages[set_name][sk]
            elif penalty == "N":
                cost = averages[set_name][sk] + weight * info["n_rel"]
            else:
                cost = averages[set_name][sk] + weight * (info["d_rel"] + info["n_rel"])
            chosen = score.choose(group, sscale(cost), target)
            mesh = levels[i].copy()
            for n in chosen:
                a, b = group[n]
                require(mesh.issuperset(a) and mesh.isdisjoint(b), "patch")
                mesh.difference_update(a)
                mesh.update(b)
            require(len(mesh) == len(levels[k]) and
                    pack.base.audit(sorted(mesh), pos) == rim, "eligibility")
            stq = q["results"][sk]["stock"]["views"][3:]
            s0 = q["results"][sk]["stock"]["surface"]
            vals = [score.metrics(ref, score.samples(score.render(mesh, cache)))
                    for cache, ref in views]
            change = 100.0 * sum(r["sse"] for r in vals) / sum(r["sse"] for r in stq) - 100.0
            wins = sum(1 for a, b in zip(vals, stq) if a["sse"] < b["sse"])
            ssim = float(np.mean([a["ssim"] for a in vals])) >= float(np.mean([b["ssim"] for b in stq]))
            flip = float(np.mean([a["grayFlip"] for a in vals])) <= float(np.mean([b["grayFlip"] for b in stq]))
            xor = sum(a["xor"] for a in vals) <= sum(b["xor"] for b in stq)
            sm = cmp.surface_metrics((pos, sorted(source)), (pos, sorted(mesh)), 20000, 20261221)
            samp_dist = sm["chamfer_l1_mean"] <= s0["chamfer_l1_mean"]
            samp_norm = sm["normal_consistency_absdot"] >= s0["normal_consistency_absdot"]
            cd, cn = pair(mesh)
            stc = surf["results"][sk]["stock"]
            cont_dist = cd <= stc["distance"]
            cont_norm = cn >= stc["normal"]
            base_ok = bool(change <= -5.0 and wins >= 6 and ssim and flip and xor)
            ok_sampled = bool(base_ok and samp_dist and samp_norm)
            ok_continuous = bool(base_ok and cont_dist and cont_norm)
            passed_sampled += int(ok_sampled)
            passed_continuous += int(ok_continuous)
            budgets[sk] = dict(sseChangePercent=change, wins=wins, baseOk=base_ok,
                               sampledDistance=bool(samp_dist), sampledNormal=bool(samp_norm),
                               continuousDistance=bool(cont_dist),
                               continuousNormal=bool(cont_norm),
                               passSampled=ok_sampled, passContinuous=ok_continuous)
            print(key, "k", sk, round(change, 1), wins, ok_sampled, ok_continuous, flush=True)
        results[key] = dict(directionSet=set_name, penalty=penalty, weight=weight,
                            passedSampled=passed_sampled,
                            passedContinuous=passed_continuous, budgets=budgets)
    report = dict(configs=results, directionCounts={k: len(v) for k, v in sets.items()},
                  script=sha256(Path(__file__)), python=sys.version,
                  numpy=np.__version__, psutil=psutil.__version__,
                  seconds=perf_counter() - start)
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

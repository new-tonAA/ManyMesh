"""Random exact-savings subset feasibility sampling on the second-asset stages."""
import json
import random
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_refinement_meshopt as cmp
import probe_endpoint_refinement as pe
import score_endpoint_refinement as score
from audit_endpoint_surface import Surface, directed
from probe_endpoint_second_asset import DIAGONALS, ROOT, camera, read_obj, subset_near
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
RESULT = pe.OUT / "endpoint-second-asset-feasibility-20261222.json"
SAMPLES = 250
ASSETS = (
    ("torus", "assets/models/torus/torus.obj", ((0, 12), (12, 16))),
    ("rounded_cube", "assets/models/rounded_cube/rounded_cube.obj",
     ((0, 6), (6, 7), (7, 16))),
)


def sample_subsets(savings, target, count, seed):
    rng = random.Random(seed)
    n = len(savings)
    reach = [set() for _ in range(n + 1)]
    reach[n].add(0)
    for i in range(n - 1, -1, -1):
        for s in reach[i + 1]:
            reach[i].add(s)
            if s + savings[i] <= target:
                reach[i].add(s + savings[i])
    out, tries = set(), 0
    while len(out) < count and tries < count * 60:
        tries += 1
        remaining, chosen, ok = target, [], True
        for i in range(n):
            if remaining == 0:
                break
            options = []
            if remaining in reach[i + 1]:
                options.append(False)
            if remaining - savings[i] >= 0 and remaining - savings[i] in reach[i + 1]:
                options.append(True)
            if not options:
                ok = False
                break
            take = rng.choice(options) if len(options) > 1 else options[0]
            if take:
                chosen.append(i)
                remaining -= savings[i]
        if ok and remaining == 0:
            out.add(tuple(chosen))
    return sorted(out)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    report = dict(assets={}, samples=SAMPLES, script=sha256(Path(__file__)),
                  python=sys.version, numpy=np.__version__, psutil=psutil.__version__)
    for name, relative, stages in ASSETS:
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
            levels[i] = set(map(pe.canonical, tri))
        full = Surface(sorted(levels[0]), pos)

        def pair(mesh):
            cut = Surface(sorted(mesh), pos)
            forward = directed(full, cut)
            reverse = directed(cut, full)
            return ((forward["distance"] + reverse["distance"]) / 2.0,
                    (forward["normal"] + reverse["normal"]) / 2.0)

        report["assets"][name] = dict(stages={})
        for a, b in stages:
            parts, _ = pe.components(levels[a], levels[b])
            group = sorted(((sorted(x), sorted(y)) for x, y in parts),
                           key=lambda part: (part[0][0], len(part[0]), len(part[1])))
            savings = [len(x) - len(y) for x, y in group]
            saving, _ = subset_near(savings, sum(savings) // 2)
            target = len(levels[a]) - saving
            stock = np.asarray(pe.generate(pos, faces0, [target])[0]["indices"]
                               ).reshape(-1, 3).tolist()
            stock_set = set(map(pe.canonical, stock))
            stock_distance, stock_normal = pair(stock_set)
            subsets = sample_subsets(savings, saving, SAMPLES, seed=20261222 + a * 10 + b)
            feasible_distance = feasible_normal = feasible_both = 0
            best = None
            for chosen in subsets:
                mesh = levels[a].copy()
                for n in chosen:
                    left, right = group[n]
                    mesh.difference_update(left)
                    mesh.update(right)
                if len(mesh) != target:
                    continue
                distance, normal = pair(mesh)
                dp = distance <= stock_distance
                np_ = normal >= stock_normal
                feasible_distance += int(dp)
                feasible_normal += int(np_)
                if dp and np_:
                    feasible_both += 1
                    if best is None or distance < best[0]:
                        best = (distance, normal, chosen, mesh)
            image = None
            if best is not None:
                distance, normal, chosen, mesh = best
                need = levels[0] | mesh | stock_set
                vals, stock_vals = [], []
                for signs in DIAGONALS:
                    xyz, proj, box = camera(pos, signs)
                    cache = {t: score.raster([t], xyz, proj, box) for t in need}
                    ref = score.samples(score.render(levels[0], cache))
                    vals.append(score.metrics(ref, score.samples(score.render(mesh, cache))))
                    stock_vals.append(score.metrics(
                        ref, score.samples(score.render(stock_set, cache))))
                change = 100.0 * sum(v["sse"] for v in vals) / sum(
                    v["sse"] for v in stock_vals) - 100.0
                image = dict(sseChangePercent=change,
                             wins=sum(1 for x, y in zip(vals, stock_vals)
                                      if x["sse"] < y["sse"]),
                             distance=distance, normal=normal)
            row = dict(targetFaces=target, sampled=len(subsets),
                       feasibleDistance=feasible_distance, feasibleNormal=feasible_normal,
                       feasibleBoth=feasible_both, stockDistance=stock_distance,
                       stockNormal=stock_normal, bestFeasibleImage=image)
            report["assets"][name]["stages"][f"{a}-{b}"] = row
            print(name, f"{a}-{b}", row, flush=True)
    report["seconds"] = perf_counter() - start
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

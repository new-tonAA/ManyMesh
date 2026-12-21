"""SSE-change summary for the exploratory regularized in-view selections."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_refinement_meshopt as cmp
import pack_endpoint_refinement as pack
import score_endpoint_refinement as score
from probe_endpoint_second_asset import scale as scale_signed
from probe_refinement_support import require, sha256

RESULT = pack.base.OUT / "endpoint-regularized-sse-20261231.json"
GEOMETRIC = pack.base.OUT / "endpoint-geometric-selection-20261226.json"
CONFIGS = ((0.5, 0.0), (0.5, 0.1), (0.5, 0.25), (0.5, 0.5), (0.5, 1.0))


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
    out = {}
    for ld, ln in CONFIGS:
        key = f"D{ld:g}N{ln:g}"
        changes, by_budget = [], {}
        for sk, (i, group) in tasks.items():
            k = int(sk)
            target = len(levels[i]) - len(levels[k])
            D = norm(np.asarray(geom["results"][sk]["selectors"]["D"]["costs"], float))
            N = norm(np.asarray(geom["results"][sk]["selectors"]["N"]["costs"], float))
            stock = [row["sse"] for row in q["results"][sk]["stock"]["views"][3:]]
            rows = []
            for v in range(8):
                cache, ref = views[v]
                lin = norm(score.deltas(group, levels[i], cache, ref).astype(float))
                chosen = score.choose(group, scale_signed(lin + ld * D + ln * N), target)
                mesh = levels[i].copy()
                for n in chosen:
                    a, b = group[n]
                    mesh.difference_update(a)
                    mesh.update(b)
                image = score.metrics(ref, score.samples(score.render(mesh, cache)))
                change = 100.0 * image["sse"] / stock[v] - 100.0
                changes.append(change)
                rows.append(change)
            by_budget[sk] = dict(mean=float(np.mean(rows)), min=float(np.min(rows)),
                                 max=float(np.max(rows)))
        out[key] = dict(mean=float(np.mean(changes)), min=float(np.min(changes)),
                        max=float(np.max(changes)), byBudget=by_budget)
        print(key, round(out[key]["mean"], 1), round(out[key]["min"], 1),
              round(out[key]["max"], 1), flush=True)
    report = dict(results=out, script=sha256(Path(__file__)),
                  helpers={GEOMETRIC.name: sha256(GEOMETRIC),
                           Path(score.__file__).name: sha256(Path(score.__file__))},
                  seconds=perf_counter() - start, numpy=np.__version__)
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)


if __name__ == "__main__":
    main()

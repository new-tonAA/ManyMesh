"""Account and time the faces needed for a per-view stage selection (CPU proxy)."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_refinement_meshopt as cmp
import pack_endpoint_refinement as pack
import score_endpoint_refinement as score
from probe_refinement_support import require, sha256

RESULT = pack.base.OUT / "endpoint-runtime-selection-cost-20261229.json"
PRIOR = pack.base.OUT / "endpoint-view-dependent-selection-20261228.json"


def scale(lin):
    lin = np.asarray(lin, dtype=np.float64)
    peak = float(np.max(np.abs(lin)))
    return np.rint(lin / peak * 1e12).astype(np.int64) if peak > 0.0 else np.zeros(
        lin.shape, dtype=np.int64)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    prior, pos, rim, levels = pack.fan.get_levels()
    packed = json.loads(pack.RESULT.read_text())
    require(packed["binary"] == sha256(pack.BINARY) and
            packed["script"] == sha256(Path(pack.__file__)), "stream identity")
    coarse, source, events, _ = pack.decode(pack.BINARY.read_bytes())
    require(source == levels[0] and coarse == levels[16], "stream ends")
    archived = json.loads(PRIOR.read_text())
    require(archived["helpers"][Path(score.__file__).name] ==
            sha256(Path(score.__file__)), "scoring identity")
    oblique = json.loads(cmp.DIAGONALS.read_text())["views"]
    path = packed["path"]
    tasks = {}
    for stage, (i, j) in enumerate(zip(path, path[1:])):
        if j - i <= 1:
            continue
        k = (i + j) // 2
        tasks[k] = (i, [(a, b) for s, a, b in events if s == stage])
    rows = []
    for k, (i, group) in tasks.items():
        target = len(levels[i]) - len(levels[k])
        removed = set().union(*(set(a) for a, b in group))
        added = set().union(*(set(b) for a, b in group))
        fixed = levels[i] - removed
        runtime_faces = levels[i] | added
        require(removed <= levels[i] and not (added & levels[i]), "stage partition")
        row = dict(budget=k, fineFaces=len(levels[i]), removedFaces=len(removed),
                   addedFaces=len(added), fixedFaces=len(fixed),
                   patchFaces=len(removed) + len(added),
                   runtimeCacheFaces=len(runtime_faces),
                   sourceFaces=len(source), target=target, operations=len(group),
                   views=[])
        for v in range(8):
            args = score.camera(pos, v + 3, [], oblique)
            t0 = perf_counter()
            cache = {t: score.raster([t], *args) for t in sorted(runtime_faces)}
            t1 = perf_counter()
            ref_cache = {t: score.raster([t], *args) for t in sorted(source)}
            ref = score.samples(score.render(source, ref_cache))
            t2 = perf_counter()
            lin = score.deltas(group, levels[i], cache, ref)
            t3 = perf_counter()
            chosen = score.choose(group, scale(lin), target)
            t4 = perf_counter()
            require(chosen == archived["results"][str(k)]["cells"][v]["chosen"],
                    "archived selection mismatch")
            row["views"].append(dict(
                view=v, runtimeCacheSeconds=t1 - t0, referenceSeconds=t2 - t1,
                deltasSeconds=t3 - t2, knapsackSeconds=t4 - t3))
        rows.append(row)
        print(k, {x: row[x] for x in ("fineFaces", "removedFaces", "addedFaces",
                                       "runtimeCacheFaces", "patchFaces")},
              "meanSeconds", round(float(np.mean([w["runtimeCacheSeconds"] + w["deltasSeconds"]
                                                   for w in row["views"]])), 3), flush=True)
    report = dict(rows=rows, script=sha256(Path(__file__)),
                  helpers={p.name: sha256(p) for p in (
                      pack.RESULT, pack.BINARY, Path(score.__file__), PRIOR, cmp.DIAGONALS)},
                  python=sys.version, numpy=np.__version__, seconds=perf_counter() - start)
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)


if __name__ == "__main__":
    main()

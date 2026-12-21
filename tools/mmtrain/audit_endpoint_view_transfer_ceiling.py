"""Post-hoc directional reliability ceiling of per-operation endpoint SSE terms."""
import itertools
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

RESULT = pack.base.OUT / "endpoint-view-transfer-ceiling-20261226.json"
PRIOR = pack.base.OUT / "endpoint-geometric-selection-20261226.json"


def summarize(values):
    values = [v for v in values if v is not None]
    return None if not values else dict(
        count=len(values), min=float(np.min(values)), p10=float(np.percentile(values, 10)),
        median=float(np.median(values)), mean=float(np.mean(values)),
        p90=float(np.percentile(values, 90)), max=float(np.max(values)))


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    prior, pos, rim, levels = pack.fan.get_levels()
    packed = json.loads(pack.RESULT.read_text())
    require(packed["binary"] == sha256(pack.BINARY) and
            packed["script"] == sha256(Path(pack.__file__)), "stream identity")
    require(json.loads(PRIOR.read_text())["script"] ==
            sha256(Path(geo.__file__)), "selection screen identity")
    coarse, source, events, _ = pack.decode(pack.BINARY.read_bytes())
    require(source == levels[0] and coarse == levels[16], "stream ends")
    oblique = json.loads(cmp.DIAGONALS.read_text())["views"]
    path = packed["path"]
    tasks = {}
    for stage, (i, j) in enumerate(zip(path, path[1:])):
        if j - i <= 1:
            continue
        k = (i + j) // 2
        tasks[k] = (i, [(a, b) for s, a, b in events if s == stage])
    all_faces = sorted(set().union(*levels))
    terms = {k: [] for k in tasks}
    for j in range(3, 11):
        args = score.camera(pos, j, [], oblique)
        cache = {t: score.raster([t], *args) for t in all_faces}
        ref = score.samples(score.render(source, cache))
        for k, (i, group) in tasks.items():
            terms[k].append(score.deltas(group, levels[i], cache, ref).astype(np.float64))
    rows = {}
    for k, (i, group) in tasks.items():
        matrix = np.asarray(terms[k])
        require(matrix.shape == (8, len(group)), "view terms")
        pairs = [geo.spearman(matrix[a], matrix[b])
                 for a, b in itertools.combinations(range(8), 2)]
        rest = [geo.spearman(matrix[v], np.delete(matrix, v, axis=0).sum(axis=0))
                for v in range(8)]
        splits = {}
        indices = list(range(8))
        for size in (1, 2, 3, 4):
            values = []
            for left in itertools.combinations(indices, size):
                if size == 4 and left[0] != 0:
                    continue
                right = [v for v in indices if v not in left]
                values.append(geo.spearman(matrix[list(left)].sum(axis=0),
                                           matrix[right].sum(axis=0)))
            splits[str(size)] = summarize(values)
        rows[str(k)] = dict(operations=len(group), pairs=summarize(pairs),
                            singleVersusRest=summarize(rest), singleValues=rest,
                            splits=splits)
        print(k, "pairs", round(rows[str(k)]["pairs"]["median"], 3),
              "single", round(rows[str(k)]["singleVersusRest"]["median"], 3),
              "4v4", round(rows[str(k)]["splits"]["4"]["median"], 3), flush=True)
    report = dict(prior=sha256(PRIOR), script=sha256(Path(__file__)), results=rows,
                  scipy=scipy.__version__, skimage=skimage.__version__,
                  python=sys.version, numpy=np.__version__, psutil=psutil.__version__,
                  peakPythonBytes=psutil.Process().memory_info().peak_wset)
    pack.base.save(RESULT, report, start)


if __name__ == "__main__":
    main()

"""Continuous-surface diagnostic for the in-view endpoint selections (post-hoc)."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pack_endpoint_refinement as pack
import score_endpoint_refinement as score
from audit_endpoint_surface import Surface, directed, squared
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
PRIOR = pack.base.OUT / "endpoint-view-dependent-selection-20261228.json"
RESULT = pack.base.OUT / "endpoint-view-dependent-surface-20261230.json"


def pair(full, source, mesh, pos):
    cut = Surface(mesh, pos)
    forward = directed(full, cut)
    reverse = directed(cut, full)
    return dict(forward=forward, reverse=reverse,
                distance=(forward["distance"] + reverse["distance"]) / 2.0,
                normal=(forward["normal"] + reverse["normal"]) / 2.0)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    tri = np.array([[[0., 0, 0], [1., 0, 0], [0., 1, 0]]] * 3)
    require(np.allclose(squared(np.array([[.2, .2, 2.], [.4, -1., 0.], [-2., -1., 0]]), tri),
                        [4, 1, 5]), "point cases")
    prior, pos, rim, levels = pack.fan.get_levels()
    packed = json.loads(pack.RESULT.read_text())
    require(packed["binary"] == sha256(pack.BINARY) and
            packed["script"] == sha256(Path(pack.__file__)), "stream identity")
    coarse, source, events, _ = pack.decode(pack.BINARY.read_bytes())
    require(source == levels[0] and coarse == levels[16], "stream ends")
    archived = json.loads(PRIOR.read_text())
    require(archived["helpers"][Path(score.__file__).name] ==
            sha256(Path(score.__file__)), "selection receipt")
    path = packed["path"]
    tasks = {}
    for stage, (i, j) in enumerate(zip(path, path[1:])):
        if j - i <= 1:
            continue
        tasks[(i + j) // 2] = (i, [(a, b) for s, a, b in events if s == stage])
    full = Surface(source, pos)
    rows = {}
    totals = dict(cells=0, continuousDistancePass=0, continuousNormalPass=0,
                  continuousAll=0, sampledDistancePass=0, sampledNormalPass=0,
                  signDisagreeDistance=0, signDisagreeNormal=0)
    for k, (i, group) in tasks.items():
        stock_mesh = levels[k]
        stock = pair(full, source, stock_mesh, pos)
        cells = []
        for v in range(8):
            chosen = archived["results"][str(k)]["cells"][v]["chosen"]
            mesh = levels[i].copy()
            for n in chosen:
                left, right = group[n]
                require(mesh.issuperset(left) and mesh.isdisjoint(right), "patch")
                mesh.difference_update(left)
                mesh.update(right)
            require(len(mesh) == len(levels[k]) and pack.base.audit(sorted(mesh), pos) == rim,
                    "eligibility")
            row = pair(full, source, mesh, pos)
            dist_pass = row["distance"] <= stock["distance"]
            norm_pass = row["normal"] >= stock["normal"]
            sampled = archived["results"][str(k)]["cells"][v]["checks"]
            if dist_pass != sampled["distance"]:
                totals["signDisagreeDistance"] += 1
            if norm_pass != sampled["normal"]:
                totals["signDisagreeNormal"] += 1
            totals["continuousDistancePass"] += int(dist_pass)
            totals["continuousNormalPass"] += int(norm_pass)
            totals["continuousAll"] += int(dist_pass and norm_pass)
            totals["sampledDistancePass"] += int(sampled["distance"])
            totals["sampledNormalPass"] += int(sampled["normal"])
            totals["cells"] += 1
            cells.append(dict(view=v, distance=row["distance"], normal=row["normal"],
                              distancePass=bool(dist_pass), normalPass=bool(norm_pass),
                              sampledDistance=archived["results"][str(k)]["cells"][v]["surface"]
                              ["chamfer_l1_mean"],
                              sampledNormal=archived["results"][str(k)]["cells"][v]["surface"]
                              ["normal_consistency_absdot"]))
            print(k, v, "dist", round(row["distance"], 7), "stock", round(stock["distance"], 7),
                  "N", round(row["normal"], 6), "stock", round(stock["normal"], 6),
                  "pass", dist_pass, norm_pass, flush=True)
        rows[str(k)] = dict(stock=stock, cells=cells)
    report = dict(results=rows, totals=totals, prior=sha256(PRIOR), script=sha256(Path(__file__)),
                  python=sys.version, numpy=np.__version__, psutil=psutil.__version__,
                  seconds=perf_counter() - start)
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("totals", totals, "seconds", round(perf_counter() - start, 1), flush=True)


if __name__ == "__main__":
    main()

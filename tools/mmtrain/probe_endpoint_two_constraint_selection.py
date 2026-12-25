"""Exact two-constraint endpoint selection on the frozen Monkey trace."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_refinement_meshopt as cmp
import pack_endpoint_refinement as pack
import score_endpoint_refinement as score
from audit_endpoint_surface import Surface, directed
from probe_endpoint_second_asset import scale as sscale
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
RESULT = pack.base.OUT / "endpoint-two-constraint-20261225.json"
CARD = HERE / "ENDPOINT_TWO_CONSTRAINT_CANDIDATE_CARD_20261225.md"
GEOMETRIC = pack.base.OUT / "endpoint-geometric-selection-20261226.json"
SURFACE = pack.base.OUT / "endpoint-view-dependent-surface-20261230.json"
EPS = 0.20


def pair(full, pos, mesh):
    cut = Surface(mesh, pos)
    forward = directed(full, cut)
    reverse = directed(cut, full)
    return ((forward["distance"] + reverse["distance"]) / 2.0,
            (forward["normal"] + reverse["normal"]) / 2.0)


def solve(group, target, lin, d, n, dcap, ncap):
    savings = np.asarray([len(a) - len(b) for a, b in group], dtype=np.float64)
    matrix = csr_matrix(np.vstack([savings, d, n]))
    lower = np.asarray([target, -np.inf, -np.inf], dtype=np.float64)
    upper = np.asarray([target, dcap, ncap], dtype=np.float64)
    result = milp(c=lin, integrality=np.ones(len(group)),
                  bounds=Bounds(np.zeros(len(group)), np.ones(len(group))),
                  constraints=LinearConstraint(matrix, lower, upper),
                  options={"presolve": True})
    if not result.success or result.x is None:
        return None, result
    chosen = np.flatnonzero(result.x > 0.5).tolist()
    require(sum(int(savings[i]) for i in chosen) == target, "solver face count")
    require(float(d[chosen].sum()) <= dcap + 1e-8, "distance cap")
    require(float(n[chosen].sum()) <= ncap + 1e-8, "normal cap")
    return chosen, result


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    prior, pos, rim, levels = pack.fan.get_levels()
    packed = json.loads(pack.RESULT.read_text())
    require(packed["binary"] == sha256(pack.BINARY) and
            packed["script"] == sha256(Path(pack.__file__)), "stream identity")
    coarse, source, events, _ = pack.decode(pack.BINARY.read_bytes())
    require(source == levels[0] and coarse == levels[16], "stream endpoints")
    geom = json.loads(GEOMETRIC.read_text())
    surface = json.loads(SURFACE.read_text())
    oblique = json.loads(cmp.DIAGONALS.read_text())["views"]
    path = packed["path"]
    tasks = {}
    for stage, (i, j) in enumerate(zip(path, path[1:])):
        if j - i > 1:
            k = (i + j) // 2
            tasks[str(k)] = (i, [(a, b) for s, a, b in events if s == stage])
    all_faces = sorted(set().union(*levels))
    views = []
    for view in range(3, 11):
        args = score.camera(pos, view, [], oblique)
        cache = {t: score.raster([t], *args) for t in all_faces}
        views.append((cache, score.samples(score.render(source, cache))))
    full = Surface(source, pos)
    results = {}
    counts = {"cells": 0, "feasibleOptimal": 0, "strictSSE": 0,
              "ssim": 0, "flip": 0, "xor": 0, "distance": 0,
              "normal": 0, "allChecks": 0}
    by_budget = {}
    for sk, (i, group) in tasks.items():
        target = len(levels[i]) - len(levels[int(sk)])
        d = np.asarray(geom["results"][sk]["selectors"]["D"]["costs"], dtype=np.float64)
        n = np.asarray(geom["results"][sk]["selectors"]["N"]["costs"], dtype=np.float64)
        dmin = float(d[score.choose(group, sscale(d), target)].sum())
        nmin = float(n[score.choose(group, sscale(n), target)].sum())
        dcap, ncap = (1.0 + EPS) * dmin, (1.0 + EPS) * nmin
        # Normalize tiny quadrature values to keep MILP feasibility tolerances
        # meaningful; the caps are still the same 20% relative limits.
        dsolver, nsolver = d / dmin, n / nmin
        stock_views = json.loads(SURFACE.read_text())["results"][sk]["stock"]
        per_budget = 0
        results[sk] = {"targetFaces": len(levels[int(sk)]), "dMin": dmin,
                       "nMin": nmin, "dCap": dcap, "nCap": ncap, "views": []}
        for v, (cache, ref) in enumerate(views):
            lin = score.deltas(group, levels[i], cache, ref).astype(np.float64)
            chosen, opt = solve(group, target, lin, dsolver, nsolver,
                                1.0 + EPS, 1.0 + EPS)
            entry = {"solverStatus": int(opt.status), "solverMessage": str(opt.message),
                     "optimal": bool(opt.success)}
            if chosen is None:
                results[sk]["views"].append(entry)
                counts["cells"] += 1
                continue
            mesh = levels[i].copy()
            for event in chosen:
                a, b = group[event]
                require(mesh.issuperset(a) and mesh.isdisjoint(b), "exchange legality")
                mesh.difference_update(a)
                mesh.update(b)
            require(len(mesh) == len(levels[int(sk)]) and
                    pack.base.audit(sorted(mesh), pos) == rim, "topology eligibility")
            image = score.metrics(ref, score.samples(score.render(mesh, cache)))
            distance, normal = pair(full, pos, sorted(mesh))
            stock = json.loads(pack.base.OUT.joinpath("endpoint-quality-20261221.json")
                               .read_text())["results"][sk]["stock"]["views"][v + 3]
            surface_stock = stock_views
            checks = {
                "strictSSE": bool(image["sse"] < stock["sse"]),
                "ssim": bool(image["ssim"] >= stock["ssim"]),
                "flip": bool(image["grayFlip"] <= stock["grayFlip"]),
                "xor": bool(image["xor"] <= stock["xor"]),
                "distance": bool(distance <= surface_stock["distance"]),
                "normal": bool(normal >= surface_stock["normal"]),
            }
            all_checks = all(checks.values())
            counts["cells"] += 1
            counts["feasibleOptimal"] += int(opt.success)
            for key, passed in checks.items():
                counts[key] += int(passed)
            counts["allChecks"] += int(all_checks)
            per_budget += int(all_checks)
            entry.update(chosenCount=len(chosen), predictedSSE=int(round(opt.fun)),
                         measured=image, distance=distance, normal=normal,
                         checks=checks, allChecks=all_checks)
            results[sk]["views"].append(entry)
        by_budget[sk] = per_budget
        print(sk, by_budget[sk], counts, flush=True)
    report = {"epsilonDistance": EPS, "epsilonNormal": EPS,
              "results": results, "totals": counts,
              "allChecksByBudget": by_budget,
              "candidateCard": sha256(CARD), "script": sha256(Path(__file__)),
              "inputs": {"exchangeBinary": sha256(pack.BINARY),
                         "exchangeReceipt": sha256(pack.RESULT),
                         "geometryReceipt": sha256(GEOMETRIC),
                         "surfaceReceipt": sha256(SURFACE)},
              "scipy": __import__("scipy").__version__,
              "seconds": perf_counter() - start}
    with RESULT.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, allow_nan=False, indent=2)
    print("seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

"""Fixed-face shaded oracle and additive ablation for one frozen forest."""
from collections import defaultdict
from itertools import product
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import psutil
import scipy
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_refinement_shade as sh
from probe_refinement_support import frontier, require, sha256, PIXELS
from solve_refinement_zero_error import topology

PROTOCOL = sh.s.HERE / "REFINEMENT_SHADE_BUDGET_PROTOCOL_20261221.md"
OUT = sh.s.direct.ROOT / "out/refinement-shade-budget-20261221.json"
BUDGET = 7872


def errors(image, reference):
    return (image.reshape(-1, 4).sum(axis=1, dtype=np.int64) -
            reference.reshape(-1, 4).sum(axis=1, dtype=np.int64)) ** 2


def tables(scopes, paths, roots, children, ranks, colors, reference):
    groups = defaultdict(list)
    for p, scope in enumerate(scopes):
        groups[tuple(scope)].append(p)
    factors = {}
    for scope, pixels in groups.items():
        idx = (4*np.array(pixels)[:, None] + np.arange(4)).ravel()
        keys = ranks[:, idx]
        target = reference[idx]
        table = {}
        for pattern in product((0, 1), repeat=len(scope)):
            chosen = {n for n, bit in zip(scope, pattern) if bit}
            closed = chosen.union(*(paths[n] for n in chosen))
            if closed.intersection(scope) != chosen:
                continue
            cut = frontier(roots, children, closed)
            image = colors[idx, keys[list(cut)].max(axis=0)]
            table[pattern] = int(errors(image, target).sum())
        factors[scope] = table
    return factors


def evaluate(factors, expanded):
    return sum(table[tuple(int(n in expanded) for n in scope)] for scope, table in factors.items())


def optimize(rows, roots, variables, coefficients, factors):
    start = perf_counter()
    idx = {n: i for i, n in enumerate(variables)}
    costs = [coefficients.get(n, 0) for n in variables]
    rr, cc, vv, low, high = [], [], [], [], []

    def add(terms, lo, hi):
        for column, value in terms:
            rr.append(len(low))
            cc.append(column)
            vv.append(value)
        low.append(lo)
        high.append(hi)

    delta = {}
    for n in variables:
        group = rows[n]["children"]
        delta[n] = sum(rows[c]["tri"] for c in group) - rows[n]["tri"]
        for c in group:
            if c in idx:
                add([(idx[c], 1), (idx[n], -1)], -1, 0)
    extra = BUDGET - sum(rows[n]["tri"] for n in roots)
    add([(idx[n], delta[n]) for n in variables], extra, extra)
    for scope, table in factors.items():
        first = len(costs)
        costs.extend(table.values())
        add([(first+j, 1) for j in range(len(table))], 1, 1)
        for k, n in enumerate(scope):
            add([(idx[n], -1)] + [(first+j, 1) for j, bits in enumerate(table) if bits[k]], 0, 0)
    matrix = coo_matrix((vv, (rr, cc)), shape=(len(low), len(costs))).tocsc()
    setup = perf_counter()
    result = milp(costs, integrality=np.arange(len(costs)) < len(variables),
                  bounds=Bounds(0, 1), constraints=LinearConstraint(matrix, low, high),
                  options={"time_limit": 120, "mip_rel_gap": 0})
    info = dict(rows=len(low), columns=len(costs), nonzeros=matrix.nnz,
                buildSeconds=setup-start, solverSeconds=perf_counter()-setup,
                status=result.status, message=result.message, objective=result.fun,
                gap=result.mip_gap, bound=result.mip_dual_bound, branches=result.mip_node_count)
    if not result.success:
        return None, info
    require(all(abs(v-round(v)) < 1e-6 for v in result.x[:len(variables)]), "fractional")
    return {n for n, i in idx.items() if result.x[i] > .5}, info


def main():
    start = perf_counter()
    require(not OUT.exists(), "create-only receipt")
    prior = json.loads(sh.OUT.read_text())
    require(prior["script"] == sha256(Path(sh.__file__)) and
            prior["metadata"]["hashes"] == sh.s.metadata()["hashes"], "changed sources")
    doc, rows, nodes, roots, children, paths, masks, _, hashes, bounds, pos, faces = sh.s.load_case()
    require(prior["inputs"] == hashes, "changed inputs")
    ranks, colors, ref = sh.raster_all(nodes, pos, faces, bounds, masks)
    require(np.array_equal(ref, sh.render(doc["leaves"], ranks, colors)), "source mismatch")
    raster_done = perf_counter()
    factors = tables(prior["shade"]["scopes"], paths, roots, children, ranks, colors, ref)
    compiled = perf_counter()
    variables = sorted(n for n in children if children[n])
    source, boundary = topology(faces, pos)

    def score(expanded):
        image = sh.render(frontier(roots, children, expanded), ranks, colors)
        return int(errors(image, ref).sum())

    outside = [n for n in children if not children[n] and 366 not in paths[n]]
    cases = [outside + list(cut) for cut in sh.s.exhaustive_cuts([366], nodes)]
    cases += [roots, doc["leaves"], doc["selectedNodes"]]
    for cut in cases:
        expanded = set().union(*(paths[n] for n in cut))
        require(set(frontier(roots, children, expanded)) == set(cut), "invalid cut")
        require(evaluate(factors, expanded) == score(expanded), "inexact table")
    checked = perf_counter()
    coarse, fine = {}, {}
    for n in variables:
        before = paths[n]
        coarse[n] = score(before | {n}) - score(before)
        before = {c for c in variables if c != n and n not in paths[c]}
        fine[n] = score(before | {n}) - score(before)
    report = dict(source=source, cases=len(cases), script=sha256(Path(__file__)),
                  protocol=sha256(PROTOCOL), inputs=hashes, shadeReceipt=sha256(sh.OUT),
                  topologySource=sha256(sh.s.HERE / "solve_refinement_zero_error.py"),
                  scipy=scipy.__version__, numpy=np.__version__, arms={},
                  rasterSeconds=raster_done-start, tablesSeconds=compiled-raster_done,
                  checkSeconds=checked-compiled, additiveSeconds=perf_counter()-checked,
                  factors=len(factors), patterns=sum(map(len, factors.values())))
    for name, coef, active in (("saved", {}, {}), ("coarse", coarse, {}),
                               ("fine", fine, {}), ("joint", {}, factors)):
        if name == "saved":
            expanded = set().union(*(paths[n] for n in doc["selectedNodes"]))
            info = {}
        else:
            expanded, info = optimize(rows, roots, variables, coef, active)
        report["arms"][name] = info
        if expanded is None:
            print(name, info, flush=True)
            continue
        require(all(paths[n] <= expanded for n in expanded), "invalid expansions")
        cut = frontier(roots, children, expanded)
        assembled = np.concatenate([nodes[n]["indices"] for n in cut]).reshape(-1, 3)
        require(len(assembled) == BUDGET, "budget")
        stats, border = topology(assembled, pos)
        stats["directedBoundaryDifference"] = len(border ^ boundary)
        image = sh.render(cut, ranks, colors)
        loss = errors(image, ref).reshape(3, PIXELS).sum(axis=1)
        total = int(loss.sum())
        require(total == evaluate(factors, expanded), "table replay")
        if name != "saved":
            expected = total if active else sum(coef[n] for n in expanded)
            require(abs(info["objective"]-expected) < 1e-4, "solver replay")
        print(name, info, stats, loss, total, flush=True)
        info.update(cut=cut, topology=stats, perView=loss.tolist(), total=total)
    report.update(seconds=perf_counter()-start, peakBytes=psutil.Process().memory_info().peak_wset)
    with OUT.open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()

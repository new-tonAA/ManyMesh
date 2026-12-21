"""Integer lower bound for the frozen shaded cut objective using LP prices."""
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import psutil
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solve_refinement_shade_budget as oracle
from probe_refinement_support import require, sha256

FIRST = oracle.sh.s.direct.ROOT / "out/refinement-shade-branches-20261221.json"
OUT = oracle.sh.s.direct.ROOT / "out/refinement-shade-completion-20261221.json"
SCALE = 10**9


def prices(factors, children, variables, delta, extra):
    # Relax the binary variables, retaining the hierarchy inequalities.
    index = {n: j for j, n in enumerate(variables)}
    objective = [0] * len(variables)
    equalities = [{index[n]: delta[n] for n in variables}]
    rhs = [extra]
    offsets = {}
    for scope, table in factors.items():
        first = len(objective)
        objective.extend(table.values())
        equalities.append({first + i: 1 for i in range(len(table))})
        rhs.append(1)
        offsets[scope] = len(rhs)
        for j, n in enumerate(scope):
            eq = {first + i: 1 for i, pattern in enumerate(table) if pattern[j]}
            eq[index[n]] = -1
            equalities.append(eq)
            rhs.append(0)
    upper = [{index[c]: 1, index[n]: -1} for n in variables for c in children[n] if c in index]

    def matrix(rows):
        i, j, v = zip(*((i, j, v) for i, row in enumerate(rows) for j, v in row.items()))
        return coo_matrix((v, (i, j)), shape=(len(rows), len(objective))).tocsc()

    result = linprog(objective, A_ub=matrix(upper), b_ub=np.zeros(len(upper)),
                     A_eq=matrix(equalities), b_eq=rhs, bounds=(0, 1), method="highs")
    require(result.success, result.message)
    scaled = [round(float(x)*SCALE) for x in result.eqlin.marginals]
    split = min(variables, key=lambda n: abs(result.x[index[n]] - .5))
    if abs(result.x[index[split]] - .5) > .499999:
        split = None
    return scaled[0], {scope: scaled[j:j+len(scope)] for scope, j in offsets.items()}, split


def lower_bound(factors, children, roots, delta, extra, multiplier, link):
    # All arithmetic below uses unbounded Python integers. Matching patterns
    # cancel each link term. The exact budget cancels the multiplier term.
    bound = extra * multiplier
    node_cost = {n: -multiplier*d for n, d in delta.items()}
    for scope, table in factors.items():
        values = link[scope]
        for n, price in zip(scope, values, strict=True):
            node_cost[n] += price
        bound += min(cost*SCALE - sum(p for p, bit in zip(values, pattern, strict=True) if bit)
                     for pattern, cost in table.items())

    def best(n):
        if not children[n]:
            return 0
        return min(0, node_cost[n] + sum(best(c) for c in children[n]))

    return bound + sum(best(n) for n in roots)


def restrict(factors, n, bit):
    # The price identity holds on either branch independently. The combined
    # lower bound is the smaller child bound. Retain all other coefficients.
    reduced = dict(factors)
    for scope, table in factors.items():
        if n in scope:
            j = scope.index(n)
            reduced[scope] = {p: c for p, c in table.items() if p[j] == bit}
            require(reduced[scope], "empty local domain")
    reduced.setdefault((n,), {(bit,): 0})
    return reduced


def main():
    start = perf_counter()
    require(not OUT.exists(), "create-only receipt")
    prior = json.loads(oracle.OUT.read_text())
    require(sha256(Path(oracle.__file__)) == prior["script"], "oracle source")
    sh = oracle.sh
    require(sha256(sh.OUT) == prior["shadeReceipt"], "scope receipt")
    support = json.loads(sh.OUT.read_text())
    require(sha256(Path(sh.__file__)) == support["script"], "shade source")
    require(sh.s.metadata()["hashes"] == support["metadata"]["hashes"], "helpers")
    doc, rows, nodes, roots, children, paths, masks, _, hashes, bounds, pos, faces = sh.s.load_case()
    require(hashes == prior["inputs"], "input hashes")
    ranks, colors, ref = sh.raster_all(nodes, pos, faces, bounds, masks)
    factors = oracle.tables(support["shade"]["scopes"], paths, roots, children, ranks, colors, ref)
    for arm in prior["arms"].values():
        cut = arm["cut"]
        expanded = set().union(*(paths[n] for n in cut))
        require(sorted(cut) == sorted(sh.s.frontier(roots, children, expanded)), "frontier")
        require(sum(rows[n]["tri"] for n in cut) == oracle.BUDGET, "face count")
        image = sh.render(cut, ranks, colors)
        total = sum((sum(map(int, image[i:i+4])) - sum(map(int, ref[i:i+4])))**2
                    for i in range(0, len(ref), 4))
        require(arm["total"] == total == oracle.evaluate(factors, expanded), "score")
    delta = {n: sum(rows[c]["tri"] for c in group) - rows[n]["tri"]
             for n, group in children.items() if group}
    extra = oracle.BUDGET - sum(rows[n]["tri"] for n in roots)
    upper = prior["arms"]["joint"]["total"]
    count = 0

    def branch(tables, old=None):
        nonlocal count
        if old and "split" in old:
            split = old["split"]
            require(split in delta and len(old["kids"]) == 2, "branch structure")
            kids = [branch(restrict(tables, split, bit), child)
                    for bit, child in enumerate(old["kids"])]
            return dict(split=split, kids=kids, lower=min(k["lower"] for k in kids))
        if old and old["lower"] >= upper:
            link = {tuple(k): values for k, values in old["prices"]}
            require(link.keys() == tables.keys(), "price scopes")
            bound = lower_bound(tables, children, roots, delta, extra, old["multiplier"], link)
            require(bound == old["numerator"] and -(-bound // SCALE) == old["lower"], "old bound")
            return old
        count += 1
        multiplier, link, split = prices(tables, children, sorted(delta), delta, extra)
        bound = lower_bound(tables, children, roots, delta, extra, multiplier, link)
        lower = -(-bound // SCALE)
        if lower < upper and split is not None and count < 501:
            kids = [branch(restrict(tables, split, bit)) for bit in (0, 1)]
            return dict(split=split, kids=kids, lower=min(k["lower"] for k in kids))
        return dict(multiplier=multiplier, prices=[[list(k), v] for k, v in link.items()],
                    numerator=bound, lower=lower)

    previous = None
    if FIRST.exists():
        previous = json.loads(FIRST.read_text())
        require(previous["oracle"] == sha256(oracle.OUT) and previous["scale"] == SCALE,
                "incompatible first pass")
    tree = branch(factors, previous["tree"] if previous else None)
    lower = tree["lower"]
    require(lower <= upper, "bound crossed feasible witness")
    print(count, lower, upper)
    report = dict(oracle=sha256(oracle.OUT), script=sha256(Path(__file__)), scale=SCALE,
                  tree=tree, lower=lower, upper=upper, newSolves=count,
                  resumed=sha256(FIRST) if previous else None, seconds=perf_counter()-start,
                  peakBytes=psutil.Process().memory_info().peak_wset)
    with OUT.open("x") as stream:
        json.dump(report, stream)


if __name__ == "__main__":
    main()

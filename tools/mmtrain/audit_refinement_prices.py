"""Replay the saved integer certificate without importing an optimizer."""
from collections import defaultdict
from itertools import product
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_refinement_shade as sh
from probe_refinement_support import require, sha256, frontier

ROOT = sh.s.direct.ROOT / "out"
CERT = ROOT / "refinement-shade-completion-20261221.json"
BUDGET = ROOT / "refinement-shade-budget-20261221.json"
OUT = ROOT / "refinement-shade-price-audit-20261221.json"


def main():
    start = perf_counter()
    require(not OUT.exists(), "create-only receipt")
    cert = json.loads(CERT.read_text())
    budget = json.loads(BUDGET.read_text())
    scope_data = json.loads(sh.OUT.read_text())
    require(cert["oracle"] == sha256(BUDGET) and budget["shadeReceipt"] == sha256(sh.OUT),
            "receipt mismatch")
    doc, rows, nodes, roots, children, paths, hits, _, hashes, bounds, pos, faces = sh.s.load_case()
    require(hashes == budget["inputs"] and sha256(Path(sh.__file__)) == scope_data["script"],
            "input mismatch")
    ranks, colors, ref = sh.raster_all(nodes, pos, faces, bounds, hits)
    variables = {n for n in children if children[n]}
    cut = budget["arms"]["joint"]["cut"]
    require(sorted(cut) == sorted(frontier(roots, children, set().union(*(paths[n] for n in cut)))),
            "infeasible cut")
    require(sum(rows[n]["tri"] for n in cut) == 7872, "faces")
    image = sh.render(cut, ranks, colors)
    upper = sum((int(x)-int(y))**2 for x, y in zip(image.reshape(-1, 4).sum(1),
                                                   ref.reshape(-1, 4).sum(1)))
    # Use maximal completions. Each false variable forbids its entire subtree.
    groups = defaultdict(list)
    for p, scope in enumerate(scope_data["shade"]["scopes"]):
        groups[tuple(scope)].append(p)
    tables = {}
    for scope, pixels in groups.items():
        idx = np.array([4*p+j for p in pixels for j in range(4)])
        parts = ranks[:, idx]
        table = {}
        for bits in product((0, 1), repeat=len(scope)):
            stop = {n for n, b in zip(scope, bits) if not b}
            expanded = {n for n in variables - stop if paths[n].isdisjoint(stop)}
            if tuple(int(n in expanded) for n in scope) != bits:
                continue
            selected = frontier(roots, children, expanded)
            actual = colors[idx, parts[list(selected)].max(0)]
            delta = actual.astype(np.int64) - ref[idx]
            table[bits] = int((delta.reshape(-1, 4).sum(1)**2).sum())
        tables[scope] = table
    scale = cert["scale"]
    require(type(scale) is int and scale > 0, "scale")
    leaves = 0

    def visit(node, fixed):
        nonlocal leaves
        if "split" in node:
            n = node["split"]
            require(n in variables - fixed.keys() and len(node["kids"]) == 2, "partition")
            value = min(visit(k, fixed | {n: b}) for b, k in enumerate(node["kids"]))
        else:
            leaves += 1
            m = node["multiplier"]
            require(type(m) is int, "budget price")
            unary = dict.fromkeys(variables, 0)
            base = 7872*m
            prices = {tuple(k): v for k, v in node["prices"]}
            require(prices.keys() == tables.keys() | {(n,) for n in fixed}, "scope coverage")
            for scope, weights in prices.items():
                require(all(type(w) is int for w in weights), "link price")
                for n, w in zip(scope, weights, strict=True):
                    unary[n] += w
                options = tables.get(scope, {(0,): 0, (1,): 0})
                base += min(cost*scale - sum(w*b for w, b in zip(weights, bits))
                            for bits, cost in options.items()
                            if all(fixed.get(n, b) == b for n, b in zip(scope, bits)))
            # Charge raw frontier triangles directly, with no telescoping delta.
            dp = {}
            for n in sorted(rows):
                dp[n] = -m * rows[n]["tri"]
                if children[n]:
                    dp[n] = min(dp[n], unary[n] + sum(dp[c] for c in children[n]))
            raw = base + sum(dp[n] for n in roots)
            require(raw == node["numerator"], "integer bound")
            value = (raw + scale - 1) // scale
        require(value == node["lower"], "subtree lower bound")
        return value

    lower = visit(cert["tree"], {})
    require(lower == cert["lower"] == upper == cert["upper"], "gap remains")
    report = dict(lower=lower, upper=upper, leaves=leaves, certificate=sha256(CERT),
                  script=sha256(Path(__file__)), seconds=perf_counter()-start,
                  peakBytes=psutil.Process().memory_info().peak_wset)
    print(report)
    with OUT.open("x") as stream:
        json.dump(report, stream, indent=2)


if __name__ == "__main__":
    main()

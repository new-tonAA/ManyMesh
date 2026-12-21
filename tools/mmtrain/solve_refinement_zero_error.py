"""Exact minimum-face forest cuts under fixed 4x coverage resolves."""
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_refinement_support as s
from probe_refinement_support import frontier, require, union, PIXELS, sha256

OUT = s.direct.ROOT / "out/refinement-zero-error-20261221.json"


def eliminate(order, factors):
    """Binary min-sum, retaining one minimizing bit for each separator state."""
    history = []
    entries = 0
    for n in order:
        active = [(scope, table) for scope, table in factors if n in scope]
        factors = [(scope, table) for scope, table in factors if n not in scope]
        rest = tuple(sorted(set().union(*(a for a, _ in active)) - {n}))
        require(len(rest) <= 24, "width limit")
        entries += 2 << len(rest)
        table, choices = {}, {}
        for bits in product((0, 1), repeat=len(rest)):
            setting = dict(zip(rest, bits))
            costs = []
            for value in (0, 1):
                setting[n] = value
                costs.append(sum(t[tuple(setting[i] for i in a)] for a, t in active))
            choices[bits] = int(costs[1] < costs[0])
            table[bits] = min(costs)
        history.append((n, rest, choices))
        factors.append((rest, table))
    require(all(not a for a, _ in factors), "incomplete order")
    cost = sum(t[()] for _, t in factors)
    require(cost < float("inf"), "infeasible")
    solution = {}
    for n, rest, choices in reversed(history):
        solution[n] = choices[tuple(solution[i] for i in rest)]
    return cost, {n for n in solution if solution[n]}, entries


def mismatch(image, target):
    # Advance a nibble at a time only where at least one bit differs.
    bits = image ^ target
    count = 0
    while bits:
        shift = ((bits & -bits).bit_length() - 1) & ~3
        mask = 15 << shift
        count += (image & mask).bit_count() != (target & mask).bit_count()
        bits &= ~mask
    return count


def solve(roots, children, paths, tri, hits, target, bg, scopes, order):
    started = perf_counter()
    inf = float("inf")
    factors = []
    for n in order:
        delta = sum(tri[c] for c in children[n]) - tri[n]
        factors.append(((n,), {(0,): 0, (1,): delta}))
        for c in children[n]:
            if children[c]:
                factors.append(((n, c), {(0, 0): 0, (0, 1): inf, (1, 0): 0, (1, 1): 0}))
    groups = defaultdict(int)
    for p, scope in enumerate(scopes):
        groups[tuple(scope)] |= 15 << (4 * p)
    for scope, mask in groups.items():
        require(len(scope) <= 25, "table limit")
        table = {}
        for bits in product((0, 1), repeat=len(scope)):
            chosen = {n for n, bit in zip(scope, bits) if bit}
            closed = chosen.union(*(paths[n] for n in chosen))
            if closed.intersection(scope) != chosen:
                table[bits] = inf
                continue
            cut = frontier(roots, children, closed)
            image = bg | union(hits[n] for n in cut)
            table[bits] = inf if mismatch(image & mask, target & mask) else 0
        factors.append((scope, table))
    built = perf_counter()
    delta, expanded, entries = eliminate(order, factors)
    cut = frontier(roots, children, expanded)
    faces = sum(tri[n] for n in cut)
    require(faces == delta + sum(tri[n] for n in roots), "face accounting")
    require(not mismatch(bg | union(hits[n] for n in cut), target), "winner replay")
    return dict(cut=cut, faces=faces, entries=entries, buildSeconds=built-started,
                solveAndReplaySeconds=perf_counter()-built)


def greedy(children, tri, hits, target):
    start = perf_counter()
    cut = {n for n in children if not children[n]}
    savings = {n: sum(tri[c] for c in group) - tri[n] for n, group in children.items() if group}
    order = sorted(savings, key=lambda n: (-savings[n], n))
    trials = 0
    while True:
        for n in order:
            if savings[n] < 0 or not cut.issuperset(children[n]):
                continue
            candidate = cut.difference(children[n]) | {n}
            trials += 1
            if not mismatch(union(hits[c] for c in candidate), target):
                cut = candidate
                break
        else:
            return dict(cut=sorted(cut), faces=sum(tri[n] for n in cut),
                        trials=trials, seconds=perf_counter()-start)


def topology(faces, positions):
    points, ids = np.unique(np.asarray(positions), axis=0, return_inverse=True)
    faces = ids[np.asarray(faces)]
    p = points[faces]
    cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    edges = Counter((a, b) for a, b, c in faces for a, b in ((a, b), (b, c), (c, a)))
    boundary = {(int(a), int(b)) for (a, b), k in edges.items() if k == 1 and (b, a) not in edges}
    uses = [edges[a, b] + edges[b, a] for a, b in {tuple(sorted(e)) for e in edges}]
    return dict(faces=len(faces), boundary=len(boundary),
                duplicate=len(faces)-len(np.unique(np.sort(faces, axis=1), axis=0)),
                degenerate=int(np.count_nonzero(np.linalg.norm(cross, axis=1) <= 1e-12)),
                nonManifold=sum(k > 2 for k in uses),
                orientation=sum(k == 2 and (b, a) not in edges for (a, b), k in edges.items())), boundary


def main():
    start = perf_counter()
    require(not OUT.exists(), "create-only receipt")
    prior = json.loads(s.OUT.read_text())
    require(prior["metadata"]["hashes"] == s.metadata()["hashes"], "support sources changed")
    doc, rows, nodes, roots, children, paths, hits, target, hashes, bounds, pos, faces = s.load_case()
    require(hashes == prior["inputs"], "input mismatch")
    tri = {n: r["tri"] for n, r in rows.items()}
    require(all(sum(tri[c] for c in group) >= tri[n] for n, group in children.items() if group),
            "negative merge savings")
    source, boundary = topology(faces, pos)
    outside, bg, predicted, images, _ = s.conditional(nodes, children, paths, hits)
    conditional = solve([366], children, paths, tri, hits, target, bg,
                        s.scopes_for(predicted, PIXELS * 3), sorted(predicted))
    optimum = min(sum(tri[n] for n in cut) for cut, image in images.items()
                  if mismatch(image, target) == 0)
    require(optimum == conditional["faces"], "conditional exhaustive optimum")
    report = dict(source=source, conditional=conditional, exhaustiveFaces=optimum,
                  supportReceipt=sha256(s.OUT), script=sha256(Path(__file__)),
                  numpy=np.__version__, inputs=hashes, views={})
    for i, (view, data) in enumerate(prior["views"].items(), 1):
        limit = (1 << (4 * PIXELS * i)) - 1
        masks = {n: mask & limit for n, mask in hits.items()}
        ref = target & limit
        info = data["essential"]
        best = min(info["orders"], key=lambda r: r["inducedWidth"])
        if best["inducedWidth"] > 24:
            report["views"][view] = {"skippedWidth": best["inducedWidth"]}
            continue
        result = solve(roots, children, paths, tri, masks, ref, 0, info["scopes"], best["order"])
        arms = dict(exact=result, greedy=greedy(children, tri, masks, ref),
                    saved=dict(cut=doc["selectedNodes"]), leaves=dict(cut=doc["leaves"]))
        for arm, record in arms.items():
            cut = record["cut"]
            assembled = np.concatenate([nodes[n]["indices"] for n in cut]).reshape(-1, 3)
            stats, border = topology(assembled, pos)
            stats["directedBoundaryDifference"] = len(boundary ^ border)
            image = union(masks[n] for n in cut)
            record.update(topology=stats, wrongPixels=mismatch(image, ref),
                          wrongSamples=(image ^ ref).bit_count())
            require(record.get("faces", len(assembled)) == len(assembled), "assembled face count")
            if arm != "saved":
                require(record["wrongPixels"] == 0 and len(assembled) >= result["faces"], arm)
            print(view, arm, len(assembled), record["wrongPixels"], stats)
        report["views"][view] = arms
    report.update(seconds=perf_counter()-start, peakBytes=psutil.Process().memory_info().peak_wset)
    with OUT.open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()

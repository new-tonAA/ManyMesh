"""Exact integer oblique-view SSE envelope of the recorded interval choices."""
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_endpoint_refinement as score
from score_endpoint_refinement import base, cmp, EMPTY, pack, require, sha256

SPEC = base.HERE / "ENDPOINT_ORACLE_PROTOCOL_20261221.md"
RESULT = base.OUT / "endpoint-oracle-20261221.json"


def compile_view(fine, group, cache, ref, terms, widths):
    fixed = score.render(fine.difference(t for a, b in group for t in a), cache)
    pairs = defaultdict(list)
    for i, (a, b) in enumerate(group):
        old, new = score.render(a, cache), score.render(b, cache)
        for j in old.keys() | new.keys():
            pairs[j].append((i, old.get(j, EMPTY), new.get(j, EMPTY)))
    pixels = defaultdict(dict)
    for j, column in pairs.items():
        floor = max(fixed.get(j, EMPTY), max(min(a, b) for i, a, b in column))
        fixed[j] = floor
        for i, a, b in column:
            if a != b and max(a, b) > floor:
                pixels[j//4].setdefault(i, []).append((j%4, a, b))
    residual = (score.samples(fixed)-ref).sum(2).ravel().tolist()
    terms[()] += sum(x*x for x in residual)
    for p, changes in pixels.items():
        ids = sorted(changes)
        widths[len(ids)] += 1
        if len(ids) > 18:
            raise OverflowError("pixel width")
        low = [fixed.get(p*4+j, EMPTY) for j in range(4)]
        target = sum(k[1] for k in low)-residual[p]
        values = []
        for mask in range(1 << len(ids)):
            front = low.copy()
            for k, i in enumerate(ids):
                for j, a, b in changes[i]:
                    front[j] = max(front[j], b if mask >> k & 1 else a)
            values.append((sum(key[1] for key in front)-target)**2)
        terms[()] -= residual[p]**2
        for k in range(len(ids)):
            bit = 1 << k
            for m in range(len(values)):
                if m & bit:
                    values[m] -= values[m ^ bit]
        for m, value in enumerate(values):
            if value:
                terms[tuple(i for k, i in enumerate(ids) if (m >> k) & 1)] += value


def split(ids, terms):
    adj = {i: set() for i in ids}
    for key, value in terms.items():
        if value and len(key) >= 2:
            for i in key[1:]:
                adj[key[0]].add(i)
                adj[i].add(key[0])
    parts, owner = [], {}
    for i in sorted(ids):
        if i in owner:
            continue
        todo, nodes = [i], {i}
        while todo:
            unseen = adj[todo.pop()] - nodes
            nodes.update(unseen)
            todo.extend(unseen)
        owner.update(dict.fromkeys(nodes, len(parts)))
        parts.append((nodes, {}))
    for key, value in terms.items():
        if key and value:
            parts[owner[key[0]]][1][key] = value
    return parts


def offer(table, weight, cost, bits):
    old = table.get(weight)
    if old is None or (cost, bits) < old:
        table[weight] = (cost, bits)


def solve(weights, terms, limit):
    calls = 0

    def visit(ids, local):
        nonlocal calls
        calls += 1
        if calls > 500000:
            raise OverflowError("recursive calls")
        offset = local.get((), 0)
        best = {0: (offset, 0)}
        if not ids:
            return best
        if len(ids) == 1:
            i = next(iter(ids))
            if weights[i] <= limit:
                best[weights[i]] = (offset+local.get((i,), 0), 1 << i)
            return best
        parts = split(ids, local)
        if len(parts) > 1:
            for nodes, sub in parts:
                row = visit(nodes, sub)
                out = {}
                for w, (v, mask) in best.items():
                    for z, (u, bits) in row.items():
                        if w+z <= limit:
                            offer(out, w+z, v+u, mask | bits)
                best = out
            return best
        degree = Counter(i for key, val in local.items() if val and len(key) > 1 for i in key)
        i = max(sorted(ids), key=degree.get)
        off = {key: v for key, v in local.items() if i not in key}
        on = Counter(off)
        for key, v in local.items():
            if i in key:
                on[tuple(j for j in key if j != i)] += v
        best = visit(ids - {i}, off)
        for w, (v, bits) in visit(ids - {i}, on).items():
            if w+weights[i] <= limit:
                offer(best, w+weights[i], v, bits | (1 << i))
        return best

    table = visit(set(range(len(weights))), terms)
    return table, calls


def validate_solver():
    rng = np.random.default_rng(20261221)
    for n in range(1, 13):
        w = rng.integers(1, 6, n).tolist()
        terms = Counter()
        for _ in range(3*n):
            key = tuple(sorted(set(rng.integers(0, n, int(rng.integers(0, 5))).tolist())))
            terms[key] += int(rng.integers(-12, 12))
        exact = {}
        for bits in product((0, 1), repeat=n):
            v = sum(c for key, c in terms.items() if all(bits[i] for i in key))
            offer(exact, sum(x*y for x, y in zip(bits, w)), v, sum(x << i for i, x in enumerate(bits)))
        require(solve(w, terms, sum(w))[0] == exact, "enumeration")


def run(k, prior, group, fine, coarse, stock, source, views, pos, rim):
    weights = [len(a)-len(b) for a, b in group]
    target = len(fine)-len(stock)
    terms, widths = Counter(), Counter()
    t0 = perf_counter()
    for cache, ref in views:
        compile_view(fine, group, cache, ref, terms, widths)
    t1 = perf_counter()
    parts = split(range(len(weights)), terms)
    table, calls = solve(weights, terms, target)
    t2 = perf_counter()
    optimum, bits = table[target]
    linear = np.array([terms[i,] for i in range(len(group))], dtype=np.int64)
    choices = dict(fine=[], coarse=list(range(len(group))), xyz=prior["chosen"],
                   additive=score.choose(group, linear, target),
                   exact=[i for i in range(len(group)) if bits >> i & 1])
    row = dict(widths=dict(widths), degrees=dict(Counter(len(t) for t, v in terms.items() if v)),
               largest=max(len(nodes) for nodes, _ in parts), calls=calls, target=len(stock),
               weights=weights, terms=[[list(t), v] for t, v in sorted(terms.items()) if v],
               compileSeconds=t1-t0, solveSeconds=t2-t1, minimum=optimum, choices=choices)
    for name, chosen in choices.items():
        selected = set(chosen)
        mesh = fine.copy()
        for i in chosen:
            a, b = group[i]
            require(mesh.issuperset(a) and mesh.isdisjoint(b), "invalid exchange")
            mesh.difference_update(a)
            mesh.update(b)
        if name == "coarse":
            require(mesh == coarse, "coarse replay")
        elif name != "fine":
            require(len(mesh) == len(stock), "budget")
        require(base.audit(sorted(mesh), pos) == rim, "rim")
        expected = sum(v for key, v in terms.items() if selected.issuperset(key))
        results = [score.metrics(ref, score.samples(score.render(mesh, cache))) for cache, ref in views]
        pooled = score.aggregate(results)
        require(pooled["sse"] == expected, "polynomial replay")
        row[name] = dict(views=results, pooled=pooled)
        if name in ("exact", "additive"):
            row[name]["surface"] = cmp.surface_metrics((pos, sorted(source)), (pos, sorted(mesh)),
                                                       20000, 20261221)
    require(row["exact"]["pooled"]["sse"] == optimum, "optimum replay")
    for name, mesh in (("stock", stock), ("mixed", None)):
        values = (row["xyz"]["views"] if mesh is None else
                  [score.metrics(ref, score.samples(score.render(mesh, cache))) for cache, ref in views])
        require(values == prior[name]["views"][3:], "original replay")
    print(k, row["largest"], calls, row["degrees"], row["additive"]["pooled"]["sse"], optimum,
          prior["stock"]["transfer"]["sse"], flush=True)
    return row


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    validate_solver()
    previous = json.loads(score.RESULT.read_text())
    require(sha256(score.RESULT) in SPEC.read_text() and
            previous["script"] == sha256(Path(score.__file__)), "quality identity")
    for name, digest in previous["helpers"].items():
        folder = base.OUT if name.endswith((".json", ".bin")) else base.HERE
        require(sha256(folder/name) == digest, "helper identity")
    _, pos, rim, levels = pack.fan.get_levels()
    coarse, source, events, _ = pack.decode(pack.BINARY.read_bytes())
    require(coarse == levels[-1] and source == levels[0], "endpoints")
    path = json.loads(pack.RESULT.read_text())["path"]
    cameras = json.loads(cmp.DIAGONALS.read_text())["views"]
    faces = sorted(set().union(*levels))
    views = []
    for j in range(3, 11):
        args = score.camera(pos, j, [], cameras)
        cache = {t: score.raster([t], *args) for t in faces}
        views.append((cache, score.samples(score.render(source, cache))))
    rows = {}
    for stage, (i, j) in enumerate(zip(path, path[1:])):
        if j == i+1:
            continue
        k = (i+j)//2
        group = [(a, b) for s, a, b in events if s == stage]
        try:
            rows[k] = run(k, previous["results"][str(k)], group, levels[i], levels[j],
                          levels[k], source, views, pos, rim)
        except OverflowError as error:
            rows[k] = dict(unresolved=str(error))
    base.save(RESULT, dict(results=rows, prior=sha256(score.RESULT), protocol=sha256(SPEC),
                           script=sha256(Path(__file__)), scipy=cmp.scipy.__version__,
                           skimage=cmp.skimage.__version__), start)


if __name__ == "__main__":
    main()

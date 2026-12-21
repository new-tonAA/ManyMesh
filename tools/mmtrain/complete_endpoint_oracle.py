"""Cross-check the interval oracle by min-plus bucket elimination."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solve_endpoint_oracle as oracle
from solve_endpoint_oracle import base, cmp, offer, pack, require, score, sha256

SPEC = base.HERE / "ENDPOINT_BUCKET_PROTOCOL_20261221.md"
RESULT = base.OUT / "endpoint-bucket-20261221.json"


def combine(left, right, limit):
    out = {}
    for w, (v, m) in left.items():
        for u, (z, b) in right.items():
            if w+u <= limit:
                offer(out, w+u, v+z, m | b)
    return out


def eliminate(weights, terms, limit):
    adj = {i: set() for i in range(len(weights))}
    remaining = {}
    for key, value in terms.items():
        if key and value:
            remaining[key] = value
            for i in key:
                adj[i].update(set(key)-{i})
    messages, order = [], []
    entries = 0
    while adj:
        i = min(adj, key=lambda v: (len(adj[v]), v))
        neighbors = adj.pop(i)
        if len(neighbors) > 16:
            raise OverflowError("width")
        for v in neighbors:
            adj[v].remove(i)
            adj[v].update(neighbors-{v})
        scope = tuple(sorted(neighbors))
        order.append((i, len(scope)))
        local = {key: v for key, v in remaining.items() if i in key}
        for key in local:
            del remaining[key]
        incoming = [(s, t) for s, t in messages if i in s]
        messages = [(s, t) for s, t in messages if i not in s]
        table = {}
        for pattern in product((0, 1), repeat=len(scope)):
            assignment = dict(zip(scope, pattern))
            out = {}
            for bit in (0, 1):
                assignment[i] = bit
                cost = sum(v for key, v in local.items() if all(assignment[j] for j in key))
                row = {bit*weights[i]: (cost, bit << i)}
                for indices, msg in incoming:
                    child = msg[tuple(assignment[j] for j in indices)]
                    row = combine(row, child, limit)
                for w, (v, bits) in row.items():
                    if w <= limit:
                        offer(out, w, v, bits)
            table[pattern] = out
            entries += len(out)
            if entries > 4000000:
                raise OverflowError("entries")
        messages.append((scope, table))
    require(not remaining, "uncharged terms")
    best = {0: (terms.get((), 0), 0)}
    for scope, table in messages:
        require(not scope, "nonterminal component")
        best = combine(best, table[()], limit)
    return best, dict(order=order, width=max(w for i, w in order), entries=entries)


def validate():
    rng = np.random.default_rng(20261221)
    for n in range(1, 13):
        weights = rng.integers(1, 6, n).tolist()
        terms = Counter()
        for _ in range(3*n):
            key = tuple(sorted(set(rng.integers(0, n, int(rng.integers(0, 5))).tolist())))
            terms[key] += int(rng.integers(-12, 12))
        exact = {}
        for bits in product((0, 1), repeat=n):
            cost = sum(c for key, c in terms.items() if all(bits[i] for i in key))
            offer(exact, sum(x*y for x, y in zip(bits, weights)), cost,
                  sum(x << i for i, x in enumerate(bits)))
        for limit in (sum(weights), sum(weights)//2):
            require(eliminate(weights, terms, limit)[0] ==
                    {w: v for w, v in exact.items() if w <= limit}, "cube check")


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    validate()
    prior = json.loads(oracle.RESULT.read_text())
    require(sha256(score.RESULT) == prior["prior"] and sha256(oracle.SPEC) == prior["protocol"]
            and sha256(Path(oracle.__file__)) == prior["script"], "prior identity")
    q = json.loads(score.RESULT.read_text())
    require(sha256(Path(score.__file__)) == q["script"], "scoring identity")
    for name, digest in q["helpers"].items():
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
        old = prior["results"][str(k)]
        ref = q["results"][str(k)]
        group = [(a, b) for s, a, b in events if s == stage]
        weights = [len(a)-len(b) for a, b in group]
        limit = len(levels[i])-len(levels[k])
        widths, terms = Counter(), Counter()
        t0 = perf_counter()
        try:
            for cache, image in views:
                oracle.compile_view(levels[i], group, cache, image, terms, widths)
            t1 = perf_counter()
            table, stats = eliminate(weights, terms, limit)
        except OverflowError as error:
            rows[k] = dict(unresolved=str(error))
            continue
        cost, bits = table[limit]
        choices = dict(fine=[], coarse=list(range(len(group))), xyz=ref["chosen"],
                       exact=[v for v in range(len(group)) if bits >> v & 1],
                       additive=score.choose(group, np.array([terms[v,] for v in range(len(group))]),
                                             limit))
        row = dict(widths=dict(widths), degrees=dict(Counter(len(t) for t, v in terms.items() if v)),
                   weights=weights, terms=[[list(t), v] for t, v in sorted(terms.items()) if v],
                   compileSeconds=t1-t0, solveSeconds=perf_counter()-t1, minimum=cost,
                   target=len(levels[k]), stats=stats, choices=choices)
        if "minimum" in old:
            require(all(row[key] == old[key] for key in ("weights", "terms", "minimum", "choices")),
                    "recursive disagreement")
        for name, indices in choices.items():
            mesh = levels[i].copy()
            selected = set(indices)
            for n in indices:
                a, b = group[n]
                require(mesh.issuperset(a) and mesh.isdisjoint(b), "patch")
                mesh.difference_update(a)
                mesh.update(b)
            if name == "coarse":
                require(mesh == levels[j], "endpoint")
            elif name != "fine":
                require(len(mesh) == len(levels[k]), "quota")
            require(base.audit(sorted(mesh), pos) == rim, "boundary")
            expected = sum(c for key, c in terms.items() if selected.issuperset(key))
            values = [score.metrics(img, score.samples(score.render(mesh, cache)))
                      for cache, img in views]
            pooled = score.aggregate(values)
            require(pooled["sse"] == expected, "polynomial")
            row[name] = dict(views=values, pooled=pooled)
            if name in ("exact", "additive"):
                row[name]["surface"] = cmp.surface_metrics((pos, sorted(source)), (pos, sorted(mesh)),
                                                           20000, 20261221)
        require(row["exact"]["pooled"]["sse"] == cost, "winner")
        require(row["xyz"]["views"] == ref["mixed"]["views"][3:], "XYZ")
        require([score.metrics(img, score.samples(score.render(levels[k], cache)))
                 for cache, img in views] == ref["stock"]["views"][3:], "baseline")
        print(k, stats["width"], stats["entries"], row["degrees"],
              row["additive"]["pooled"]["sse"], cost, flush=True)
        rows[k] = row
    base.save(RESULT, dict(results=rows, prior=sha256(oracle.RESULT), protocol=sha256(SPEC),
                           script=sha256(Path(__file__)), scipy=cmp.scipy.__version__,
                           skimage=cmp.skimage.__version__), start)


if __name__ == "__main__":
    main()

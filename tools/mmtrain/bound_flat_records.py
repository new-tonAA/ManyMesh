"""Primal and integer dual certificates for shared flat vertex records."""
import argparse
import heapq
import json
from pathlib import Path
import platform
import time

import scipy
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import csc_matrix

from provoking_inputs import HERE, digest, np, packed_flat, require
from screen_nested_provoking import check, meshes, streams

PROTOCOL = HERE/"FLAT_RECORD_BOUND_PROTOCOL_20261220.md"


def incidence(faces, labels):
    vertices = sorted({v for f in faces for v in f})
    require(vertices == list(range(len(vertices))), "compact input required")
    counts = {}
    for j, (f, label) in enumerate(zip(faces, labels, strict=True)):
        require(len(f) == len(set(f)) == 3, "bad triangle")
        for v in f:
            counts.setdefault((v, label), [v]).append(len(vertices)+j)
    keys = sorted(counts)
    cols = [counts[k] for k in keys]
    indices = [i for col in cols for i in col]
    ptr = np.cumsum([0]+[len(col) for col in cols])
    a = csc_matrix((np.ones(len(indices), dtype=np.int64), indices, ptr),
                   shape=(len(vertices)+len(faces), len(keys)))
    return keys, a


def greedy(a):
    rows = a.tocsr()
    gain = np.diff(a.indptr).copy()
    heap = [(-int(g), j) for j, g in enumerate(gain)]
    heapq.heapify(heap)
    covers = np.zeros(a.shape[0], dtype=int)
    chosen = []
    while heap:
        g, j = heapq.heappop(heap)
        if gain[j] != -g or not g:
            continue
        chosen.append(j)
        for r in a.indices[a.indptr[j]:a.indptr[j+1]]:
            if not covers[r]:
                for k in rows.indices[rows.indptr[r]:rows.indptr[r+1]]:
                    gain[k] -= 1
                    if gain[k]:
                        heapq.heappush(heap, (-int(gain[k]), int(k)))
            covers[r] += 1
    kept = []
    for j in reversed(chosen):
        ids = a.indices[a.indptr[j]:a.indptr[j+1]]
        if min(covers[ids]) > 1:
            covers[ids] -= 1
        else:
            kept.append(j)
    return sorted(kept)


def solve(a, baselines):
    def feasible(ids):
        return len(ids) == len(set(ids)) and np.all(a[:, ids].sum(axis=1) >= 1)

    start = time.perf_counter()
    baselines = dict(baselines, greedy=greedy(a))
    greedy_s = time.perf_counter()-start
    require(all(feasible(ids) for ids in baselines.values()), "invalid baseline")
    cover = min(baselines.values(), key=len)
    start = time.perf_counter()
    costs = np.ones(a.shape[1])
    lp = linprog(costs, A_ub=-a, b_ub=-np.ones(a.shape[0]), method="highs")
    require(lp.success, "LP failed")
    weights = np.rint(np.maximum(-lp.ineqlin.marginals, 0)*2**24).astype(np.int64)
    denom = int(max(a.T@weights))
    require(denom > 0, "empty packing")
    lower = (sum(map(int, weights))+denom-1)//denom
    lp_ids = np.flatnonzero(lp.x > 0.5).tolist()
    if len(lp_ids) < len(cover) and feasible(lp_ids):
        cover = lp_ids
    lp_s = time.perf_counter()-start
    status = "bounds meet"
    start = time.perf_counter()
    if len(cover) > lower:
        res = milp(costs, integrality=1, bounds=Bounds(0, 1),
                   constraints=LinearConstraint(a, 1, np.inf),
                   options={"time_limit": 10., "mip_rel_gap": 0.})
        status = res.message
        if res.x is not None:
            ids = np.flatnonzero(res.x > 0.5).tolist()
            require(feasible(ids), "invalid integer solution")
            if len(ids) < len(cover):
                cover = ids
    require(lower <= len(cover) and feasible(cover), "certificate conflict")
    return dict(baselines=baselines, cover=cover, lower=lower, weights=weights.tolist(), denom=denom,
                status=status, greedy_s=greedy_s, lp_s=lp_s, integer_s=time.perf_counter()-start)


def screen(name, paths, v, up):
    start = time.perf_counter()
    cache = up["cache"]
    triangles = np.asarray(cache["faces"]).reshape(-1, 3)
    normals = packed_flat(v.astype(float), triangles, 0, 1)[0][::3, 3:].copy()
    _, unique = np.unique(normals.view(np.uint32), axis=0, return_inverse=True)
    labels = unique.ravel().tolist()
    keys, a = incidence(triangles.tolist(), labels)
    index = {k: j for j, k in enumerate(keys)}
    controls = {}
    for mode, f, slots, table, *_ in streams(cache):
        if mode in ("nested", "upstream"):
            check(f, slots, table)
            require(len(table) == len(labels), "unexpected original extras")
            controls[mode] = sorted({index[pair] for pair in zip(table, labels, strict=True)})
    solution = solve(a, controls)
    return dict(name=name, parent=digest(paths[name.split("-")[1]]), source=digest(paths["source"]),
                faces=triangles.tolist(), labels=labels, positions=len(v), columns=len(keys),
                seconds=time.perf_counter()-start, **solution)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    rows = []
    for trial in meshes(args.input):
        r = screen(*trial)
        print(r["name"], len(r["faces"]), *map(len, r["baselines"].values()),
              r["lower"], len(r["cover"]), round(r["seconds"], 3), flush=True)
        rows.append(r)
    data = dict(rows=rows, python=platform.python_version(), scipy=scipy.__version__,
                numpy=np.__version__, scripts={p.name: digest(p) for p in
                [Path(__file__), PROTOCOL, HERE/"screen_nested_provoking.py",
                 HERE/"nested_provoking.py", HERE/"provoking_inputs.py"]})
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, separators=(",", ":"), allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()

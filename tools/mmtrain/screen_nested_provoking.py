"""Check per-block lower bounds against real meshoptimizer index streams."""
import argparse
from collections import Counter
import json
from pathlib import Path
import time

from provoking_inputs import HERE, compact, digest, inputs, np, require, verify_indices
from nested_provoking import SIZES, assignment, groups
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching


def rank(faces):
    ids = {x: i for i, x in enumerate(sorted({x for t in faces for x in t}))}
    cols = [ids[x] for t in faces for x in t]
    graph = csr_matrix((np.ones(len(cols), dtype=np.int8), cols,
                        np.arange(0, len(cols)+1, 3)), shape=(len(faces), len(ids)))
    match = maximum_bipartite_matching(graph, perm_type="column")
    return len(ids), int(np.count_nonzero(match >= 0))


def check(faces, slots, remap):
    require(set(x for t in slots for x in t) == set(range(len(remap))), "unused/missing record")
    for i, (t, s) in enumerate(zip(faces, slots, strict=True)):
        require(s[0] == i, "wrong face ID")
        a = [remap[j] for j in s]
        k = t.index(a[0])
        require(a == t[k:]+t[:k], "position/winding mismatch")


def streams(up):
    faces = np.asarray(up["faces"]).reshape(-1, 3).tolist()
    ids = np.asarray(up["index"]).reshape(-1, 3).tolist()
    yield "upstream", faces, ids, up["remap"], 0, up["time_s"]
    seed = up["remap"][:len(faces)]
    for mode in ("routing", "global", "nested"):
        start = time.perf_counter()
        slots, remap, steps = assignment(faces, seed, mode)
        yield mode, faces, slots, remap, steps, time.perf_counter()-start


def evaluate(up):
    rows = {}
    bounds = []
    for mode, faces, slots, remap, steps, seconds in streams(up):
        check(faces, slots, remap)
        if not bounds:
            for lo, hi in groups(len(faces)):
                v, r = rank(faces[lo:hi])
                bounds.append([lo, hi, v, r])
        counts = [len({x for t in slots[lo:hi] for x in t}) for lo, hi, _, _ in bounds]
        for cnt, (lo, hi, v, r) in zip(counts, bounds):
            bound = hi-lo+v-r
            require(cnt >= bound, "count below minimum")
            if mode == "nested" or (mode == "global" and (hi-lo) == len(faces)):
                require(cnt == bound, f"unmet bound {lo} {hi} {cnt} {bound}")
        by_size = {}
        offset = 0
        for size in SIZES:
            stop = offset+(len(faces)+size-1)//size
            by_size[str(size)] = sum(counts[offset:stop])
            offset = stop
        require(offset == len(counts)-1 and counts[-1] == len(remap), "wrong root")
        rows[mode] = dict(records=len(remap), payload=24*len(remap)+12*len(faces),
                          steps=steps, seconds=seconds, by_size=by_size, counts=counts)
    return dict(methods=rows, blocks=bounds)


def meshes(directory):
    raw = json.loads((directory/"upstream.json").read_text())
    hashes = raw["hashes"]
    for name, h in hashes.items():
        require(digest((HERE if name.endswith(".py") else directory)/name) == h, "upstream mismatch")
    require(hashes["libmeshopt.so"] == "b2f1c56a43cf53519015b981b97db490771d27fde1cd676260abc7e9dc315a2b"
            and hashes["inputs.json"] == "7209041eadce93f5bb352d7119993f4485372969dccd6ee7c56c011a50d547ea",
            "upstream provenance")
    verify_indices(raw["meshes"])
    for i, paths in inputs(directory):
        for family in ("manymesh", "control"):
            name = i+"-"+family
            up = raw["meshes"][name]
            v, f = compact(paths[family])
            require(up["input"]["faces"] == f.flatten().tolist(), "wrong input")
            cache = np.asarray(up["cache"]["faces"]).reshape(-1, 3)
            require(Counter(map(tuple, f)) == Counter(map(tuple, cache)), "cache reorder changed faces")
            yield name, paths, v, up


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    start = time.perf_counter()
    rows = []
    for name, paths, v, up in meshes(args.folder):
        row = dict(name=name, parent=digest(paths[name.split("-")[1]]), positions=len(v),
                   faces=len(up["input"]["faces"])//3, reorder_s=up["reorder_s"])
        for order in ("input", "cache"):
            row[order] = evaluate(up[order])
        print(name, [(x["records"], x["by_size"]["32"]) for x in row["cache"]["methods"].values()],
              flush=True)
        rows.append(row)
    summary = {}
    for order in ("input", "cache"):
        methods = [row[order]["methods"] for row in rows]
        summary[order] = {}
        for other in ("upstream", "routing", "global"):
            def savings(key):
                return float(np.mean([1-key(m["nested"])/key(m[other]) for m in methods]))
            summary[order][other] = {str(s): savings(lambda r: r["by_size"][str(s)]) for s in SIZES}
            summary[order][other]["bytes"] = savings(lambda r: r["payload"])
        print(order, summary[order])
    require(len(rows) == 14, "incomplete cohort")
    upstream = args.folder/"upstream.json"
    data = dict(rows=rows, summary=summary, upstream=digest(upstream),
                hashes=json.loads(upstream.read_text())["hashes"], seconds=time.perf_counter()-start,
                scripts={s: digest(HERE/(s+".py")) for s in ("nested_provoking", "screen_nested_provoking")})
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(data, out, separators=(",", ":"), allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()

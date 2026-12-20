"""Check flat-record certificates with integer arithmetic and independent incidence lists."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

from provoking_inputs import HERE, digest, np, packed_flat, require
from screen_nested_provoking import meshes, streams


def verify_controls(cache, labels, stored):
    # Reconstruct greedy selections by scanning all scores, independently
    # of the heap and sparse matrix used for the original computation.
    triangles = np.asarray(cache["faces"]).reshape(-1, 3).tolist()
    candidates = defaultdict(set)
    for j, triangle in enumerate(triangles):
        for v in triangle:
            candidates[v, labels[j]].update((v, -1-j))
    ids = {k: i for i, k in enumerate(sorted(candidates))}
    for mode, _, _, table, *_ in streams(cache):
        if mode in ("upstream", "nested"):
            require(sorted({ids[p] for p in zip(table, labels, strict=True)}) == stored[mode],
                    "merged baseline")
    cols = [candidates[k] for k in ids]
    incident = defaultdict(list)
    for i, col in enumerate(cols):
        for item in col:
            incident[item].append(i)
    score = np.array(list(map(len, cols)), dtype=np.int32)
    selected = []
    counts = defaultdict(int)
    while len(counts) < len(incident):
        i = int(score.argmax())
        require(score[i] > 0, "stalled greedy")
        selected.append(i)
        for item in cols[i]:
            counts[item] += 1
            if counts[item] == 1:
                score[incident[item]] -= 1
    kept = []
    for i in reversed(selected):
        if any(counts[item] == 1 for item in cols[i]):
            kept.append(i)
        else:
            for item in cols[i]:
                counts[item] -= 1
    require(sorted(kept) == stored["greedy"], "greedy mismatch")


def certify(faces, labels, row):
    n = row["positions"]
    vertices = set()
    records = defaultdict(list)
    for i, (face, label) in enumerate(zip(faces, labels, strict=True)):
        require(len(set(face)) == len(face) == 3, "degenerate triangle")
        for v in face:
            vertices.add(v)
            records[v, label].append(n+i)
    require(vertices == set(range(n)) and len(records) == row["columns"], "incidence")
    cols = [[p, *records[p, l]] for p, l in sorted(records)]
    weights, den = row["weights"], row["denom"]
    require(len(weights) == n+len(faces) and all(type(x) is int and x >= 0 for x in weights)
            and type(den) is int and den > 0, "weights")
    for ids in [*row["baselines"].values(), row["cover"]]:
        require(len(set(ids)) == len(ids) and all(0 <= j < len(cols) for j in ids), "indices")
        require(len({r for j in ids for r in cols[j]}) == len(weights), "uncovered row")
    # Only positive-weight rows can charge a record. Distinct connected
    # components of these rows must charge disjoint sets of records.
    neighbors = {i: set() for i, w in enumerate(weights) if w}
    for col in cols:
        require(sum(weights[r] for r in col) <= den, "dual overload")
        active = [r for r in col if weights[r]]
        for u in active[1:]:
            neighbors[u].add(active[0])
            neighbors[active[0]].add(u)
    totals = []
    while neighbors:
        queue = [next(iter(neighbors))]
        total = 0
        while queue:
            i = queue.pop()
            if i in neighbors:
                total += weights[i]
                queue.extend(neighbors.pop(i))
        totals.append(total)
    require((sum(totals)+den-1)//den == row["lower"], "global bound")
    bound = sum((x+den-1)//den for x in totals)
    require(bound <= len(row["cover"]), "inconsistent certificates")
    return bound, [x for x in totals if x % den]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("certificate", type=Path)
    p.add_argument("--compact", type=Path, help="write without mesh connectivity or normals")
    args = p.parse_args()
    data = json.loads(args.certificate.read_text())
    for name, h in data["scripts"].items():
        require(digest(HERE/name) == h, name)
    names = {r["name"] for r in json.loads((HERE/"nested_provoking_raw_20261220.json").read_text())["rows"]}
    summary = defaultdict(list)
    for (name, paths, v, up), row in zip(meshes(args.input), data["rows"], strict=True):
        names.remove(name)
        require(row["name"] == name and row["source"] == digest(paths["source"])
                and row["parent"] == digest(paths[name.split("-")[1]]), "input")
        triangles = np.asarray(up["cache"]["faces"]).reshape(-1, 3)
        normals = packed_flat(v.astype(float), triangles, 0, 1)[0][::3, 3:]
        # Map the three raw float32 bit patterns to lexicographic label IDs.
        keys = [tuple(map(int, x)) for x in normals.copy().view(np.uint32)]
        lookup = {k: j for j, k in enumerate(sorted(set(keys)))}
        labels = [lookup[k] for k in keys]
        faces = triangles.tolist()
        h = hashlib.sha256(np.asarray([*triangles.ravel(), *labels], dtype="<u4").tobytes()).hexdigest()
        if args.compact:
            require(row.pop("faces") == faces and row.pop("labels") == labels, "labels")
            row.update(incidence_sha256=h, face_count=len(faces))
        require(row["incidence_sha256"] == h and row["face_count"] == len(faces), "registry")
        verify_controls(up["cache"], labels, row["baselines"])
        bound, fractional = certify(faces, labels, row)
        require(bound == len(row["cover"]), "optimality gap")
        b = min(map(len, row["baselines"].values()))
        f = len(faces)
        print(name, f, *map(len, row["baselines"].values()), row["lower"], bound,
              12*f+24*bound, [w/row["denom"] for w in fractional])
        summary[name.split("-")[0]].append((1-bound/f, 1-bound/b, 1-(12*f+24*bound)/(36*f)))
    require(not names and len(summary) == 7 and all(len(t) == 2 for t in summary.values()), "cohort")
    values = np.array([np.mean(a, axis=0) for a in summary.values()])*100
    idx = np.random.default_rng(20261220).integers(7, size=(200000, 7))
    print("vs original, best, original bytes", values.mean(axis=0),
          np.percentile(values[idx].mean(axis=1), [2.5, 97.5], axis=0))
    print("seconds total, greedy, LP, integer", [sum(r[k] for r in data["rows"]) for k in
          ("seconds", "greedy_s", "lp_s", "integer_s")])
    if args.compact:
        with args.compact.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(data, out, separators=(",", ":"), allow_nan=False)
            out.write("\n")


if __name__ == "__main__":
    main()

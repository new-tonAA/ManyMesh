"""Verify gap rank and all-offset reference savings on both archived face orders."""
import argparse
from bisect import bisect_right
from collections import defaultdict
import json
from pathlib import Path
import time

from screen_nested_provoking import (HERE, SIZES, check, digest, meshes, np, rank, require, streams)
from sliding_provoking import generate, numerator

NESTED = HERE/"nested_provoking_raw_20261220.json"


def expected_rank(faces, gap):
    # Assign one right-side ID per uninterrupted occurrence chain.
    last = {}
    count = 0
    labels = []
    for i, face in enumerate(faces):
        row = []
        for x in face:
            if x not in last or i-last[x][0] > gap:
                count += 1
                tag = count
            else:
                tag = last[x][1]
            last[x] = i, tag
            row.append(tag)
        labels.append(row)
    size, cardinality = rank(labels)
    require(size == count, "bad components")
    return 2*len(faces)-size+cardinality


def direct(slots, w):
    # Visit each clipped interval. All nonempty starts from 1-w to F-1
    # occur exactly once among the w possible offsets.
    counts = defaultdict(int)
    total = 0
    for end in range(len(slots)+w-1):
        if end < len(slots):
            for x in slots[end]:
                counts[x] += 1
        if end >= w:
            for x in slots[end-w]:
                counts[x] -= 1
                if not counts[x]:
                    del counts[x]
        total += len(counts)
    return total


def evaluate(up):
    metrics = {}
    for name, faces, slots, remap, _, _ in streams(up):
        metrics[name] = {str(w): numerator(slots, w) for w in SIZES}
    start = time.perf_counter()
    ids, records, gaps, scans = generate(faces, up["remap"][:len(faces)])
    elapsed = time.perf_counter()-start
    check(faces, ids, records)
    require(len(records) == len(remap), "suboptimal global count")
    for d in (*SIZES, len(faces)):
        require(bisect_right(gaps, d) == expected_rank(faces, d), f"failed rank at gap {d}")
    best = {}
    for w in SIZES:
        value = numerator(ids, w)
        require(value == direct(ids, w) == 3*w*len(faces)-sum(max(w-d, 0) for d in gaps),
                "cost mismatch")
        require(all(value <= costs[str(w)] for costs in metrics.values()), "not minimum")
        best[str(w)] = value
    metrics["sliding"] = best
    return dict(records=len(records), scans=scans, seconds=elapsed, totals=metrics, kept=gaps)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("upstream", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    require(digest(NESTED) == "d86f47a459871f736c5d632e2f013f8775989a1b9d4708db2edd6921ee728aa6",
            "changed reference")
    start = time.perf_counter()
    rows = []
    for name, paths, v, up in meshes(args.upstream):
        r = dict(name=name, source=digest(paths["source"]), parent=digest(paths[name.split("-")[1]]))
        for order in ("input", "cache"):
            r[order] = evaluate(up[order])
        rows.append(r)
        print(name, [m["32"] for m in r["cache"]["totals"].values()], flush=True)
    require(len(rows) == 14, "incomplete test")
    summary = {}
    for order in ("input", "cache"):
        table = [r[order]["totals"] for r in rows]
        summary[order] = {k: {str(w): float(np.mean(
            [1-a["sliding"][str(w)]/a[k][str(w)] for a in table])) for w in SIZES}
                          for k in table[0] if k != "sliding"}
        print(order, summary[order])
    data = dict(rows=rows, summary=summary, seconds=time.perf_counter()-start, nested=digest(NESTED),
                scripts={s: digest(HERE/(s+".py")) for s in
                         ("sliding_provoking", "screen_sliding_provoking", "screen_nested_provoking")})
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(data, out, separators=(",", ":"), allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()

"""Normalize boundary sectors and compute exact simplex lifetime precedence."""
from collections import defaultdict
import json
from pathlib import Path
import random
import struct
import sys
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_endpoint_refinement as base
from probe_endpoint_refinement import canonical, require, sha256, sides

SPEC = base.HERE / "ENDPOINT_FAN_PROTOCOL_20261221.md"
RESULT = base.OUT / "endpoint-fan-20261221.json"
BINARY = base.OUT / "endpoint-fan-20261221.bin"


def normalized(faces):
    if base.disk(faces):
        return {(u, v) for u, v in base.boundary({e for f in faces for e in sides(f)})}
    # Directed link arcs u -> v at center c correspond to triangles (c,u,v).
    links = defaultdict(dict)
    for a, b, c in faces:
        for center, u, v in ((a, b, c), (b, c, a), (c, a, b)):
            links[center][u] = v
    labels = {}
    for center, link in links.items():
        starts = link.keys() - set(link.values())
        if not starts:
            if not base.one_walk(link, True):
                return None
            for n in link:
                labels[center, n] = (center, -1, -1)
            continue
        count = 0
        for start in starts:
            path = []
            n = start
            while n in link:
                path.append(n)
                n = link[n]
            for u in path:
                labels[center, u] = (center, start, n)
            count += len(path)
        if count != len(link):
            return None
    return base.disk([(labels[a, b], labels[b, c], labels[c, a]) for a, b, c in faces])


def valid_group(a, b):
    if not a or not b:
        return False
    if {tuple(sorted(f)) for f in a} & {tuple(sorted(f)) for f in b}:
        return False
    # Every rim vertex of a simple disk has only one sector. If only one
    # side needs splitting the normalized rims cannot agree.
    rim = normalized(a)
    return bool(rim) and rim == normalized(b)


def get_levels():
    prior = json.loads(base.RESULT.read_text())
    for path in (base.SOURCE, base.TARGET, base.FRONTIER, Path(base.__file__)):
        require(prior["hashes"][path.name] == sha256(path), "changed source")
    positions, source, rim = base.prepare()
    levels = [set(map(canonical, source))]
    for row in prior["levels"]:
        faces = np.asarray(row["indices"]).reshape(-1, 3).tolist()
        require(base.audit(faces, positions) == rim, "invalid snapshot")
        levels.append(set(map(canonical, faces)))
    require(prior["levels"][-1]["indices"] ==
            json.loads(base.TARGET.read_text())["simplifier"]["indices"], "witness")
    return prior, positions, rim, levels


def plans(prior, levels):
    pairs = {}
    best, monotone = {0: (0, 0, [0])}, {0: (0, 0, [0])}
    for j in range(1, len(levels)):
        for i in range(j):
            key = f"{i}-{j}"
            row = prior["pairs"][key]
            if row["peak"] > 128:
                continue
            parts, _ = base.components(levels[i], levels[j])
            require(sorted([(len(a), len(b)) for a, b in parts], reverse=True)
                    == list(map(tuple, row["sizes"])), "component sizes")
            reverse = {canonical((a, c, b)) for a, b, c in levels[i]} & levels[j]
            failed = sum(not valid_group(a, b) for a, b in parts)
            increases = sum(len(a) < len(b) for a, b in parts)
            pairs[key] = dict(failed=failed, increases=increases, reverse=len(reverse))
            if failed or reverse:
                continue
            for table in (best, monotone):
                if i not in table or (table is monotone and increases):
                    continue
                steps, cost, path = table[i]
                option = steps+1, cost+sum(row["changed"]), path+[j]
                if j not in table or option < table[j]:
                    table[j] = option
    return pairs, best, monotone


def simplex_sets(part):
    return ({tuple(sorted(t)) for t in part},
            {tuple(sorted(e)) for t in part for e in sides(t)},
            {v for t in part for v in t})


def dependencies(events):
    names = ("producer", "faces", "all", "touch")
    graphs = {key: [set() for _ in events] for key in names}
    last, writer, touches = {}, {}, {}
    for i, (stage, a, b) in enumerate(events):
        before, after = simplex_sets(a), simplex_sets(b)
        for k, (old, new) in enumerate(zip(before, after)):
            for item in old ^ new:
                key = k, item
                if key in last:
                    prev, sign = last[key]
                    require(sign != (item in new) and events[prev][0] < stage, "lifetime")
                    graphs["all"][i].add(prev)
                    if k == 0:
                        graphs["faces"][i].add(prev)
                last[key] = i, item in new
        for f in a:
            if f in writer:
                graphs["producer"][i].add(writer[f])
        for f in b:
            writer[f] = i
        for vertex in before[2] | after[2]:
            stamp, ids, prev = touches.get(vertex, (-1, set(), set()))
            if stamp != stage:
                prev, ids = ids, set()
            graphs["touch"][i].update(prev)
            ids.add(i)
            touches[vertex] = stage, ids, prev
    return graphs


def closure(pred):
    masks, depth, reduced = [], [], []
    for i, deps in enumerate(pred):
        mask, keep = 0, []
        for d in sorted(deps, reverse=True):
            if not (mask >> d) & 1:
                keep.append(d)
                mask |= masks[d] | (1 << d)
        reduced.append(sorted(keep))
        masks.append(mask)
        depth.append(1 + max((depth[d] for d in keep), default=0))
    stats = dict(arcs=sum(map(len, pred)), reduced=sum(map(len, reduced)), depth=max(depth),
                 ordered=sum(m.bit_count() for m in masks),
                 maxClosure=1+max(m.bit_count() for m in masks))
    return masks, reduced, stats


def stream(source, events, reduced):
    # Immutable position table shared by both baselines. Face records are
    # uint16 triples. Implicit new face handles follow append order.
    mesh = {f: i for i, f in enumerate(sorted(source))}
    next_id = len(mesh)
    data = bytearray(struct.pack("<II", next_id, len(events)))
    for f in mesh:
        data.extend(struct.pack("<3H", *f))
    for (_, a, b), deps in zip(events, reduced, strict=True):
        data.extend(struct.pack("<3H", len(a), len(b), len(deps)))
        data.extend(struct.pack(f"<{len(deps)}I", *deps))
        data.extend(struct.pack(f"<{len(a)}I", *(mesh.pop(f) for f in a)))
        for f in b:
            require(f not in mesh, "duplicate face")
            mesh[f] = next_id
            next_id += 1
            data.extend(struct.pack("<3H", *f))
    return data, set(mesh)


def check(positions, rim, levels, path, events, pred):
    def replay(order):
        current, used = levels[0].copy(), set()
        for i in order:
            _, a, b = events[i]
            require(i not in used and set(pred[i]) <= used, "not an ideal")
            require(current.issuperset(a) and current.isdisjoint(b), "missing or duplicate")
            current.difference_update(a)
            current.update(b)
            used.add(i)
        require(base.audit(sorted(current), positions) == rim, "mixed boundary")
        return current

    for stage, snapshot in enumerate(path[1:]):
        require(replay([i for i, e in enumerate(events) if e[0] <= stage]) == levels[snapshot],
                "snapshot replay")
    masks = closure(pred)[0]
    largest = max(range(len(masks)), key=lambda n: masks[n].bit_count())
    examples = [(masks[largest] | (1 << largest), range(len(events)))]
    rng = random.Random(20261221)
    children = defaultdict(list)
    for n, parents in enumerate(pred):
        for p in parents:
            children[p].append(n)
    for _ in range(32):
        degree = list(map(len, pred))
        ready = [n for n, count in enumerate(degree) if not count]
        order, bits = [], 0
        for _ in range(rng.randrange(len(events)+1)):
            j = rng.randrange(len(ready))
            ready[j], ready[-1] = ready[-1], ready[j]
            n = ready.pop()
            order.append(n)
            if rng.randrange(2):
                bits |= masks[n] | (1 << n)
            for c in children[n]:
                degree[c] -= 1
                if not degree[c]:
                    ready.append(c)
        examples.append((bits, order))
    return [dict(events=bits.bit_count(), faces=len(replay([i for i in order if bits >> i & 1])),
                 ideal=hex(bits)) for bits, order in examples]


def main():
    start = perf_counter()
    require(not RESULT.exists() and not BINARY.exists(), "create-only receipt")
    prior, positions, rim, levels = get_levels()
    pairs, best, monotone = plans(prior, levels)
    report = dict(pairs=pairs, best=best, monotone=monotone, script=sha256(Path(__file__)),
                  protocol=sha256(SPEC), prior=sha256(base.RESULT))
    print("plan", best.get(16), "monotone", monotone.get(16), flush=True)
    if 16 in best:
        path = best[16][-1]
        events = [(k, a, b) for k, (i, j) in enumerate(zip(path, path[1:]))
                  for a, b in base.components(levels[i], levels[j])[0]]
        graphs = dependencies(events)
        masks, reduced, _ = closure(graphs["all"])
        stats = {}
        for name, graph in graphs.items():
            other, _, info = closure(graph)
            info["missing"] = sum((m & ~o).bit_count() for m, o in zip(masks, other))
            info["extra"] = sum((o & ~m).bit_count() for m, o in zip(masks, other))
            stats[name] = info
        print(len(events), stats, flush=True)
        data, final = stream(levels[0], events, reduced)
        require(final == levels[16], "stream endpoint")
        samples = check(positions, rim, levels, path, events, reduced)
        with BINARY.open("xb") as out:
            out.write(data)
        report.update(events=events, predecessors=reduced, stats=stats, samples=samples,
                      increases=sum(len(b)>len(a) for _, a, b in events),
                      neutral=sum(len(b)==len(a) for _, a, b in events),
                      endpointBytes=6*(len(levels[0])+len(levels[16])), bytes=len(data),
                      binary=sha256(BINARY))
    base.save(RESULT, report, start)


if __name__ == "__main__":
    main()

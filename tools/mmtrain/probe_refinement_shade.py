"""Essential expansion variables for opaque, ordered fragments with repeated shades."""
from collections import defaultdict
import json
from math import hypot
from pathlib import Path
import random
import sys
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_refinement_support as s
from probe_refinement_support import require, sha256, PIXELS
from cut_visibility_dp_actual_graph import triangle_mask, orient2, SAMPLES

PROTOCOL = s.HERE / "REFINEMENT_SHADE_PROTOCOL_20261221.md"
OUT = s.direct.ROOT / "out/refinement-shade-20261221.json"
SLOTS = PIXELS * 12
EMPTY = (float("-inf"), 0)


def raster(faces, positions, proj, bounds):
    hits = {}
    for tri in faces:
        masks = triangle_mask(tri, positions, 48, 48, bounds)
        if not masks:
            continue
        a, b, c = (positions[i] for i in tri)
        x, y, z = (b[j] - a[j] for j in range(3))
        u, v, w = (c[j] - a[j] for j in range(3))
        nx, ny, nz = y*w-z*v, z*u-x*w, x*v-y*u
        color = round(32 + 223 * abs(nz) / hypot(nx, ny, nz))
        pa, pb, pc = (proj[i] for i in tri)
        area = orient2(pa, pb, *pc)
        for p, mask in masks.items():
            py, px = divmod(p, 48)
            for bit, (dx, dy) in enumerate(SAMPLES):
                if mask & (1 << bit):
                    point = (px + dx, py + dy)
                    depth = a[2] + (z * orient2(pc, pa, *point) + w * orient2(pa, pb, *point)) / area
                    slot = 4*p + bit
                    hits[slot] = max(hits.get(slot, EMPTY), (depth, color))
    return hits


def raster_all(nodes, positions, faces, bounds, masks):
    # Convert each sample's ordered keys to integer ranks independently.
    ranks = np.zeros((len(nodes), SLOTS), dtype=np.uint16)
    colors = np.zeros((SLOTS, len(nodes)+2), dtype=np.uint8)
    reference = np.zeros(SLOTS, dtype=np.uint8)
    for i, box in enumerate(bounds):
        x0, y0, x1, y1 = box
        proj = [((x-x0)*(48/(x1-x0)), (y1-y)*(48/(y1-y0))) for x, y, z in positions]
        columns = defaultdict(dict)
        for n, node in nodes.items():
            idx = node["indices"]
            hits = raster((idx[j:j+3] for j in range(0, len(idx), 3)), positions, proj, box)
            offset = i*PIXELS*4
            require(sum(1 << j for j in hits) == ((masks[n] >> offset) & ((1 << (4*PIXELS))-1)),
                    "coverage mismatch")
            for j, key in hits.items():
                columns[offset+j][n] = key
        for j, col in columns.items():
            keys = sorted(set(col.values()))
            order = {key: k for k, key in enumerate(keys, 1)}
            for n, key in col.items():
                ranks[n, j] = order[key]
                colors[j, order[key]] = key[1]
        for j, key in raster(faces, positions, proj, box).items():
            reference[offset+j] = key[1]
        positions = [(y, z, x) for x, y, z in positions]
    return ranks, colors, reference


def maxima(parts):
    if not parts:
        return {0}
    floor = max(min(x) for x in parts)
    return {k for part in parts for k in part if k >= floor}


def compile_support(roots, children, paths, ranks, colors, fixed):
    internal = [n for n, group in children.items() if group and
                (n in roots or paths[n].intersection(roots))]
    local, depth, shade, rescued = (dict.fromkeys(internal, 0) for _ in range(4))
    for slot in np.flatnonzero(ranks.any(axis=0)).tolist():
        column = ranks[:, slot]
        color = colors[slot]
        active = set(np.flatnonzero(column).tolist())
        active.update(*(paths[n] for n in list(active)))
        inside = {}
        for n in sorted(active):
            inside[n] = {int(column[n])}
            if children[n]:
                inside[n].update(maxima([inside.get(c, {0}) for c in children[n]]))

        def visit(group, outside):
            for n in group:
                if n not in active or not children[n]:
                    continue
                other = maxima([outside] + [inside[c] for c in group if c != n and c in active])
                a, b = sorted((int(column[n]), max(int(column[c]) for c in children[n])))
                if a < b:
                    local[n] |= 1 << slot
                    if min(other) < b:
                        depth[n] |= 1 << slot
                        if any(k < b and color[max(k, a)] != color[b] for k in other):
                            shade[n] |= 1 << slot
                            if color[max(min(other), a)] == color[b]:
                                rescued[n] |= 1 << slot
                visit(children[n], other)

        visit(roots, {int(fixed[slot])})
    return dict(local=local, depth=depth, shade=shade, rescued=rescued)


def render(cut, ranks, colors):
    return colors[np.arange(SLOTS), ranks[list(cut)].max(axis=0)]


def check_conditional(nodes, children, paths, ranks, colors):
    outside = [n for n in children if not children[n] and 366 not in paths[n]]
    predicted = compile_support([366], children, paths, ranks, colors,
                                ranks[outside].max(axis=0))["shade"]
    cuts = s.exhaustive_cuts([366], nodes)
    images = {frozenset(cut): render(outside + list(cut), ranks, colors) for cut in cuts}
    observed = dict.fromkeys(predicted, 0)
    edges = 0
    for cut, image in images.items():
        for n in cut:
            if children[n]:
                after = images[(cut - {n}) | set(children[n])]
                observed[n] |= int.from_bytes(np.packbits(image != after, bitorder="little"), "little")
                edges += 1
    require(edges == 187 and predicted == observed, "conditional shade support")
    return sum(v.bit_count() for v in observed.values())


def replay(doc, roots, children, paths, ranks, colors, changes):
    rng = random.Random(20261221)
    prod = set().union(*(paths[n] for n in doc["selectedNodes"]))
    examples = [set(), set(changes), prod]
    for _ in range(256):
        expanded = set()
        for n in reversed(sorted(changes)):
            if paths[n] <= expanded and rng.randrange(2):
                expanded.add(n)
        examples.append(expanded)
    # Minimal completion can differ at every sample. Propagate its split bits
    # from children, then compose the selected subtrees bottom up.
    observable = {n: np.unpackbits(np.frombuffer(bits.to_bytes(SLOTS//8, "little"),
                                                dtype=np.uint8), bitorder="little")
                  for n, bits in changes.items()}
    for expanded in examples:
        keys, used = {}, {}
        for n in sorted(children):
            keys[n] = ranks[n]
            if n in expanded:
                used[n] = observable[n].copy()
                for c in children[n]:
                    if c in used:
                        used[n] |= used[c]
                keys[n] = np.where(used[n], np.maximum.reduce([keys[c] for c in children[n]]), ranks[n])
        predicted = colors[np.arange(SLOTS), np.maximum.reduce([keys[n] for n in roots])]
        actual = render(s.frontier(roots, children, expanded), ranks, colors)
        require(np.array_equal(predicted, actual), "whole forest shade replay")
    return len(examples)


def main():
    start = perf_counter()
    require(not OUT.exists(), "create-only receipt")
    doc, rows, nodes, roots, children, paths, hits, _, hashes, bounds, pos, faces = s.load_case()
    ranks, colors, reference = raster_all(nodes, pos, faces, bounds, hits)
    require(np.array_equal(reference, render(doc["leaves"], ranks, colors)), "leaf shade mismatch")
    raster_done = perf_counter()
    changes = compile_support(roots, children, paths, ranks, colors, np.zeros(SLOTS))
    compiled = perf_counter()
    record = dict(inputs=hashes, metadata=s.metadata(), script=sha256(Path(__file__)),
                  protocol=sha256(PROTOCOL), numpy=np.__version__,
                  rasterSeconds=raster_done-start, supportSeconds=compiled-raster_done,
                  conditionalIncidences=check_conditional(nodes, children, paths, ranks, colors),
                  replays=replay(doc, roots, children, paths, ranks, colors, changes["shade"]),
                  minOnlyMissed=sum(b.bit_count() for b in changes.pop("rescued").values()))
    for name, masks in changes.items():
        stats = s.structural(masks, PIXELS * 3, rows)
        stats["variableSamples"] = s.union(masks.values()).bit_count()
        record[name] = stats
        print(name, stats["histogram"], stats["sampleIncidences"],
              stats["variableSamples"], [o["inducedWidth"] for o in stats["orders"]])
    record.update(seconds=perf_counter()-start, peakBytes=psutil.Process().memory_info().peak_wset)
    print("missed", record["minOnlyMissed"], "conditional", record["conditionalIncidences"])
    with OUT.open("x") as stream:
        json.dump(record, stream, allow_nan=False)


if __name__ == "__main__":
    main()

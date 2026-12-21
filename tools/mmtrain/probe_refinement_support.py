"""Measure exact single-refinement support on the frozen Monkey forest."""
from collections import Counter
from functools import reduce
import json
from operator import or_
from pathlib import Path
import platform
import random
import sys
from time import perf_counter

import psutil

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import probe_cut_raster_separator_scope as direct
from cut_visibility_dp_actual_graph import (
    exhaustive_cuts, load_obj_face_use_order, raster_nodes, read_mmb, render_cut, sha256,
)
from probe_continuation_dominance_cut_dp import pack_masks, raster_source

PROTOCOL = HERE / "REFINEMENT_SUPPORT_PROTOCOL_20261221.md"
OUT = direct.ROOT / "out/refinement-support-20261221.json"
PIXELS = 48 * 48


def require(condition, message):
    if not condition:
        raise ValueError(message)


def union(values):
    return reduce(or_, values, 0)


def support(roots, children, hits, background=0):
    forced, changes, visible = {}, {}, {}

    def inside(n):
        forced[n] = hits[n]
        if children[n]:
            forced[n] &= union(inside(c) for c in children[n])
            changes[n] = hits[n] ^ union(hits[c] for c in children[n])
        return forced[n]

    def outside(group, blocker):
        for n in group:
            if children[n]:
                other = blocker | union(forced[c] for c in group if c != n)
                visible[n] = changes[n] & ~other
                outside(children[n], other)

    for root in roots:
        inside(root)
    outside(roots, background)
    return changes, visible


def scopes_for(changes, pixels):
    scopes = [[] for _ in range(pixels)]
    for n, mask in sorted(changes.items()):
        while mask:
            p = ((mask & -mask).bit_length() - 1) // 4
            scopes[p].append(n)
            mask &= ~(15 << (4 * p))
    return list(map(tuple, scopes))


def structural(changes, pixels, rows):
    scopes = scopes_for(changes, pixels)
    graph = {n: set() for n in changes}
    for n in graph:
        for c in rows[n]["children"]:
            if c in graph:
                graph[c].add(n)
                graph[n].add(c)
    for scope in set(scopes):
        for n in scope:
            graph[n].update(c for c in scope if c != n)
    orders = []
    for method in (direct.choose_min_degree, direct.choose_min_fill,
                   direct.choose_fill_triangle_tie):
        order = []

        def pick(adj, nodes):
            order.append(method(adj, nodes))
            return order[-1]

        info = direct.eliminate(graph, rows, pick)
        info.update(ordering=method.__name__, order=order)
        orders.append(info)
    return dict(scopes=scopes, histogram=dict(Counter(map(len, scopes))),
                sampleIncidences=sum((mask & ((1 << (pixels * 4)) - 1)).bit_count()
                                     for mask in changes.values()),
                edges=sum(map(len, graph.values())) // 2, orders=orders)


def frontier(roots, children, expanded):
    def visit(n):
        if n in expanded:
            for c in children[n]:
                yield from visit(c)
        else:
            yield n
    return tuple(n for root in roots for n in visit(root))


def ancestors(children):
    paths = {}
    for n in reversed(sorted(children)):
        paths.setdefault(n, frozenset())
        for c in children[n]:
            require(c < n and c not in paths, "expected ordered forest")
            paths[c] = paths[n] | {n}
    return paths


def load_case():
    prior = json.loads(direct.OUT.read_text())
    hashes = {}
    for key, path in (("graph", direct.GRAPH), ("mmb", direct.MMB), ("source", direct.SOURCE)):
        hashes[key] = sha256(path)
        require(hashes[key] == prior[key + "Sha256"], key)
    doc = json.loads(direct.GRAPH.read_text())
    rows = {r["id"]: r for r in doc["dag"]}
    mmb = read_mmb(direct.MMB, range(len(rows)))
    nodes = mmb["nodes"]
    children = {n: rows[n]["children"] for n in rows}
    paths = ancestors(children)
    roots = doc["roots"]
    require(sorted(roots) == sorted(n for n in paths if not paths[n]), "roots")
    require(all(nodes[n]["children"] == children[n] and
                len(nodes[n]["indices"]) == 3 * rows[n]["tri"] for n in rows), "binary")
    xyz, faces = load_obj_face_use_order(direct.SOURCE)
    require(len(xyz) == mmb["sourceCount"] and len(faces) == 15744, "OBJ")
    positions = xyz + [tuple(row[0]) for row in mmb["generated"]]
    leaves = tuple(n for n in rows if not children[n])
    hits, target, bounds_list = dict.fromkeys(rows, 0), 0, []
    view_positions = positions
    for i in range(3):
        masks, bounds = raster_nodes(mmb, view_positions, 48, 48, sorted(rows))
        bounds_list.append(bounds)
        source = raster_source(view_positions, faces, 48, 48, bounds)
        require(source == render_cut(leaves, masks, PIXELS), "source/leaf mismatch")
        target |= pack_masks(source) << (4 * i * PIXELS)
        for n in rows:
            hits[n] |= sum(m << (4 * (p + i * PIXELS)) for p, m in masks[n].items())
        view_positions = [(y, z, x) for x, y, z in view_positions]
    return doc, rows, nodes, roots, children, paths, hits, target, hashes, bounds_list, positions, faces


def conditional(nodes, children, paths, hits):
    outside = tuple(n for n in children if not children[n] and 366 not in paths[n])
    bg = union(hits[n] for n in outside)
    _, predicted = support([366], children, hits, bg)
    cuts = exhaustive_cuts([366], nodes)
    images = {frozenset(cut): bg | union(hits[n] for n in cut) for cut in cuts}
    observed = dict.fromkeys(predicted, 0)
    edges = 0
    for cut, image in images.items():
        for n in cut:
            if children[n]:
                observed[n] |= image ^ images[(cut - {n}) | set(children[n])]
                edges += 1
    require(len(images) == 73 and observed == predicted, "conditional toggle support")
    return outside, bg, predicted, images, edges


def replay(doc, roots, children, paths, hits, visible):
    rng = random.Random(20261221)
    selected = set(doc["selectedNodes"])
    prod = set().union(*(paths[n] for n in selected))
    require(set(frontier(roots, children, prod)) == selected, "production frontier")
    examples = [set(), set(visible), prod]
    for _ in range(256):
        expanded = set()
        for n in reversed(sorted(visible)):
            if paths[n] <= expanded and rng.randrange(2):
                expanded.add(n)
        examples.append(expanded)
    groups = {}
    for p, scope in enumerate(scopes_for(visible, PIXELS * 3)):
        groups[scope] = groups.get(scope, 0) | (15 << (4 * p))
    cache = {}
    for expanded in examples:
        actual = union(hits[n] for n in frontier(roots, children, expanded))
        for scope, mask in groups.items():
            chosen = frozenset(expanded.intersection(scope))
            if chosen not in cache:
                minimal = chosen.union(*(paths[n] for n in chosen))
                cache[chosen] = union(hits[n] for n in frontier(roots, children, minimal))
            require((actual ^ cache[chosen]) & mask == 0, "mask replay")
    return len(examples), len(cache)


def metadata():
    files = [PROTOCOL, Path(__file__), Path(direct.__file__), direct.OUT]
    for mod in ("cut_visibility_dp_actual_graph", "audit_mixed_group_cut_geometry",
                "probe_continuation_dominance_cut_dp"):
        files.append(Path(sys.modules[mod].__file__))
    return dict(python=sys.version, platform=platform.platform(), cpu=platform.processor(),
                psutil=psutil.__version__, hashes={p.name: sha256(p) for p in files})


def main():
    start = perf_counter()
    require(not OUT.exists(), "create-only receipt")
    doc, rows, nodes, roots, children, paths, hits, target, hashes, bounds, _, _ = load_case()
    raster = perf_counter()
    local, visible = support(roots, children, hits)
    compiled = perf_counter()
    _, _, _, images, edges = conditional(nodes, children, paths, hits)
    replay_count, completions = replay(doc, roots, children, paths, hits, visible)
    report = dict(metadata=metadata(), inputs=hashes, bounds=bounds, cuts=len(images),
                  edges=edges, replays=replay_count, completions=completions,
                  rasterAndLoadSeconds=raster-start, supportSeconds=compiled-raster, views={})
    for i, name in enumerate(("xy", "xy_yz", "xy_yz_zx"), 1):
        record = {k: structural({n: bits & ((1 << (4 * PIXELS * i)) - 1)
                                 for n, bits in masks.items()}, PIXELS * i, rows)
                  for k, masks in (("local", local), ("essential", visible))}
        record["variableSamples"] = (union(visible.values()) & ((1 << (4 * PIXELS * i)) - 1)).bit_count()
        report["views"][name] = record
        for key in ("local", "essential"):
            item = record[key]
            print(name, key, item["histogram"], item["sampleIncidences"],
                  [o["inducedWidth"] for o in item["orders"]], record["variableSamples"])
    report.update(seconds=perf_counter()-start, peakBytes=psutil.Process().memory_info().peak_wset)
    with OUT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)


if __name__ == "__main__":
    main()

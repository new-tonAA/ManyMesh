"""Forced face groups for two oriented mesh snapshots with immutable vertex IDs."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import perf_counter

import numpy as np
import psutil

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cut_visibility_dp_actual_graph import load_obj_face_use_order, sha256
from probe_refinement_support import require

OUT = HERE.parents[1] / "out"
SPEC = HERE / "ENDPOINT_REFINEMENT_PROTOCOL_20261221.md"
SOURCE = OUT / "cvr-dp-monkey-20261214/monkey-positions.obj"
TARGET = OUT / "refinement-meshopt-20261221.json"
FRONTIER = OUT / "refinement-frontier-20261221.json"
RESULT = OUT / "endpoint-refinement-20261221.json"
MODULE = OUT / "research-baselines/meshoptimizer-v1.3/js/meshopt_simplifier.js"
HELPER = HERE / "meshopt_v13_position_batch.mjs"


def canonical(f):
    a, b, c = f
    return min((a, b, c), (b, c, a), (c, a, b))


def sides(f):
    a, b, c = f
    return ((a, b), (b, c), (c, a))


def boundary(edges):
    return {(a, b) for a, b in edges if (b, a) not in edges}


def one_walk(successor, cycle):
    if not successor:
        return False
    starts = successor.keys() - set(successor.values())
    if len(starts) != int(not cycle):
        return False
    start = next(iter(starts or successor))
    visited = set()
    n = start
    while n in successor and n not in visited:
        visited.add(n)
        n = successor[n]
    return len(visited) == len(successor) and (n == start if cycle else n not in successor)


def audit(faces, positions):
    require(len({tuple(sorted(t)) for t in faces}) == len(faces), "duplicate")
    idx = np.array(faces)
    require(idx.min() >= 0 and idx.max() < len(positions), "index")
    a, b, c = positions[idx].transpose(1, 0, 2)
    require(np.all(np.linalg.norm(np.cross(b-a, c-a), axis=1) > 1e-12), "area")
    links = defaultdict(dict)
    for a, b, c in faces:
        for u, v, w in ((a, b, c), (b, c, a), (c, a, b)):
            require(v not in links[u], "repeated directed edge")
            links[u][v] = w
    border = {(u, v) for u in links for v in links[u] if u not in links[v]}
    rim = {u for u, v in border}
    require(all(one_walk(link, v not in rim) for v, link in links.items()), "vertex link")
    return border


def disk(faces):
    # Endpoint validity implies every restricted fan is a union of paths
    # or one cycle. A simple boundary leaves one path at each rim vertex.
    if not faces:
        return None
    directed = {e for f in faces for e in sides(f)}
    border = boundary(directed)
    if len(dict(border)) != len(border) or not one_walk(dict(border), True):
        return None
    vertices = {u for u, v in directed}
    if 2*len(vertices) - len(faces) - len(border) != 2:
        return None
    links = defaultdict(set)
    for u, v in directed:
        links[u].add(v)
        links[v].add(u)
    seen, stack = set(), [next(iter(vertices))]
    while stack:
        u = stack.pop()
        if u not in seen:
            seen.add(u)
            stack.extend(links[u] - seen)
    return border if seen == vertices else None


def components(left, right):
    # Equal oriented faces are isolated pairs by the common-direction rule.
    changed = [sorted(left-right), sorted(right-left)]
    maps = []
    offset = 0
    for part in changed:
        maps.append({e: i for i, f in enumerate(part, offset) for e in sides(f)})
        offset += len(part)
    parent = list(range(offset))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def join(i, j):
        a, b = root(i), root(j)
        if a != b:
            parent[max(a, b)] = min(a, b)

    common = maps[0].keys() & maps[1].keys()
    for edge in common:
        join(maps[0][edge], maps[1][edge])
    for mapping in maps:
        for u, v in mapping.keys() - common:
            join(mapping[u, v], mapping[v, u])
    edge_peak = max((max(Counter(root(i) for i in indices).values(), default=0)
                     for indices in (range(len(changed[0])), range(len(changed[0]), offset))))
    # Include common edges on unchanged faces when determining fan ownership.
    anchors = {v for e in common for v in e} | {v for t in left & right for v in t}
    owners = [{u: i for (u, v), i in m.items()} for m in maps]
    for v in (owners[0].keys() & owners[1].keys()) - anchors:
        join(owners[0][v], owners[1][v])
    groups = defaultdict(lambda: [[], []])
    for i, f in enumerate(changed[0] + changed[1]):
        groups[root(i)][int(i >= len(changed[0]))].append(f)
    return list(groups.values()), edge_peak


def analyze(left, right):
    parts, edge_peak = components(left, right)
    sizes = [(len(a), len(b)) for a, b in parts]
    peak = max((max(pair) for pair in sizes), default=0)
    failed = 0
    for a, b in parts:
        rim = disk(a)
        if rim is None or rim != disk(b):
            failed += 1
    return dict(edgePeak=edge_peak, peak=peak, groups=len(parts), failedDisks=failed,
                over128=sum(max(pair) > 128 for pair in sizes),
                changed=[len(left-right), len(right-left)],
                sizes=sorted(sizes, reverse=True), eligible=peak <= 128 and failed == 0)


def generate(positions, faces, targets):
    spec = (HERE / "REFINEMENT_MESHOPT_PROTOCOL_20261221.md").read_text()
    require(sha256(HELPER) in spec and sha256(MODULE) in spec, "unrecognized helper")
    git = ["git", "-c", "core.autocrlf=true", "-c", "core.filemode=false",
           "-C", str(MODULE.parents[1])]
    revision = subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
    require(revision in spec and not subprocess.check_output(git + ["status", "--porcelain"]),
            "upstream revision")
    request = dict(positions=positions.ravel().tolist(), indices=np.asarray(faces).ravel().tolist())
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        src, dst = Path(folder)/"in.json", Path(folder)/"out.json"
        src.write_text(json.dumps([dict(request, targetTriangles=n) for n in targets]))
        subprocess.run(["node", HELPER, MODULE, src, dst], check=True, timeout=120)
        return json.loads(dst.read_text())


def prepare():
    spec = SPEC.read_text()
    require(all(sha256(p) in spec for p in (SOURCE, TARGET, FRONTIER)), "input identity")
    points, source = load_obj_face_use_order(SOURCE)
    require(len(set(points)) == len(points) and len(source) == 15744, "source")
    positions = np.array(points)
    rim = audit(source, positions)
    require(len(rim) == 168, "source boundary")
    return positions, source, rim


def save(path, report, start):
    report.update(seconds=perf_counter()-start, python=sys.version, numpy=np.__version__,
                  psutil=psutil.__version__, cpu=platform.processor(), platform=platform.platform(),
                  node=subprocess.check_output(["node", "--version"], text=True).strip(),
                  peakPythonBytes=psutil.Process().memory_info().peak_wset,
                  hashes={p.name: sha256(p) for p in (SPEC, SOURCE, TARGET, FRONTIER, HELPER,
                          MODULE, Path(__file__), HERE/"cut_visibility_dp_actual_graph.py",
                          HERE/"probe_refinement_support.py")})
    with path.open("x") as stream:
        json.dump(report, stream, allow_nan=False)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    positions, source, rim = prepare()
    levels = {0: set(map(canonical, source))}
    frontier = [t for row in json.loads(FRONTIER.read_text())["roots"].values() for t in row["indices"]]
    require(len(frontier) == 7872 and audit(frontier, positions) == rim, "frontier")
    control = analyze(levels[0], set(map(canonical, frontier)))
    targets = [15744 - i*492 for i in range(1, 17)]
    raw = generate(positions, source, targets)
    require(raw[-1]["indices"] == json.loads(TARGET.read_text())["simplifier"]["indices"], "witness")
    exclusions = {}
    for i, (target, response) in enumerate(zip(targets, raw, strict=True), 1):
        try:
            faces = np.asarray(response["indices"]).reshape(-1, 3).tolist()
            require(len(faces) == target, "quota")
            require(audit(faces, positions) == rim, "boundary")
            levels[i] = set(map(canonical, faces))
        except ValueError as error:
            exclusions[i] = str(error)
    require(16 in levels, "invalid endpoint")
    print("levels", len(levels), "excluded", exclusions, "control", control["peak"],
          control["failedDisks"], flush=True)
    pairs, best, minimax = {}, {0: (0, 0, [0])}, {0: 0}
    for j in sorted(levels)[1:]:
        routes, bounds = [], []
        for i in range(j):
            if i not in levels:
                continue
            pair = analyze(levels[i], levels[j])
            pairs[f"{i}-{j}"] = pair
            bounds.append(max(minimax[i], pair["peak"]))
            if i in best and pair["eligible"]:
                stages, cost, path = best[i]
                routes.append((stages+1, cost+sum(pair["changed"]), path+[j]))
        if routes:
            best[j] = min(routes)
        minimax[j] = min(bounds)
        print(j, "from source", pairs[f"0-{j}"]["peak"], "minimax", minimax[j],
              "best", best.get(j), flush=True)
    save(RESULT, dict(levels=raw, exclusions=exclusions, pairs=pairs, control=control,
                      best=best, minimax=minimax), start)


if __name__ == "__main__":
    main()

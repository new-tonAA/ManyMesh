"""Pinned per-region replacement diagnostic at the certified cut's quotas."""
import argparse
from collections import Counter, defaultdict
import json
from math import log10
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter

import numpy as np
import psutil

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare_refinement_meshopt as cmp
from probe_refinement_support import require, sha256, PIXELS

OUT = cmp.FOLDER / "refinement-roots-20261221.json"
PROTOCOL = HERE / "REFINEMENT_ROOT_CONTROL_PROTOCOL_20261221.md"
LIMIT = cmp.FOLDER / "refinement-forest-limit-20261221.json"


def canonical(face):
    a, b, c = face
    return min((a, b, c), (b, c, a), (c, a, b))


def edges(tris):
    return Counter(edge for a, b, c in tris for edge in ((a, b), (b, c), (c, a)))


def boundary(tris):
    directed = edges(tris)
    return directed - Counter({(b, a): count for (a, b), count in directed.items()})


def valid(tris, original, pos, quota):
    info, border = cmp.topology(tris, pos)
    info["directedDifference"] = len(border ^ cmp.topology(original, pos)[1])
    info["valid"] = len(tris) == quota and not any(info[k] for k in (
        "duplicate", "degenerate", "orientation", "nonManifold", "directedDifference"))
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontier", action="store_true")
    args = parser.parse_args()
    output = cmp.FOLDER / "refinement-frontier-20261221.json" if args.frontier else OUT
    spec = HERE / "REFINEMENT_FRONTIER_PROTOCOL_20261221.md" if args.frontier else PROTOCOL
    start = perf_counter()
    require(not output.exists(), "create-only receipt")
    doc, rows, nodes, roots, children, paths, hits, _, hashes, bounds, pos, faces = cmp.sh.s.load_case()
    whole = json.loads(cmp.OUT.read_text())
    limit = json.loads(LIMIT.read_text())
    require(whole["inputs"] == hashes and limit["control"] == sha256(cmp.OUT), "inputs")
    joint = json.loads(cmp.BUDGET.read_text())["arms"]["joint"]["cut"]
    if args.frontier:
        roots = joint
    root_of = {}
    for n in set(joint).union(doc["leaves"]):
        matches = [r for r in roots if r in paths[n] or r == n]
        require(len(matches) == 1, "ambiguous region")
        root_of[n] = matches[0]
    tris = {n: np.array(node["indices"]).reshape(-1, 3).tolist() for n, node in nodes.items()}
    changed = [n for n, group in children.items() if group and
               boundary(tris[n]) != boundary([f for c in group for f in tris[c]])]
    owner = {canonical(f): root_of[n] for n in doc["leaves"] for f in tris[n]}
    require(len(owner) == len(faces) == sum(len(tris[n]) for n in doc["leaves"]) and
            Counter(map(canonical, faces)) == Counter(owner.keys()), "leaf mapping")
    sources = defaultdict(list)
    for f in faces:
        sources[owner[canonical(f)]].append(f)
    occurrences = Counter(tuple(sorted(e)) for src in sources.values() for e in boundary(src))
    seams = {e for e, k in occurrences.items() if k == 2}
    witness = np.array(whole["simplifier"]["indices"]).reshape(-1, 3).tolist()
    missing = seams - {tuple(sorted(e)) for e in edges(witness)}
    requests, mapping = [], {}
    for root in roots:
        quota = sum(rows[n]["tri"] for n in joint if root_of[n] == root)
        ids, inverse = np.unique(np.asarray(sources[root]).ravel(), return_inverse=True)
        mapping[root] = ids
        requests.append(dict(positions=np.asarray(pos)[ids].ravel().tolist(),
                             indices=inverse.ravel().tolist(), targetTriangles=quota))
    helper = HERE / "meshopt_v13_position_batch.mjs"
    module = cmp.FOLDER / "research-baselines/meshoptimizer-v1.3/js/meshopt_simplifier.js"
    require(sha256(helper) == whole["helper"] and sha256(module) == whole["module"], "upstream")
    with tempfile.TemporaryDirectory(dir=cmp.FOLDER) as folder:
        inp, out = Path(folder)/"in.json", Path(folder)/"out.json"
        inp.write_text(json.dumps(requests))
        before = perf_counter()
        subprocess.run(["node", helper, module, inp, out], check=True, timeout=120)
        elapsed = perf_counter()-before
        responses = json.loads(out.read_text())
    report = dict(script=sha256(Path(__file__)), protocol=sha256(spec), limit=sha256(LIMIT),
                  budget=sha256(cmp.BUDGET), helper=sha256(helper), module=sha256(module),
                  inputs=hashes, changedBoundaries=changed, seamEdges=len(seams), missing=sorted(missing),
                  roots={}, nodeSeconds=elapsed, metricsSource=sha256(Path(cmp.__file__)))
    assembled = []
    for r, request, answer in zip(roots, requests, responses, strict=True):
        idx = mapping[r][answer["indices"]].reshape(-1, 3).tolist()
        stats = valid(idx, sources[r], pos, request["targetTriangles"])
        report["roots"][r] = dict(source=len(sources[r]), quota=request["targetTriangles"],
                                  indices=idx, topology=stats)
        assembled.extend(idx)
        if not stats["valid"]:
            print(r, len(sources[r]), request["targetTriangles"], stats)
    global_stats = valid(assembled, faces, pos, 7872)
    report["topology"] = global_stats
    print("seams, missing, changed", len(seams), len(missing), len(changed), global_stats)
    if global_stats["valid"] and all(r["topology"]["valid"] for r in report["roots"].values()):
        report["surface"] = cmp.surface_metrics((pos, faces), (pos, assembled), 20000, 20261221)
        views = []
        for box in bounds:
            ref, image = [cmp.measure(pos, box, t) for t in (faces, assembled)]
            a, b = ref.mean(2), image.mean(2)
            loss = int(np.sum((ref.sum(2)-image.sum(2))**2))
            views.append(dict(sse=loss, psnr=10*log10(1020**2*PIXELS/loss),
                              ssim=cmp.structural_similarity(a, b, data_range=255.),
                              grayFlip=cmp.gray_flip(a, b, 67.),
                              xor=int(np.count_nonzero((ref > 0) != (image > 0)))))
            pos = [(y, z, x) for x, y, z in pos]
        total = sum(v["sse"] for v in views)
        report.update(views=views, total=total, psnr=10*log10(1020**2*PIXELS*3/total),
                      belowMinimum=total < limit["lower"])
        print(total, report["psnr"], report["belowMinimum"])
    report.update(seconds=perf_counter()-start, peakBytes=psutil.Process().memory_info().peak_wset)
    with output.open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()

"""Score the frozen exact-count intermediate cuts on the exposed Monkey asset."""
from collections import defaultdict
import json
from math import log10
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pack_endpoint_refinement as pack
import compare_refinement_meshopt as cmp
from probe_refinement_shade import EMPTY, raster
from probe_refinement_support import require, sha256, PIXELS

base = pack.base
RESULT = base.OUT / "endpoint-quality-20261221.json"
SUPPORT = base.OUT / "refinement-support-20261221.json"


def camera(pos, index, boxes, oblique):
    if index < 3:
        points = np.roll(pos, -index, axis=1).tolist()
        box = boxes[index]
    else:
        row = oblique[index-3]
        view = np.array(row["signs"])/np.sqrt(3)
        right = np.cross([0, 0, 1], view)
        right /= np.linalg.norm(right)
        points = (pos @ np.stack([right, np.cross(view, right), view]).T).tolist()
        box = row["bounds"]
    x0, y0, x1, y1 = box
    proj = [((x-x0)*(48/(x1-x0)), (y1-y)*(48/(y1-y0))) for x, y, z in points]
    return points, proj, box


def render(tris, cache):
    front = {}
    for face in tris:
        for j, key in cache[face].items():
            front[j] = max(front.get(j, EMPTY), key)
    return front


def samples(front):
    gray = np.zeros(PIXELS*4, dtype=np.int64)
    for j, key in front.items():
        gray[j] = key[1]
    return gray.reshape(48, 48, 4)


def deltas(stage, fine, cache, ref):
    # The second entry is the best outside the winning patch, since
    # each patch contributes at most one key at a given sample.
    fixed = fine.difference(t for a, b in stage for t in a)
    current = [render(a, cache) for a, b in stage]
    columns = defaultdict(list)
    for i, patch in enumerate(current + [render(fixed, cache)]):
        for j, key in patch.items():
            columns[j].append((key, i))
    winners = {j: sorted(v, reverse=True)[:2] for j, v in columns.items()}
    values = samples({j: v[0][0] for j, v in winners.items()})
    residual = (values - ref).reshape(-1, 4).sum(1).tolist()
    costs = []
    for i, (_, b) in enumerate(stage):
        new = render(b, cache)
        shift = defaultdict(int)
        for j in current[i].keys() | new.keys():
            top = winners.get(j, [])
            old = top[0][0] if top else EMPTY
            rank = int(bool(top) and top[0][1] == i)
            outside = top[rank][0] if rank < len(top) else EMPTY
            shift[j//4] += max(new.get(j, EMPTY), outside)[1] - old[1]
        delta = sum(d*(d+2*residual[p]) for p, d in shift.items())
        if i == 0:
            direct = samples(render(fine.difference(stage[i][0]).union(b), cache))
            check = int(np.sum((direct-ref).sum(2)**2) - np.sum((values-ref).sum(2)**2))
            require(check == delta, "delta replay")
        costs.append(delta)
    return np.array(costs, dtype=np.int64)


def choose(stage, costs, target):
    # Exact 0-1 min cost at a given number of removed faces.
    infinity = 1 << 60
    best = np.full(target+1, infinity, dtype=np.int64)
    best[0] = 0
    take = np.zeros((len(stage), target+1), dtype=bool)
    for i, (a, b) in enumerate(stage):
        w = len(a)-len(b)
        require(w > 0, "nonpositive savings")
        if w > target:
            continue
        with_i = best[:-w]+costs[i]
        take[i, w:] = (best[:-w] != infinity) & (with_i < best[w:])
        best[w:] = np.where(take[i, w:], with_i, best[w:])
    if best[target] == infinity:
        return None
    selected = []
    for i in reversed(range(len(stage))):
        if take[i, target]:
            selected.append(i)
            target -= len(stage[i][0])-len(stage[i][1])
    require(target == 0, "knapsack replay")
    return selected


def psnr(loss, views):
    # An exact match has infinite PSNR. Keep the receipt valid JSON.
    return 10*log10(1020**2*PIXELS*views/loss) if loss else None


def metrics(ref, image):
    loss = int(np.sum((image-ref).sum(2)**2))
    a, b = ref.mean(2), image.mean(2)
    return dict(sse=loss, psnr=psnr(loss, 1),
                ssim=float(cmp.structural_similarity(a, b, data_range=255.)),
                grayFlip=float(cmp.gray_flip(a, b, 67.)),
                xor=int(np.count_nonzero((ref>0) != (image>0))))


def aggregate(views):
    loss = sum(row["sse"] for row in views)
    return dict(sse=loss, psnr=psnr(loss, len(views)),
                ssim=sum(row["ssim"] for row in views)/len(views),
                grayFlip=sum(row["grayFlip"] for row in views)/len(views),
                xor=sum(row["xor"] for row in views))


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    prior, pos, rim, levels = pack.fan.get_levels()
    packed = json.loads(pack.RESULT.read_text())
    require(packed["binary"] == sha256(pack.BINARY) and
            packed["script"] == sha256(Path(pack.__file__)), "stream identity")
    coarse, source, events, pred = pack.decode(pack.BINARY.read_bytes())
    require(source == levels[0] and coarse == levels[16], "stream ends")
    boxes = json.loads(SUPPORT.read_text())["bounds"]
    oblique = json.loads(cmp.DIAGONALS.read_text())["views"]
    tasks = {}
    path = packed["path"]
    for stage, (i, j) in enumerate(zip(path, path[1:])):
        if j-i <= 1:
            continue
        k = (i+j)//2
        group = [(a, b) for s, a, b in events if s == stage]
        tasks[k] = (i, group, np.zeros(len(group), dtype=np.int64))
    require(list(tasks) == [1, 3, 6, 9, 13], "budget grid")
    all_faces = sorted(set().union(*levels))
    fit = []
    for view in range(3):
        args = camera(pos, view, boxes, oblique)
        cache = {t: raster([t], *args) for t in all_faces}
        reference = samples(render(source, cache))
        fit.append((cache, reference))
        for i, group, costs in tasks.values():
            costs += deltas(group, levels[i], cache, reference)
    fitted = perf_counter()
    print("fit seconds", fitted-start, flush=True)
    cuts, results = {}, {}
    for k, (i, group, costs) in tasks.items():
        chosen = choose(group, costs, len(levels[i])-len(levels[k]))
        row = dict(target=len(levels[k]), chosen=chosen, costs=costs.tolist(), eligible=False)
        results[k] = row
        if chosen is None:
            continue
        mesh = levels[i].copy()
        for n in chosen:
            a, b = group[n]
            require(mesh.issuperset(a) and mesh.isdisjoint(b), "incompatible group")
            mesh.difference_update(a)
            mesh.update(b)
        require(len(mesh) == len(levels[k]) and base.audit(sorted(mesh), pos) == rim, "eligibility")
        row["eligible"] = True
        cuts[k] = {"mixed": sorted(mesh), "stock": sorted(levels[k])}
        for name, triangles in cuts[k].items():
            row[name] = dict(views=[], surface=cmp.surface_metrics(
                (pos, sorted(source)), (pos, triangles), 20000, 20261221))
    for view in range(11):
        if view < 3:
            cache, reference = fit[view]
        else:
            args = camera(pos, view, boxes, oblique)
            cache = {t: raster([t], *args) for t in all_faces}
            reference = samples(render(source, cache))
        for k, arms in cuts.items():
            for name, tris in arms.items():
                image = samples(render(tris, cache))
                results[k][name]["views"].append(metrics(reference, image))
    for k in cuts:
        row = results[k]
        mixed, stock = row["mixed"], row["stock"]
        for arm in (mixed, stock):
            arm["fit"] = aggregate(arm["views"][:3])
            arm["transfer"] = aggregate(arm["views"][3:])
        a, b = mixed["transfer"], stock["transfer"]
        wins = sum(x["sse"] < y["sse"] for x, y in zip(mixed["views"][3:], stock["views"][3:]))
        row["wins"] = wins
        row["pass"] = (100*a["sse"] <= 95*b["sse"] and wins >= 6 and a["ssim"] >= b["ssim"]
                       and a["grayFlip"] <= b["grayFlip"] and a["xor"] <= b["xor"]
                       and mixed["surface"]["chamfer_l1_mean"] <= stock["surface"]["chamfer_l1_mean"]
                       and mixed["surface"]["normal_consistency_absdot"] >=
                       stock["surface"]["normal_consistency_absdot"])
        print(k, row["target"], mixed["fit"]["sse"], stock["fit"]["sse"], a, b, wins, row["pass"])
    helpers = [pack.RESULT, pack.BINARY, pack.SPEC, Path(pack.__file__), SUPPORT, cmp.DIAGONALS,
               Path(cmp.sh.__file__), Path(cmp.__file__), base.HERE/"gray_flip.py",
               base.HERE/"cluster_decoder_surface_quality.py"]
    base.save(RESULT, dict(results=results, script=sha256(Path(__file__)), fitSeconds=fitted-start,
                           helpers={p.name: sha256(p) for p in helpers},
                           scipy=cmp.scipy.__version__, skimage=cmp.skimage.__version__), start)


if __name__ == "__main__":
    main()

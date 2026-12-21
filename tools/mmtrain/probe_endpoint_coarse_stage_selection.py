"""Probe in-view endpoint selection on pillow-repaired coarse Monkey stages."""
import collections
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_endpoint_refinement as pe
import score_endpoint_refinement as score
import screen_endpoint_geometric_selection as geo
from audit_endpoint_surface import Surface, directed
from probe_endpoint_second_asset import DIAGONALS, camera, subset_near, scale as sscale
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
RESULT = pe.OUT / "endpoint-coarse-stages-20261231.json"
STEP = 30
TARGETS = [7872 - STEP * i for i in range(132)]
WINDOWS = (7200, 6600, 6000, 5500, 4800, 4300)
A_WEIGHT = 5.0
B_WEIGHT = 0.5


def repair_pillow(triangles):
    groups = collections.defaultdict(list)
    for face in triangles:
        groups[tuple(sorted(face))].append(face)
    keys = {key for key, value in groups.items() if len(value) > 1}
    for key in keys:
        faces = groups[key]
        require(len(faces) == 2 and len(set(faces)) == 2, "pillow shape")
        require(pe.canonical(faces[0]) == pe.canonical((faces[1][0], faces[1][2], faces[1][1])),
                "pillow orientation")
    return [face for face in triangles if tuple(sorted(face)) not in keys], len(keys)


def norm(values):
    values = np.asarray(values, dtype=np.float64)
    peak = float(np.max(np.abs(values)))
    return values / peak if peak > 0.0 else values * 0.0


def all_subset_sums(savings):
    reachable = {0}
    for saving in savings:
        reachable |= {value + saving for value in reachable}
    return sorted(reachable)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    positions, source_ordered, rim = pe.prepare()
    pos = np.asarray(positions)
    source_set = set(map(pe.canonical, source_ordered))
    raw = pe.generate(positions, source_ordered, TARGETS)
    levels, repaired = {}, 0
    for i, (target, response) in enumerate(zip(TARGETS, raw, strict=True)):
        tri = [tuple(f) for f in np.asarray(response["indices"]).reshape(-1, 3).tolist()]
        keep, count = repair_pillow(tri)
        repaired += count
        require(len(keep) + 2 * count == target, "snapshot quota")
        require(pe.audit(keep, positions) == rim, "snapshot audit")
        levels[i] = set(map(pe.canonical, keep))
    print("repaired snapshots", len(levels), "pillows", repaired, flush=True)
    candidates = []
    for i in sorted(levels):
        for j in range(i + 1, min(i + 4, 132)):
            if j not in levels:
                continue
            parts = pe.components(levels[i], levels[j])[0]
            savings = [len(a) - len(b) for a, b in parts]
            if not savings or min(savings) <= 0:
                continue
            analysis = pe.analyze(levels[i], levels[j])
            reverse = {pe.canonical((x, z, y)) for x, y, z in levels[i]} & levels[j]
            if analysis["peak"] <= 128 and analysis["failedDisks"] == 0 and not reverse:
                candidates.append((i, j, len(levels[i]), len(levels[j]),
                                   max(max(len(a), len(b)) for a, b in parts), len(parts)))
    chosen_stages = []
    used = set()
    for wanted in WINDOWS:
        best = min((c for c in candidates if c[0] not in used),
                   key=lambda c: (abs((c[2] + c[3]) / 2 - wanted), c[0], c[1]))
        used.add(best[0])
        chosen_stages.append(best)
    print("chosen stages", chosen_stages, flush=True)
    tri_s, area_s, _ = geo.triangle_arrays(pos, sorted(source_set))
    edges = np.stack([tri_s[:, 1] - tri_s[:, 0], tri_s[:, 2] - tri_s[:, 1],
                      tri_s[:, 0] - tri_s[:, 2]], axis=1)
    h2 = float((area_s * (np.einsum("smk,smk->s", edges, edges) / 3.0)).sum() / area_s.sum())
    full = Surface(sorted(source_set), pos)

    def pair(mesh):
        cut = Surface(sorted(mesh), pos)
        forward = directed(full, cut)
        reverse = directed(cut, full)
        return ((forward["distance"] + reverse["distance"]) / 2.0,
                (forward["normal"] + reverse["normal"]) / 2.0)

    def find_stock(target):
        for extra in (0, 2, 4):
            response = pe.generate(positions, source_ordered, [target + extra])[0]
            tri = [tuple(f) for f in np.asarray(response["indices"]).reshape(-1, 3).tolist()]
            keep, pillows = repair_pillow(tri)
            if len(keep) != target:
                continue
            try:
                require(pe.audit(keep, positions) == rim, "audit")
            except Exception:
                continue
            return keep, extra, pillows
        return None

    totals = {cfg: dict(cells=0, strictSSE=0, sse95=0, ssim=0, flip=0, xor=0,
                        distance=0, normal=0, allChecks=0) for cfg in ("linear", "relative")}
    rows = []
    for (i, j, fine_faces, coarse_faces, max_side, operations) in chosen_stages:
        fine, coarse = levels[i], levels[j]
        parts, _ = pe.components(fine, coarse)
        group = sorted(((sorted(a), sorted(b)) for a, b in parts),
                       key=lambda part: (part[0][0], len(part[0]), len(part[1])))
        savings = [len(a) - len(b) for a, b in group]
        total = sum(savings)
        sums = all_subset_sums(savings)
        selected = None
        for s in sorted(sums, key=lambda value: (abs(value - total / 2.0), value)):
            target = fine_faces - s
            stock = find_stock(target)
            if stock is not None:
                keep, extra, pillows = stock
                selected = (s, target, set(map(pe.canonical, keep)), extra, pillows)
                break
        require(selected is not None, "no valid stock target")
        saving, target, stock_set, stock_extra, stock_pillow = selected
        stock_distance, stock_normal = pair(stock_set)
        d_raw, n_raw = [], []
        for a, b in group:
            costs = geo.operation_costs(pos, a, b, h2)
            d_raw.append(costs["D"])
            n_raw.append(costs["N"])
        D, N = np.asarray(d_raw, float), np.asarray(n_raw, float)
        d_min = D[score.choose(group, sscale(D), saving)].sum()
        n_min = N[score.choose(group, sscale(N), saving)].sum()
        need = fine | {f for _, b in group for f in b} | source_set | stock_set
        row = dict(fine=i, coarse=j, fineFaces=fine_faces, coarseFaces=coarse_faces,
                   operations=operations, maxSide=max_side, saving=saving, targetFaces=target,
                   stockExtraFaces=stock_extra, stockPillowRemoved=stock_pillow,
                   stockDistance=stock_distance, stockNormal=stock_normal,
                   configs={})
        for signs in DIAGONALS:
            xyz, proj, box = camera(pos, signs)
            cache = {t: score.raster([t], xyz, proj, box) for t in need}
            reference = score.samples(score.render(source_set, cache))
            lin = score.deltas(group, fine, cache, reference)
            stock_image = score.metrics(reference, score.samples(score.render(stock_set, cache)))
            for cfg in ("linear", "relative"):
                if cfg == "linear":
                    cost = lin.astype(float)
                else:
                    cost = norm(lin) + A_WEIGHT * (D / d_min) + B_WEIGHT * (N / n_min)
                chosen = score.choose(group, sscale(cost), saving)
                mesh = fine.copy()
                for n in chosen:
                    a, b = group[n]
                    require(mesh.issuperset(a) and mesh.isdisjoint(b), "patch")
                    mesh.difference_update(a)
                    mesh.update(b)
                require(len(mesh) == target and pe.audit(sorted(mesh), positions) == rim,
                        "mixed eligibility")
                image = score.metrics(reference, score.samples(score.render(mesh, cache)))
                distance, normal = pair(mesh)
                checks = dict(
                    strictSSE=bool(image["sse"] < stock_image["sse"]),
                    sse95=bool(100 * image["sse"] <= 95 * stock_image["sse"]),
                    ssim=bool(image["ssim"] >= stock_image["ssim"]),
                    flip=bool(image["grayFlip"] <= stock_image["grayFlip"]),
                    xor=bool(image["xor"] <= stock_image["xor"]),
                    distance=bool(distance <= stock_distance),
                    normal=bool(normal >= stock_normal))
                all_checks = all(checks[x] for x in ("strictSSE", "ssim", "flip", "xor",
                                                     "distance", "normal"))
                row_tot = totals[cfg]
                row_tot["cells"] += 1
                for ck in ("strictSSE", "sse95", "ssim", "flip", "xor", "distance", "normal"):
                    row_tot[ck] += int(checks[ck])
                row_tot["allChecks"] += int(all_checks)
                row["configs"].setdefault(cfg, []).append(dict(
                    signs=signs, checks=checks, allChecks=all_checks,
                    sseChangePercent=100.0 * image["sse"] / stock_image["sse"] - 100.0,
                    distance=distance, normal=normal))
        rows.append(row)
        print("stage", i, j, "target", target, "ops", operations,
              {cfg: (sum(v["checks"]["strictSSE"] for v in row["configs"][cfg]),
                     sum(v["checks"]["distance"] for v in row["configs"][cfg]),
                     sum(v["checks"]["normal"] for v in row["configs"][cfg]),
                     sum(v["allChecks"] for v in row["configs"][cfg])) for cfg in ("linear", "relative")},
              flush=True)
    report = dict(step=STEP, repairedPillows=repaired, chosenStages=chosen_stages, rows=rows,
                  totals=totals, script=sha256(Path(__file__)), python=sys.version,
                  numpy=np.__version__, psutil=psutil.__version__)
    report["seconds"] = perf_counter() - start
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("totals", totals, "seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

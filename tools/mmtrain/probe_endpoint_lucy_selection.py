"""Frozen static ico12 + N(0.01) selector on an independent Lucy stage path."""
import collections
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_refinement_meshopt as cmp
import probe_endpoint_refinement as pe
import score_endpoint_refinement as score
import screen_endpoint_geometric_selection as sgeo
from audit_endpoint_surface import Surface, directed
from probe_endpoint_second_asset import (DIAGONALS, ROOT, camera, read_obj, subset_near,
                                         scale as sscale)
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
RESULT = pe.OUT / "endpoint-lucy-20261222.json"
LUCY = ROOT / "third_party/models/lucy/lucy.obj"
PATH = (1, 3, 5, 8, 10, 12)
WEIGHT_N = 0.01


def repair_pillow(triangles):
    groups = collections.defaultdict(list)
    for face in triangles:
        groups[tuple(sorted(face))].append(face)
    keys = {key for key, value in groups.items() if len(value) > 1}
    for key in keys:
        faces = groups[key]
        require(len(faces) == 2 and len(set(faces)) == 2, "pillow shape")
    return [face for face in triangles if tuple(sorted(face)) not in keys]


def norm(values):
    values = np.asarray(values, dtype=np.float64)
    peak = float(np.max(np.abs(values)))
    return values / peak if peak > 0.0 else values * 0.0


def icosahedron():
    phi = (1.0 + 5.0 ** 0.5) / 2.0
    raw = []
    for a in (-1.0, 1.0):
        for b in (-1.0, 1.0):
            raw += [(0, a, phi), (0, a, -phi), (a, phi, 0), (a, -phi, 0),
                    (phi, 0, a), (-phi, 0, a)]
    return [np.asarray(v, float) / np.linalg.norm(v) for v in raw]


def camera_direction(pos, direction):
    right = np.cross([0.0, 0.0, 1.0], direction)
    if np.linalg.norm(right) < 1e-9:
        right = np.array([1.0, 0.0, 0.0])
    right /= np.linalg.norm(right)
    up = np.cross(direction, right)
    xyz = pos @ np.stack([right, up, direction]).T
    low, high = xyz.min(axis=0), xyz.max(axis=0)
    pad = 0.04 * max(high[0] - low[0], high[1] - low[1])
    x0, y0, x1, y1 = low[0] - pad, low[1] - pad, high[0] + pad, high[1] + pad
    proj = [((x - x0) * (48.0 / (x1 - x0)), (y1 - y) * (48.0 / (y1 - y0)))
            for x, y, _ in xyz.tolist()]
    return xyz.tolist(), proj, (x0, y0, x1, y1)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    pos, faces0 = read_obj(LUCY)
    posarr = np.asarray(pos)
    faces = len(faces0)
    rim = pe.audit(faces0, pos)
    step = (faces // 2) // 16
    step -= step % 2
    targets = [faces - step * i for i in range(1, 17)]
    raw = pe.generate(pos, faces0, targets)
    levels = {0: set(map(pe.canonical, faces0))}
    pillows = 0
    for i, (target, response) in enumerate(zip(targets, raw, strict=True), 1):
        tri = [tuple(f) for f in np.asarray(response["indices"]).reshape(-1, 3).tolist()]
        keep = repair_pillow(tri)
        require(len(tri) == target and (len(tri) - len(keep)) % 2 == 0, "quota")
        pillows += (len(tri) - len(keep)) // 2
        require(pe.audit(keep, pos) == rim, "snapshot")
        levels[i] = set(map(pe.canonical, keep))

    def find_stock(target):
        for extra in (0, 2, 4):
            response = pe.generate(pos, faces0, [target + extra])[0]
            tri = [tuple(f) for f in np.asarray(response["indices"]).reshape(-1, 3).tolist()]
            keep = repair_pillow(tri)
            if len(keep) != target:
                continue
            try:
                require(pe.audit(keep, pos) == rim, "stock audit")
            except Exception:
                continue
            return keep, extra
        return None

    def merge_parts(parts):
        parts = [(sorted(x), sorted(y)) for x, y in parts]
        sav = [len(a) - len(b) for a, b in parts]
        verts = [set(v for f in a for v in f) for a, b in parts]
        cent = [posarr[sorted(v)].mean(0) if v else posarr[0] for v in verts]
        free = {i for i, s in enumerate(sav) if s > 0}
        groups = {i: [i] for i in free}
        for i in sorted(set(range(len(parts))) - free, key=lambda j: (sav[j], j)):
            opts = [(-len(verts[i] & verts[j]), float(np.sum((cent[i] - cent[j]) ** 2)), j)
                    for j in free
                    if sav[j] + sav[i] > 0
                    and len(parts[j][0]) + len(parts[i][0]) <= 128
                    and len(parts[j][1]) + len(parts[i][1]) <= 128]
            require(opts, "merge")
            j = min(opts)[2]
            groups[j].append(i)
            free.remove(j)
        return [(sorted(f for k in ids for f in parts[k][0]),
                 sorted(f for k in ids for f in parts[k][1])) for _, ids in sorted(groups.items())]

    tri_s, area_s, _ = sgeo.triangle_arrays(posarr, sorted(levels[0]))
    edges = np.stack([tri_s[:, 1] - tri_s[:, 0], tri_s[:, 2] - tri_s[:, 1],
                      tri_s[:, 0] - tri_s[:, 2]], axis=1)
    h2 = float((area_s * (np.einsum("smk,smk->s", edges, edges) / 3.0)).sum() /
               area_s.sum())
    directions = icosahedron()
    full = Surface(sorted(levels[0]), pos)

    def pair(mesh):
        cut = Surface(sorted(mesh), pos)
        forward = directed(full, cut)
        reverse = directed(cut, full)
        return ((forward["distance"] + reverse["distance"]) / 2.0,
                (forward["normal"] + reverse["normal"]) / 2.0)

    totals = dict(cells=0, strictSSE=0, sse95=0, ssim=0, flip=0, xor=0, distance=0,
                  normal=0, allChecks=0)
    stages_out = {}
    for a, b in zip(PATH, PATH[1:]):
        parts, _ = pe.components(levels[a], levels[b])
        analysis = pe.analyze(levels[a], levels[b])
        savings_parts = [len(x) - len(y) for x, y in parts]
        reverse = {pe.canonical((x, z, y)) for x, y, z in levels[a]} & levels[b]
        if analysis["failedDisks"] or reverse or analysis["peak"] > 128:
            stages_out[f"{a}-{b}"] = dict(eligible=False, peak=analysis["peak"],
                                          failedDisks=analysis["failedDisks"])
            print("stage", a, b, "ineligible", flush=True)
            continue
        group = merge_parts(parts)
        savings = [len(x) - len(y) for x, y in group]
        require(min(savings) > 0 and sum(savings) == len(levels[a]) - len(levels[b]),
                "merged savings")
        reachable = {0}
        for value in savings:
            reachable |= {s + value for s in reachable}
        selected = None
        for value in sorted(reachable, key=lambda s: (abs(s - sum(savings) / 2.0), s)):
            target = len(levels[a]) - value
            stock = find_stock(target)
            if stock is not None:
                selected = (value, target, stock)
                break
        require(selected is not None, "no valid stock target")
        saving, target, (stock_list, stock_extra) = selected
        stock_set = set(map(pe.canonical, stock_list))
        n_raw = [sgeo.operation_costs(posarr, x, y, h2)["N"] for x, y in group]
        N = np.asarray(n_raw, float)
        n_min = N[score.choose(group, sscale(N), saving)].sum()
        need = set(levels[a]) | {f for _, y in group for f in y} | levels[0] | stock_set
        lin_avg = np.zeros(len(group))
        for direction in directions:
            xyz, proj, box = camera_direction(posarr, direction)
            cache = {t: score.raster([t], xyz, proj, box) for t in need}
            reference = score.samples(score.render(levels[0], cache))
            lin_avg += score.deltas(group, levels[a], cache, reference).astype(float)
        chosen = score.choose(group, sscale(norm(lin_avg) + WEIGHT_N * (N / n_min)), saving)
        mesh = levels[a].copy()
        for n in chosen:
            left, right = group[n]
            require(mesh.issuperset(left) and mesh.isdisjoint(right), "patch")
            mesh.difference_update(left)
            mesh.update(right)
        require(len(mesh) == target and pe.audit(sorted(mesh), pos) == rim, "eligibility")
        stock_distance, stock_normal = pair(stock_set)
        stock_surface = cmp.surface_metrics((posarr, sorted(levels[0])),
                                            (posarr, sorted(stock_set)), 20000, 20261221)
        row = dict(eligible=True, fineFaces=len(levels[a]), coarseFaces=len(levels[b]),
                   operations=len(group), saving=saving, targetFaces=target,
                   stockExtraFaces=stock_extra, cells=0, strictSSE=0, sse95=0, ssim=0,
                   flip=0, xor=0, distance=0, normal=0, allChecks=0)
        for signs in DIAGONALS:
            xyz, proj, box = camera(posarr, signs)
            cache = {t: score.raster([t], xyz, proj, box) for t in need}
            reference = score.samples(score.render(levels[0], cache))
            image = score.metrics(reference, score.samples(score.render(mesh, cache)))
            stock_image = score.metrics(reference,
                                        score.samples(score.render(stock_set, cache)))
            distance, normal = pair(mesh)
            surface = cmp.surface_metrics((posarr, sorted(levels[0])), (posarr, sorted(mesh)),
                                          20000, 20261221)
            checks = dict(
                strictSSE=bool(image["sse"] < stock_image["sse"]),
                sse95=bool(100 * image["sse"] <= 95 * stock_image["sse"]),
                ssim=bool(image["ssim"] >= stock_image["ssim"]),
                flip=bool(image["grayFlip"] <= stock_image["grayFlip"]),
                xor=bool(image["xor"] <= stock_image["xor"]),
                distance=bool(distance <= stock_distance and
                              surface["chamfer_l1_mean"] <= stock_surface["chamfer_l1_mean"]),
                normal=bool(normal >= stock_normal and
                            surface["normal_consistency_absdot"] >=
                            stock_surface["normal_consistency_absdot"]))
            all_checks = all(checks[x] for x in ("strictSSE", "ssim", "flip", "xor",
                                                 "distance", "normal"))
            row["cells"] += 1
            for ck in ("strictSSE", "sse95", "ssim", "flip", "xor", "distance", "normal"):
                row[ck] += int(checks[ck])
                totals[ck] += int(checks[ck])
            row["allChecks"] += int(all_checks)
            totals["allChecks"] += int(all_checks)
            totals["cells"] += 1
        stages_out[f"{a}-{b}"] = row
        print("stage", a, b, row, flush=True)
    report = dict(asset=str(LUCY.relative_to(ROOT)), weightN=WEIGHT_N, path=PATH,
                  pillows=pillows, stages=stages_out, totals=totals,
                  script=sha256(Path(__file__)), python=sys.version,
                  numpy=np.__version__, psutil=psutil.__version__)
    report["seconds"] = perf_counter() - start
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("totals", totals, "seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

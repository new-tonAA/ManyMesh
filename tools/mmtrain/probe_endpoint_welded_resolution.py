"""Protocol gate at higher raster resolution on a welded PolyHaven asset."""
import json
import sys
from math import hypot
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_refinement_meshopt as cmp
import probe_endpoint_refinement as pe
import score_endpoint_refinement as score
import screen_endpoint_geometric_selection as sgeo
from audit_endpoint_surface import Surface, directed
from cut_visibility_dp_actual_graph import SAMPLES, orient2, triangle_mask
from probe_endpoint_fans import valid_group
from probe_endpoint_second_asset import (DIAGONALS, ROOT, scale as sscale)
from probe_endpoint_welded_asset_selection import (PATH, POOL, icosahedron, load_welded,
                                                   merge_parts, norm, repair_pillow)
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
WEIGHT_N = 0.01
EMPTY = (float("-inf"), 0)


def camera_res(pos, signs, res):
    direction = np.asarray(signs, dtype=np.float64) / np.sqrt(3.0)
    right = np.cross([0.0, 0.0, 1.0], direction)
    right /= np.linalg.norm(right)
    up = np.cross(direction, right)
    xyz = pos @ np.stack([right, up, direction]).T
    low, high = xyz.min(axis=0), xyz.max(axis=0)
    pad = 0.04 * max(high[0] - low[0], high[1] - low[1])
    x0, y0, x1, y1 = low[0] - pad, low[1] - pad, high[0] + pad, high[1] + pad
    proj = [((x - x0) * (res / (x1 - x0)), (y1 - y) * (res / (y1 - y0)))
            for x, y, _ in xyz.tolist()]
    return xyz.tolist(), proj, (x0, y0, x1, y1)


def camera_direction_res(pos, direction, res):
    direction = np.asarray(direction, dtype=np.float64)
    direction = direction / np.linalg.norm(direction)
    right = np.cross([0.0, 0.0, 1.0], direction)
    if np.linalg.norm(right) < 1e-9:
        right = np.array([1.0, 0.0, 0.0])
    right /= np.linalg.norm(right)
    up = np.cross(direction, right)
    xyz = pos @ np.stack([right, up, direction]).T
    low, high = xyz.min(axis=0), xyz.max(axis=0)
    pad = 0.04 * max(high[0] - low[0], high[1] - low[1])
    x0, y0, x1, y1 = low[0] - pad, low[1] - pad, high[0] + pad, high[1] + pad
    proj = [((x - x0) * (res / (x1 - x0)), (y1 - y) * (res / (y1 - y0)))
            for x, y, _ in xyz.tolist()]
    return xyz.tolist(), proj, (x0, y0, x1, y1)


def raster_res(faces, positions, proj, bounds, res):
    hits = {}
    for tri in faces:
        masks = triangle_mask(tri, positions, res, res, bounds)
        if not masks:
            continue
        a, b, c = (positions[i] for i in tri)
        x, y, z = (b[j] - a[j] for j in range(3))
        u, v, w = (c[j] - a[j] for j in range(3))
        nx, ny, nz = y * w - z * v, z * u - x * w, x * v - y * u
        color = round(32 + 223 * abs(nz) / hypot(nx, ny, nz))
        pa, pb, pc = (proj[i] for i in tri)
        area = orient2(pa, pb, *pc)
        for p, mask in masks.items():
            py, px = divmod(p, res)
            for bit, (dx, dy) in enumerate(SAMPLES):
                if mask & (1 << bit):
                    point = (px + dx, py + dy)
                    depth = a[2] + (z * orient2(pc, pa, *point) +
                                    w * orient2(pa, pb, *point)) / area
                    slot = 4 * p + bit
                    hits[slot] = max(hits.get(slot, EMPTY), (depth, color))
    return hits


def samples_res(front, res):
    gray = np.zeros(res * res * 4, dtype=np.int64)
    for j, key in front.items():
        gray[j] = key[1]
    return gray.reshape(res, res, 4)


def metrics_res(ref, image):
    loss = int(np.sum((image - ref).sum(2) ** 2))
    a, b = ref.mean(2), image.mean(2)
    return dict(sse=loss,
                ssim=float(cmp.structural_similarity(a, b, data_range=255.)),
                grayFlip=float(cmp.gray_flip(a, b, 67.)),
                xor=int(np.count_nonzero((ref > 0) != (image > 0))))


def main():
    start = perf_counter()
    name = sys.argv[1] if len(sys.argv) > 1 else "croissant"
    res = int(sys.argv[2]) if len(sys.argv) > 2 else 96
    result = pe.OUT / f"endpoint-welded-resolution-{name}-r{res}-20261222.json"
    require(not result.exists(), "create-only receipt")
    score.samples = lambda front: samples_res(front, res)
    score.raster = lambda faces, xyz, proj, box: raster_res(faces, xyz, proj, box, res)

    pos, faces0 = load_welded(POOL / name / "geometry.obj")
    posarr = pos
    faces = len(faces0)
    rim = pe.audit(faces0, pos)
    step = (faces // 2) // 16
    step -= step % 2
    targets = [faces - step * i for i in range(1, 17)]
    raw = pe.generate(pos, faces0, targets)
    levels = {0: set(map(pe.canonical, faces0))}
    snapshot_failed = []
    for i, (target, response) in enumerate(zip(targets, raw, strict=True), 1):
        tri = [tuple(f) for f in np.asarray(response["indices"]).reshape(-1, 3).tolist()]
        keep = repair_pillow(tri)
        try:
            require(len(tri) == target and pe.audit(keep, pos) == rim, "snapshot")
            levels[i] = set(map(pe.canonical, keep))
        except Exception as error:
            snapshot_failed.append([i, str(error)[:50]])
    tri_s, area_s, _ = sgeo.triangle_arrays(posarr, sorted(levels[0]))
    edges = np.stack([tri_s[:, 1] - tri_s[:, 0], tri_s[:, 2] - tri_s[:, 1],
                      tri_s[:, 0] - tri_s[:, 2]], axis=1)
    h2 = float((area_s * (np.einsum("smk,smk->s", edges, edges) / 3.0)).sum() /
               area_s.sum())
    directions = icosahedron()
    source_set = levels[0]
    full = Surface(sorted(source_set), pos)

    def pair(mesh):
        cut = Surface(sorted(mesh), pos)
        forward = directed(full, cut)
        reverse = directed(cut, full)
        return ((forward["distance"] + reverse["distance"]) / 2.0,
                (forward["normal"] + reverse["normal"]) / 2.0)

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
            return keep
        return None

    stages = {}
    for a, b in zip(PATH, PATH[1:]):
        key = f"{a}-{b}"
        if a not in levels or b not in levels:
            stages[key] = dict(eligible=False, reason="snapshot")
            continue
        parts, _ = pe.components(levels[a], levels[b])
        analysis = pe.analyze(levels[a], levels[b])
        reverse = {pe.canonical((x, z, y)) for x, y, z in levels[a]} & levels[b]
        sector_failed = sum(not valid_group(x, y) for x, y in parts)
        if sector_failed or reverse or analysis["peak"] > 128:
            stages[key] = dict(eligible=False, sectorFailed=sector_failed,
                               peak=analysis["peak"])
            continue
        savings_raw = [len(x) - len(y) for x, y in parts]
        group = ([(sorted(x), sorted(y)) for x, y in parts] if savings_raw and
                 min(savings_raw) > 0 else merge_parts(posarr, parts))
        if group is None:
            stages[key] = dict(eligible=False, reason="merge")
            continue
        group = sorted(group, key=lambda part: (part[0][0], len(part[0]), len(part[1])))
        savings = [len(x) - len(y) for x, y in group]
        reachable = {0}
        for value in savings:
            reachable |= {s + value for s in reachable}
        chosen_target = None
        for value in sorted(reachable, key=lambda s: (abs(s - sum(savings) / 2.0), s)):
            target = len(levels[a]) - value
            if target % 2:
                continue
            stock = find_stock(target)
            if stock is not None:
                chosen_target = (value, target, stock)
                break
        if chosen_target is None:
            stages[key] = dict(eligible=False, reason="stock")
            continue
        saving, target, stock_list = chosen_target
        stock_set = set(map(pe.canonical, stock_list))
        N = np.asarray([sgeo.operation_costs(posarr, x, y, h2)["N"] for x, y in group], float)
        n_min = N[score.choose(group, sscale(N), saving)].sum()
        need = set(levels[a]) | {f for _, y in group for f in y} | source_set | stock_set
        lin_avg = np.zeros(len(group))
        for direction in directions:
            xyz, proj, box = camera_direction_res(posarr, direction, res)
            cache = {t: score.raster([t], xyz, proj, box) for t in need}
            reference = score.samples(score.render(source_set, cache))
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
        stock_surface = cmp.surface_metrics((posarr, sorted(source_set)),
                                            (posarr, sorted(stock_set)), 20000, 20261221)
        mesh_distance, mesh_normal = pair(mesh)
        mesh_surface = cmp.surface_metrics((posarr, sorted(source_set)), (posarr, sorted(mesh)),
                                           20000, 20261221)
        views = []
        for signs in DIAGONALS:
            xyz, proj, box = camera_res(posarr, signs, res)
            cache = {t: score.raster([t], xyz, proj, box) for t in need}
            reference = score.samples(score.render(source_set, cache))
            image = metrics_res(reference, score.samples(score.render(mesh, cache)))
            stock_image = metrics_res(reference,
                                      score.samples(score.render(stock_set, cache)))
            views.append(dict(sse=image["sse"], stockSSE=stock_image["sse"],
                              ssim=image["ssim"], stockSSIM=stock_image["ssim"],
                              flip=image["grayFlip"], stockFlip=stock_image["grayFlip"],
                              xor=image["xor"], stockXor=stock_image["xor"]))
        stages[key] = dict(
            eligible=True, targetFaces=target, operations=len(group), views=views,
            continuous=dict(distance=mesh_distance, stockDistance=stock_distance,
                            normal=mesh_normal, stockNormal=stock_normal),
            sampled=dict(distance=mesh_surface["chamfer_l1_mean"],
                         stockDistance=stock_surface["chamfer_l1_mean"],
                         normal=mesh_surface["normal_consistency_absdot"],
                         stockNormal=stock_surface["normal_consistency_absdot"]))
        V = views
        st_sum = sum(v["stockSSE"] for v in V)
        mix_sum = sum(v["sse"] for v in V)
        wins = sum(1 for v in V if v["sse"] < v["stockSSE"])
        pooled = None if st_sum == 0 else 100.0 * mix_sum / st_sum - 100.0
        print(name, key, "res", res, "target", target, "wins", wins, "pooled",
              None if pooled is None else round(pooled, 1), flush=True)
    report = dict(asset=name, sourceFaces=faces, step=step, resolution=res,
                  snapshotFailed=snapshot_failed, stages=stages,
                  script=sha256(Path(__file__)), python=sys.version, numpy=np.__version__,
                  seconds=perf_counter() - start)
    with result.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

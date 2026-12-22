"""Scan relative normal-penalty weights for the frozen static rule on welded assets."""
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
from probe_endpoint_second_asset import (DIAGONALS, ROOT, camera, subset_near,
                                         scale as sscale)
from probe_endpoint_welded_asset_selection import (PATH, POOL, camera_direction,
                                                   icosahedron, load_welded, merge_parts,
                                                   norm, repair_pillow)
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
WEIGHTS = (0.01, 0.03, 0.1, 0.3)


def main():
    start = perf_counter()
    names = sys.argv[1:] or ["croissant"]
    tag = "_".join(names)
    result = pe.OUT / f"endpoint-welded-weights-{tag}-20261222.json"
    require(not result.exists(), "create-only receipt")
    directions = icosahedron()
    overall = {f"{w:g}": dict(cells=0, strictSSE=0, sse95=0, ssim=0, flip=0, xor=0,
                              distance=0, normal=0, allChecks=0) for w in WEIGHTS}
    assets_out = {}
    for name in names:
        asset_start = perf_counter()
        pos, faces0 = load_welded(POOL / name / "geometry.obj")
        posarr = pos
        faces = len(faces0)
        rim = pe.audit(faces0, pos)
        step = (faces // 2) // 16
        step -= step % 2
        targets = [faces - step * i for i in range(1, 17)]
        raw = pe.generate(pos, faces0, targets)
        levels = {0: set(map(pe.canonical, faces0))}
        for i, (target, response) in enumerate(zip(targets, raw, strict=True), 1):
            tri = [tuple(f) for f in np.asarray(response["indices"]).reshape(-1, 3).tolist()]
            keep = repair_pillow(tri)
            require(len(tri) == target and pe.audit(keep, pos) == rim, "snapshot")
            levels[i] = set(map(pe.canonical, keep))
        tri_s, area_s, _ = sgeo.triangle_arrays(posarr, sorted(levels[0]))
        edges = np.stack([tri_s[:, 1] - tri_s[:, 0], tri_s[:, 2] - tri_s[:, 1],
                          tri_s[:, 0] - tri_s[:, 2]], axis=1)
        h2 = float((area_s * (np.einsum("smk,smk->s", edges, edges) / 3.0)).sum() /
                   area_s.sum())
        full = Surface(sorted(levels[0]), pos)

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

        asset_out = dict(stages={})
        for a, b in zip(PATH, PATH[1:]):
            key = f"{a}-{b}"
            if a not in levels or b not in levels:
                continue
            parts, _ = pe.components(levels[a], levels[b])
            analysis = pe.analyze(levels[a], levels[b])
            reverse = {pe.canonical((x, z, y)) for x, y, z in levels[a]} & levels[b]
            if analysis["failedDisks"] or reverse or analysis["peak"] > 128:
                continue
            savings_raw = [len(x) - len(y) for x, y in parts]
            if savings_raw and min(savings_raw) > 0:
                group = [(sorted(x), sorted(y)) for x, y in parts]
            else:
                group = merge_parts(posarr, parts)
            if group is None:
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
                continue
            saving, target, stock_list = chosen_target
            stock_set = set(map(pe.canonical, stock_list))
            N = np.asarray([sgeo.operation_costs(posarr, x, y, h2)["N"] for x, y in group], float)
            n_min = N[score.choose(group, sscale(N), saving)].sum()
            need = set(levels[a]) | {f for _, y in group for f in y} | levels[0] | stock_set
            lin_avg = np.zeros(len(group))
            for direction in directions:
                xyz, proj, box = camera_direction(posarr, direction)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(levels[0], cache))
                lin_avg += score.deltas(group, levels[a], cache, reference).astype(float)
            base_cost = norm(lin_avg)
            stock_distance, stock_normal = pair(stock_set)
            stock_surface = cmp.surface_metrics((posarr, sorted(levels[0])),
                                                (posarr, sorted(stock_set)), 20000, 20261221)
            view_cache = []
            for signs in DIAGONALS:
                xyz, proj, box = camera(posarr, signs)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(levels[0], cache))
                stock_image = score.metrics(reference,
                                            score.samples(score.render(stock_set, cache)))
                view_cache.append((cache, reference, stock_image))
            stage_row = {}
            for weight in WEIGHTS:
                chosen = score.choose(group, sscale(base_cost + weight * (N / n_min)), saving)
                mesh = levels[a].copy()
                for n in chosen:
                    left, right = group[n]
                    mesh.difference_update(left)
                    mesh.update(right)
                require(len(mesh) == target and pe.audit(sorted(mesh), pos) == rim,
                        "eligibility")
                distance, normal = pair(mesh)
                surface = cmp.surface_metrics((posarr, sorted(levels[0])), (posarr, sorted(mesh)),
                                              20000, 20261221)
                row = dict(cells=0, strictSSE=0, sse95=0, ssim=0, flip=0, xor=0,
                           distance=0, normal=0, allChecks=0)
                for cache, reference, stock_image in view_cache:
                    image = score.metrics(reference, score.samples(score.render(mesh, cache)))
                    checks = dict(
                        strictSSE=bool(image["sse"] < stock_image["sse"]),
                        sse95=bool(100 * image["sse"] <= 95 * stock_image["sse"]),
                        ssim=bool(image["ssim"] >= stock_image["ssim"]),
                        flip=bool(image["grayFlip"] <= stock_image["grayFlip"]),
                        xor=bool(image["xor"] <= stock_image["xor"]),
                        distance=bool(distance <= stock_distance and
                                      surface["chamfer_l1_mean"] <=
                                      stock_surface["chamfer_l1_mean"]),
                        normal=bool(normal >= stock_normal and
                                    surface["normal_consistency_absdot"] >=
                                    stock_surface["normal_consistency_absdot"]))
                    all_checks = all(checks[x] for x in ("strictSSE", "ssim", "flip", "xor",
                                                         "distance", "normal"))
                    row["cells"] += 1
                    for ck in ("strictSSE", "sse95", "ssim", "flip", "xor", "distance", "normal"):
                        row[ck] += int(checks[ck])
                        overall[f"{weight:g}"][ck] += int(checks[ck])
                    row["allChecks"] += int(all_checks)
                    overall[f"{weight:g}"]["allChecks"] += int(all_checks)
                    overall[f"{weight:g}"]["cells"] += 1
                stage_row[f"{weight:g}"] = row
            asset_out["stages"][key] = dict(targetFaces=target, operations=len(group),
                                            weights=stage_row)
            print(name, key, {w: stage_row[w]["allChecks"] for w in stage_row}, flush=True)
        asset_out["seconds"] = perf_counter() - asset_start
        assets_out[name] = asset_out
    report = dict(weights=WEIGHTS, overall=overall, assets=assets_out,
                  script=sha256(Path(__file__)), python=sys.version,
                  numpy=np.__version__, psutil=psutil.__version__,
                  seconds=perf_counter() - start)
    with result.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("overall", {w: {k: v for k, v in overall[w].items() if k in ("cells", "strictSSE", "distance", "normal", "allChecks")} for w in overall}, "seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

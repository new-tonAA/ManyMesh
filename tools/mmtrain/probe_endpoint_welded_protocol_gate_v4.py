"""Protocol-gate evaluation with separate sampled and continuous surface metrics."""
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
from probe_endpoint_fans import valid_group
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
WEIGHT_N = 0.01


def main():
    start = perf_counter()
    names = sys.argv[1:] or ["croissant", "sweet_potato", "carved_wooden_elephant"]
    tag = "_".join(names)
    result = pe.OUT / f"endpoint-welded-protocol-v4-{tag}-20261222.json"
    require(not result.exists(), "create-only receipt")
    directions = icosahedron()
    out_assets = {}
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
        snapshot_failed = []
        for i, (target, response) in enumerate(zip(targets, raw, strict=True), 1):
            tri = [tuple(f) for f in np.asarray(response["indices"]).reshape(-1, 3).tolist()]
            keep = repair_pillow(tri)
            try:
                require(len(tri) == target and pe.audit(keep, pos) == rim, "snapshot")
                levels[i] = set(map(pe.canonical, keep))
            except Exception as error:
                snapshot_failed.append([i, str(error)[:50]])
                print(name, "snapshot failed", i, str(error)[:50], flush=True)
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

        stages = {}
        for a, b in zip(PATH, PATH[1:]):
            key = f"{a}-{b}"
            if a not in levels or b not in levels:
                stages[key] = dict(eligible=False, reason="snapshot failed")
                continue
            parts, _ = pe.components(levels[a], levels[b])
            analysis = pe.analyze(levels[a], levels[b])
            reverse = {pe.canonical((x, z, y)) for x, y, z in levels[a]} & levels[b]
            sector_failed = sum(not valid_group(x, y) for x, y in parts)
            strict_failed = analysis["failedDisks"]
            if sector_failed or reverse or analysis["peak"] > 128:
                stages[key] = dict(eligible=False, peak=analysis["peak"],
                                   sectorFailed=sector_failed, strictFailed=strict_failed)
                continue
            savings_raw = [len(x) - len(y) for x, y in parts]
            if savings_raw and min(savings_raw) > 0:
                group = [(sorted(x), sorted(y)) for x, y in parts]
            else:
                positives = [(sorted(x), sorted(y)) for (x, y), s in zip(parts, savings_raw)
                             if s > 0]
                half = (len(levels[a]) - len(levels[b])) // 2
                reachable = {0}
                for left, right in positives:
                    value = len(left) - len(right)
                    reachable |= {s + value for s in reachable if s + value <= half}
                if (positives and (len(levels[a]) - len(levels[b])) % 2 == 0
                        and half in reachable
                        and all(valid_group(x, y) for x, y in positives)):
                    group = positives
                else:
                    group = merge_parts(posarr, parts)
                    if group is not None:
                        group = [(sorted(x), sorted(y)) for x, y in group]
                        if any(not valid_group(x, y) for x, y in group):
                            group = None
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
            try:
                require(len(mesh) == target and pe.audit(sorted(mesh), pos) == rim,
                        "eligibility")
            except Exception as error:
                stages[key] = dict(eligible=False, reason=f"chosen audit: {error}")
                print(name, key, "chosen audit failed", flush=True)
                continue
            stock_distance, stock_normal = pair(stock_set)
            stock_surface = cmp.surface_metrics((posarr, sorted(levels[0])),
                                                (posarr, sorted(stock_set)), 20000, 20261221)
            mesh_distance, mesh_normal = pair(mesh)
            mesh_surface = cmp.surface_metrics((posarr, sorted(levels[0])), (posarr, sorted(mesh)),
                                               20000, 20261221)
            views = []
            for signs in DIAGONALS:
                xyz, proj, box = camera(posarr, signs)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(levels[0], cache))
                image = score.metrics(reference, score.samples(score.render(mesh, cache)))
                stock_image = score.metrics(reference,
                                            score.samples(score.render(stock_set, cache)))
                views.append(dict(sse=image["sse"], stockSSE=stock_image["sse"],
                                  ssim=image["ssim"], stockSSIM=stock_image["ssim"],
                                  flip=image["grayFlip"], stockFlip=stock_image["grayFlip"],
                                  xor=image["xor"], stockXor=stock_image["xor"]))
            stages[key] = dict(
                eligible=True, sectorRescued=bool(strict_failed),
                strictFailed=strict_failed, targetFaces=target, operations=len(group), views=views,
                continuous=dict(distance=mesh_distance, stockDistance=stock_distance,
                                normal=mesh_normal, stockNormal=stock_normal),
                sampled=dict(distance=mesh_surface["chamfer_l1_mean"],
                             stockDistance=stock_surface["chamfer_l1_mean"],
                             normal=mesh_surface["normal_consistency_absdot"],
                             stockNormal=stock_surface["normal_consistency_absdot"]))
            print(name, key, "done", flush=True)
        out_assets[name] = dict(sourceFaces=faces, stages=stages,
                                snapshotFailed=snapshot_failed,
                                seconds=perf_counter() - asset_start)
    report = dict(weightN=WEIGHT_N, assets=out_assets, script=sha256(Path(__file__)),
                  python=sys.version, numpy=np.__version__, psutil=psutil.__version__,
                  seconds=perf_counter() - start)
    with result.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

"""Baseline-anchored directional error rebalancing for the static selector."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_refinement_meshopt as cmp
import probe_endpoint_refinement as pe
import score_endpoint_refinement as score
import screen_endpoint_geometric_selection as sgeo
from audit_endpoint_surface import Surface, directed
from probe_endpoint_fans import valid_group
from probe_endpoint_second_asset import (DIAGONALS, ROOT, camera, scale as sscale)
from probe_endpoint_welded_asset_selection import (PATH, POOL, camera_direction,
                                                   icosahedron, load_welded, merge_parts,
                                                   repair_pillow)
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
WEIGHT_N = 0.01
MARGIN = 0.95
ITERATIONS = 6


def main():
    start = perf_counter()
    names = sys.argv[1:] or ["croissant", "sweet_potato", "crowbar_01"]
    tag = "_".join(names)
    result = pe.OUT / f"endpoint-anchor-{tag}-20261222.json"
    require(not result.exists(), "create-only receipt")
    directions = icosahedron()
    out_assets = {}
    variants = ("mean", "anchor")
    overall = {v: dict(budgets=0, cells=0, wins=0, pooledPass=0, imgPass=0,
                       gateSampled=0, gateContinuous=0) for v in variants}
    for name in names:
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
        source_set = levels[0]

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
                stages[key] = dict(eligible=False)
                continue
            parts, _ = pe.components(levels[a], levels[b])
            analysis = pe.analyze(levels[a], levels[b])
            reverse = {pe.canonical((x, z, y)) for x, y, z in levels[a]} & levels[b]
            sector_failed = sum(not valid_group(x, y) for x, y in parts)
            if sector_failed or reverse or analysis["peak"] > 128:
                stages[key] = dict(eligible=False)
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
            npen = WEIGHT_N * (N / n_min)
            need = set(levels[a]) | {f for _, y in group for f in y} | source_set | stock_set
            L = np.zeros((len(directions), len(group)))
            fine_sse = np.zeros(len(directions))
            stock_sse = np.zeros(len(directions))
            for di, direction in enumerate(directions):
                xyz, proj, box = camera_direction(posarr, direction)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(source_set, cache))
                L[di] = score.deltas(group, levels[a], cache, reference).astype(float)
                fine_sse[di] = float(np.sum((score.samples(score.render(levels[a], cache)) -
                                             reference) ** 2))
                stock_sse[di] = float(np.sum((score.samples(score.render(stock_set, cache)) -
                                              reference) ** 2))
            mean_sum = L.sum(axis=0)
            scale = float(np.max(np.abs(mean_sum))) if np.max(np.abs(mean_sum)) > 0 else 1.0
            U = L / scale
            baseline_subset = score.choose(group, sscale(U.sum(axis=0) + npen), saving)
            denom = np.maximum(stock_sse, 1.0)
            Lrel = L / denom[:, None]
            fine_rel = fine_sse / denom
            subset = list(baseline_subset)
            weights = np.ones(len(directions)) / len(directions)
            history = []
            for iteration in range(ITERATIONS):
                selected_rel = fine_rel + Lrel[:, subset].sum(axis=1) if subset else fine_rel.copy()
                hinge = np.maximum(0.0, selected_rel - MARGIN)
                if hinge.sum() > 0:
                    weights = hinge / hinge.mean()
                else:
                    weights = np.ones(len(directions)) / len(directions)
                linear = weights @ Lrel
                peak = float(np.max(np.abs(linear))) if np.max(np.abs(linear)) > 0 else 1.0
                subset = score.choose(group, sscale(linear / peak + npen), saving)
                history.append(dict(iteration=iteration + 1,
                                    hingeSum=float(hinge.sum()),
                                    selected=int(len(subset))))
            anchor_subset = list(subset)
            stage_row = dict(eligible=True, targetFaces=target, operations=len(group),
                             history=history, variants={})
            stock_distance, stock_normal = pair(stock_set)
            stock_surface = cmp.surface_metrics((posarr, sorted(source_set)),
                                                (posarr, sorted(stock_set)), 20000, 20261221)
            view_cache = []
            for signs in DIAGONALS:
                xyz, proj, box = camera(posarr, signs)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(source_set, cache))
                stock_image = score.metrics(reference,
                                            score.samples(score.render(stock_set, cache)))
                view_cache.append((cache, reference, stock_image))
            for variant, chosen in (("mean", baseline_subset), ("anchor", anchor_subset)):
                mesh = levels[a].copy()
                for n in chosen:
                    left, right = group[n]
                    require(mesh.issuperset(left) and mesh.isdisjoint(right), "patch")
                    mesh.difference_update(left)
                    mesh.update(right)
                require(len(mesh) == target and pe.audit(sorted(mesh), pos) == rim,
                        "eligibility")
                mesh_distance, mesh_normal = pair(mesh)
                mesh_surface = cmp.surface_metrics((posarr, sorted(source_set)),
                                                   (posarr, sorted(mesh)), 20000, 20261221)
                views = []
                for cache, reference, stock_image in view_cache:
                    image = score.metrics(reference, score.samples(score.render(mesh, cache)))
                    views.append(dict(sse=image["sse"], stockSSE=stock_image["sse"],
                                      ssim=image["ssim"], stockSSIM=stock_image["ssim"],
                                      flip=image["grayFlip"], stockFlip=stock_image["grayFlip"],
                                      xor=image["xor"], stockXor=stock_image["xor"]))
                st_sum = sum(v["stockSSE"] for v in views)
                mix_sum = sum(v["sse"] for v in views)
                wins = sum(1 for v in views if v["sse"] < v["stockSSE"])
                if st_sum == 0:
                    stage_row["variants"][variant] = dict(cells=len(views), wins=wins,
                                                          zeroStock=True)
                    continue
                pooled = 100.0 * mix_sum / st_sum - 100.0
                ssim_ok = bool(np.mean([v["ssim"] for v in views]) >=
                               np.mean([v["stockSSIM"] for v in views]))
                flip_ok = bool(np.mean([v["flip"] for v in views]) <=
                               np.mean([v["stockFlip"] for v in views]))
                xor_ok = bool(sum(v["xor"] for v in views) <= sum(v["stockXor"] for v in views))
                img = ssim_ok and flip_ok and xor_ok
                base = pooled <= -5.0 and wins >= 6 and img
                samp_d = bool(mesh_surface["chamfer_l1_mean"] <= stock_surface["chamfer_l1_mean"])
                samp_n = bool(mesh_surface["normal_consistency_absdot"] >=
                              stock_surface["normal_consistency_absdot"])
                cont_d = bool(mesh_distance <= stock_distance)
                cont_n = bool(mesh_normal >= stock_normal)
                gs = base and samp_d and samp_n
                gc = base and cont_d and cont_n
                stage_row["variants"][variant] = dict(
                    cells=len(views), wins=wins, pooledSSEChangePercent=pooled,
                    imageChecks=img, sampledDistance=samp_d, sampledNormal=samp_n,
                    continuousDistance=cont_d, continuousNormal=cont_n,
                    passSampled=gs, passContinuous=gc)
                agg = overall[variant]
                agg["budgets"] += 1
                agg["cells"] += len(views)
                agg["wins"] += wins
                agg["pooledPass"] += int(pooled <= -5.0)
                agg["imgPass"] += int(img)
                agg["gateSampled"] += int(gs)
                agg["gateContinuous"] += int(gc)
            stages[key] = stage_row
            mv = stage_row["variants"]
            print(name, key, "mean", mv["mean"].get("wins"), round(mv["mean"].get("pooledSSEChangePercent", 0), 1),
                  mv["mean"].get("passSampled"), mv["mean"].get("passContinuous"),
                  "anchor", mv["anchor"].get("wins"), round(mv["anchor"].get("pooledSSEChangePercent", 0), 1),
                  mv["anchor"].get("passSampled"), mv["anchor"].get("passContinuous"),
                  "hist", [(h["iteration"], round(h["hingeSum"], 2)) for h in history], flush=True)
        out_assets[name] = dict(sourceFaces=faces, stages=stages)
    report = dict(assets=out_assets, overall=overall, margin=MARGIN, iterations=ITERATIONS,
                  weightN=WEIGHT_N, script=sha256(Path(__file__)),
                  python=sys.version, numpy=np.__version__, seconds=perf_counter() - start)
    with result.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("overall", overall, "seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

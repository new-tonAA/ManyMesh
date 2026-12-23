"""Oracle stage/bracket ceiling scan on a welded asset (spans 2 and 4 grid steps)."""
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
from probe_endpoint_welded_asset_selection import (POOL, camera_direction, icosahedron,
                                                   load_welded, merge_parts, norm,
                                                   repair_pillow)
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
WEIGHT_N = 0.01
SPANS = (2, 4)


def main():
    start = perf_counter()
    name = sys.argv[1] if len(sys.argv) > 1 else "croissant"
    result = pe.OUT / f"endpoint-fresh-stockverified-{name}-20261223.json"
    require(not result.exists(), "create-only receipt")
    pos, faces0 = load_welded(ROOT / "out/polyhaven-fresh-cohort-20261223/assets" / name / "geometry.obj")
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

    stock_cache = {}

    def find_stock(target):
        if target in stock_cache:
            return stock_cache[target]
        found = None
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
            found = keep
            break
        stock_cache[target] = (set(map(pe.canonical, found)) if found is not None else None,
                               found)
        return stock_cache[target]

    rows = []
    for span in SPANS:
        for i in range(0, 17 - span):
            j = i + span
            if i not in levels or j not in levels:
                continue
            key = f"{i}-{j}"
            parts, _ = pe.components(levels[i], levels[j])
            analysis = pe.analyze(levels[i], levels[j])
            reverse = {pe.canonical((x, z, y)) for x, y, z in levels[i]} & levels[j]
            sector_failed = sum(not valid_group(x, y) for x, y in parts)
            row = dict(pair=key, fineFaces=len(levels[i]), coarseFaces=len(levels[j]),
                       span=span, eligible=False)
            if sector_failed or reverse or analysis["peak"] > 128:
                row.update(peak=analysis["peak"], sectorFailed=sector_failed,
                           reverse=len(reverse))
                rows.append(row)
                continue
            savings_raw = [len(x) - len(y) for x, y in parts]
            if savings_raw and min(savings_raw) > 0:
                group = [(sorted(x), sorted(y)) for x, y in parts]
            else:
                positives = [(sorted(x), sorted(y)) for (x, y), s in zip(parts, savings_raw)
                             if s > 0]
                half = (len(levels[i]) - len(levels[j])) // 2
                reachable = {0}
                for left, right in positives:
                    value = len(left) - len(right)
                    reachable |= {s + value for s in reachable if s + value <= half}
                if (positives and (len(levels[i]) - len(levels[j])) % 2 == 0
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
                row.update(reason="merge")
                rows.append(row)
                continue
            group = sorted(group, key=lambda part: (part[0][0], len(part[0]), len(part[1])))
            savings = [len(x) - len(y) for x, y in group]
            saving = sum(savings) // 2
            target = len(levels[i]) - saving
            reachable = {0}
            for value in savings:
                reachable |= {s + value for s in reachable}
            if saving not in reachable or target < 1:
                row.update(reason="unreachable")
                rows.append(row)
                continue
            stock_set, stock_list = find_stock(target)
            if stock_set is None:
                row.update(reason="no stock")
                rows.append(row)
                continue
            N = np.asarray([sgeo.operation_costs(posarr, x, y, h2)["N"] for x, y in group],
                           float)
            n_min = N[score.choose(group, sscale(N), saving)].sum()
            need = (set(levels[i]) | {f for _, y in group for f in y} | source_set |
                    stock_set)
            stock_s = cmp.surface_metrics((posarr, sorted(source_set)),
                                          (posarr, sorted(stock_set)), 20000, 20261221)
            lin_avg = np.zeros(len(group))
            fine_sse_total = 0.0
            stock_sse_total = 0.0
            for direction in directions:
                xyz, proj, box = camera_direction(posarr, direction)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(source_set, cache))
                lin_avg += score.deltas(group, levels[i], cache, reference).astype(float)
                fine_render = score.samples(score.render(levels[i], cache))
                stock_render = score.samples(score.render(stock_set, cache))
                fine_sse_total += float(np.sum((fine_render - reference) ** 2))
                stock_sse_total += float(np.sum((stock_render - reference) ** 2))
                del cache
            cand_weights = (0.0, 0.005, 0.01, 0.03, 0.1, 0.3, 1.0)
            subsets = []
            seen_keys = set()
            for w in cand_weights:
                sel = score.choose(group, sscale(norm(lin_avg) + w * (N / n_min)), saving)
                key = tuple(sorted(sel))
                if key not in seen_keys:
                    seen_keys.add(key)
                    subsets.append((w, key))

            def build(subset):
                kept = levels[i].copy()
                for n in subset:
                    left, right = group[n]
                    require(kept.issuperset(left) and kept.isdisjoint(right), "patch")
                    kept.difference_update(left)
                    kept.update(right)
                return kept

            baseline_w, baseline_subset = min(subsets, key=lambda s: abs(s[0] - WEIGHT_N))
            records = []
            details = []
            for w, subset in subsets:
                cand = build(subset)
                try:
                    require(len(cand) == target and pe.audit(sorted(cand), pos) == rim,
                            "candidate audit")
                except Exception as error:
                    details.append(dict(weight=w, audit=False, error=str(error)[:40]))
                    continue
                surf = cmp.surface_metrics((posarr, sorted(source_set)),
                                           (posarr, sorted(cand)), 20000, 20261221)
                ok_d = bool(surf["chamfer_l1_mean"] <= stock_s["chamfer_l1_mean"])
                ok_n = bool(surf["normal_consistency_absdot"] >=
                            stock_s["normal_consistency_absdot"])
                details.append(dict(weight=w, audit=True, feasible=bool(ok_d and ok_n),
                                    distanceOK=ok_d, normalOK=ok_n, iso12=0.0))
                records.append(dict(w=w, subset=subset, cand=cand, ok=bool(ok_d and ok_n),
                                    detail=details[-1]))
            for direction in directions:
                xyz, proj, box = camera_direction(posarr, direction)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(source_set, cache))
                for rec in records:
                    render = score.samples(score.render(rec["cand"], cache))
                    rec["detail"]["iso12"] += float(np.sum((render - reference) ** 2))
                del cache
            feasible = [rec for rec in records if rec["ok"]]
            if feasible:
                best = min(feasible, key=lambda rec: rec["detail"]["iso12"])
                verification = dict(feasible=len(feasible), candidates=len(details),
                                    chosenWeight=best["w"], iso12=best["detail"]["iso12"])
                chosen = list(best["subset"])
            else:
                base_rec = next((rec for rec in records if rec["w"] == baseline_w), None)
                verification = dict(feasible=0, candidates=len(details),
                                    chosenWeight=baseline_w,
                                    iso12=None if base_rec is None else base_rec["detail"]["iso12"])
                chosen = list(baseline_subset)
            predicted12_sse = fine_sse_total + float(lin_avg[chosen].sum())
            mesh = build(chosen)
            try:
                require(len(mesh) == target and pe.audit(sorted(mesh), pos) == rim,
                        "eligibility")
            except Exception as error:
                row.update(reason=f"audit: {error}")
                rows.append(row)
                continue
            mesh_d, mesh_n = pair(mesh)
            stock_d, stock_n = pair(stock_set)
            mesh_s = cmp.surface_metrics((posarr, sorted(source_set)), (posarr, sorted(mesh)),
                                         20000, 20261221)
            views = []
            for signs in DIAGONALS:
                xyz, proj, box = camera(posarr, signs)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(source_set, cache))
                image = score.metrics(reference, score.samples(score.render(mesh, cache)))
                stock_image = score.metrics(reference,
                                            score.samples(score.render(stock_set, cache)))
                views.append(dict(sse=image["sse"], stockSSE=stock_image["sse"],
                                  ssim=image["ssim"], stockSSIM=stock_image["ssim"],
                                  flip=image["grayFlip"], stockFlip=stock_image["grayFlip"],
                                  xor=image["xor"], stockXor=stock_image["xor"]))
            st_sum = sum(v["stockSSE"] for v in views)
            mix_sum = sum(v["sse"] for v in views)
            wins = sum(1 for v in views if v["sse"] < v["stockSSE"])
            sizes_a = [len(x) for x, _ in group]
            sizes_b = [len(y) for _, y in group]
            row.update(
                eligible=True, targetFaces=target, operations=len(group), wins=wins,
                predicted12SSE=predicted12_sse, stock12SSE=stock_sse_total,
                fine12SSE=fine_sse_total, maxGroupA=int(max(sizes_a)),
                maxGroupB=int(max(sizes_b)), minSaving=int(min(savings)),
                meanSaving=float(np.mean(savings)),
                stockVerified=verification, candidateDetails=details,
                meshContinuous=dict(distance=float(mesh_d), normal=float(mesh_n)),
                stockContinuous=dict(distance=float(stock_d), normal=float(stock_n)),
                meshSampled=dict(distance=float(mesh_s["chamfer_l1_mean"]),
                                 normal=float(mesh_s["normal_consistency_absdot"])),
                stockSampled=dict(distance=float(stock_s["chamfer_l1_mean"]),
                                  normal=float(stock_s["normal_consistency_absdot"])))
            if st_sum == 0:
                row.update(zeroStock=True, passSampled=False, passContinuous=False,
                           pooledSSEChangePercent=None)
            else:
                pooled = 100.0 * mix_sum / st_sum - 100.0
                ssim_ok = bool(np.mean([v["ssim"] for v in views]) >=
                               np.mean([v["stockSSIM"] for v in views]))
                flip_ok = bool(np.mean([v["flip"] for v in views]) <=
                               np.mean([v["stockFlip"] for v in views]))
                xor_ok = bool(sum(v["xor"] for v in views) <= sum(v["stockXor"] for v in views))
                img = ssim_ok and flip_ok and xor_ok
                base = pooled <= -5.0 and wins >= 6 and img
                samp_d = bool(mesh_s["chamfer_l1_mean"] <= stock_s["chamfer_l1_mean"])
                samp_n = bool(mesh_s["normal_consistency_absdot"] >=
                              stock_s["normal_consistency_absdot"])
                cont_d = bool(mesh_d <= stock_d)
                cont_n = bool(mesh_n >= stock_n)
                gs = base and samp_d and samp_n
                gc = base and cont_d and cont_n
                row.update(pooledSSEChangePercent=pooled, imageChecks=img,
                           sampledDistance=samp_d, sampledNormal=samp_n,
                           continuousDistance=cont_d, continuousNormal=cont_n,
                           passSampled=gs, passContinuous=gc)
            rows.append(row)
            print(name, key, "span", span, "target", target, "wins", wins, "pooled",
                  None if row.get("pooledSSEChangePercent") is None else
                  round(row["pooledSSEChangePercent"], 1),
                  "passS", row["passSampled"], "passC", row["passContinuous"], flush=True)
    report = dict(asset=name, sourceFaces=faces, step=step, spans=SPANS,
                  snapshotFailed=snapshot_failed, rows=rows,
                  passSampled=sum(1 for r in rows if r.get("passSampled")),
                  passContinuous=sum(1 for r in rows if r.get("passContinuous")),
                  script=sha256(Path(__file__)), seconds=perf_counter() - start)
    with result.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("configs", len(rows), "passS", report["passSampled"],
          "passC", report["passContinuous"], "seconds", round(report["seconds"], 1),
          flush=True)


if __name__ == "__main__":
    main()

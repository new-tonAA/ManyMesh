"""Compare additive deltas prediction with actual rendered SSE on welded assets."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_endpoint_refinement as pe
import score_endpoint_refinement as score
import screen_endpoint_geometric_selection as sgeo
from probe_endpoint_fans import valid_group
from probe_endpoint_second_asset import scale as sscale
from probe_endpoint_welded_asset_selection import (PATH, POOL, camera_direction,
                                                   icosahedron, load_welded, merge_parts,
                                                   norm, repair_pillow)
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
WEIGHT_N = 0.01


def main():
    start = perf_counter()
    names = sys.argv[1:] or ["croissant", "sweet_potato"]
    tag = "_".join(names)
    result = pe.OUT / f"endpoint-linear-prediction-{tag}-20261222.json"
    require(not result.exists(), "create-only receipt")
    directions = icosahedron()
    out = {}
    worst = 0.0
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
        source_set = levels[0]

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
                continue
            parts, _ = pe.components(levels[a], levels[b])
            analysis = pe.analyze(levels[a], levels[b])
            reverse = {pe.canonical((x, z, y)) for x, y, z in levels[a]} & levels[b]
            sector_failed = sum(not valid_group(x, y) for x, y in parts)
            if sector_failed or reverse or analysis["peak"] > 128:
                continue
            savings_raw = [len(x) - len(y) for x, y in parts]
            group = ([(sorted(x), sorted(y)) for x, y in parts] if savings_raw and
                     min(savings_raw) > 0 else merge_parts(posarr, parts))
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
            need = set(levels[a]) | {f for _, y in group for f in y} | source_set | stock_set
            L = np.zeros((len(directions), len(group)))
            actual_terms = []
            for di, direction in enumerate(directions):
                xyz, proj, box = camera_direction(posarr, direction)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(source_set, cache))
                L[di] = score.deltas(group, levels[a], cache, reference).astype(float)
                actual_terms.append((cache, reference))
            mean_sum = L.sum(axis=0)
            scale = float(np.max(np.abs(mean_sum))) if np.max(np.abs(mean_sum)) > 0 else 1.0
            U = L / scale
            chosen = score.choose(group, sscale(U.sum(axis=0) + WEIGHT_N * (N / n_min)), saving)
            mesh = levels[a].copy()
            for n in chosen:
                left, right = group[n]
                mesh.difference_update(left)
                mesh.update(right)
            require(len(mesh) == target and pe.audit(sorted(mesh), pos) == rim, "eligibility")
            rows = []
            for di, (cache, reference) in enumerate(actual_terms):
                # SSE of fine and selected mesh relative to the source reference.
                fine_render = score.samples(score.render(levels[a], cache))
                mesh_render = score.samples(score.render(mesh, cache))
                actual_delta = float(np.sum((mesh_render - reference) ** 2) -
                                     np.sum((fine_render - reference) ** 2))
                predicted_delta = float(L[di, chosen].sum())
                rel = abs(actual_delta - predicted_delta) / max(1.0, abs(actual_delta))
                worst = max(worst, rel)
                rows.append(dict(direction=di, actualDelta=actual_delta,
                                 predictedDelta=predicted_delta,
                                 relativeError=rel))
            stages[key] = dict(targetFaces=target, operations=len(group),
                               selected=len(chosen), directions=rows)
            print(name, key, "max relerr", round(max(r["relativeError"] for r in rows), 4),
                  "mean actual", round(float(np.mean([r["actualDelta"] for r in rows])), 1),
                  "mean pred", round(float(np.mean([r["predictedDelta"] for r in rows])), 1),
                  flush=True)
        out[name] = dict(sourceFaces=faces, stages=stages)
    report = dict(assets=out, worstRelativeError=worst, script=sha256(Path(__file__)),
                  python=sys.version, numpy=np.__version__, seconds=perf_counter() - start)
    with result.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("worst relative error", worst, "seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

"""Scan bracketing half-width Delta for the frozen static selector on torus."""
import collections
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
from probe_endpoint_second_asset import (DIAGONALS, ROOT, camera, read_obj,
                                         scale as sscale)
from probe_endpoint_welded_asset_selection import camera_direction, icosahedron, norm
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
RESULT = pe.OUT / "endpoint-bracket-width-20261222.json"
TORUS = ROOT / "assets/models/torus/torus.obj"
TARGETS = (1116, 1044, 972, 900, 828)
DELTAS = (18, 36, 72)
WEIGHT_N = 0.01


def repair(triangles):
    groups = collections.defaultdict(list)
    for face in triangles:
        groups[tuple(sorted(face))].append(face)
    keys = {key for key, value in groups.items() if len(value) > 1}
    return [face for face in triangles if tuple(sorted(face)) not in keys]


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    pos, faces0 = read_obj(TORUS)
    posarr = np.asarray(pos)
    rim = pe.audit(faces0, pos)
    source_set = set(map(pe.canonical, faces0))
    tri_s, area_s, _ = sgeo.triangle_arrays(posarr, sorted(source_set))
    edges = np.stack([tri_s[:, 1] - tri_s[:, 0], tri_s[:, 2] - tri_s[:, 1],
                      tri_s[:, 0] - tri_s[:, 2]], axis=1)
    h2 = float((area_s * (np.einsum("smk,smk->s", edges, edges) / 3.0)).sum() /
               area_s.sum())
    directions = icosahedron()
    full = Surface(sorted(source_set), pos)

    def snap(target):
        response = pe.generate(pos, faces0, [target])[0]
        tri = [tuple(f) for f in np.asarray(response["indices"]).reshape(-1, 3).tolist()]
        keep = repair(tri)
        require(len(tri) == target and len(keep) == target, "snapshot quota")
        require(pe.audit(keep, pos) == rim, "snapshot audit")
        return set(map(pe.canonical, keep))

    def pair(mesh):
        cut = Surface(sorted(mesh), pos)
        forward = directed(full, cut)
        reverse = directed(cut, full)
        return ((forward["distance"] + reverse["distance"]) / 2.0,
                (forward["normal"] + reverse["normal"]) / 2.0)

    rows = []
    for target in TARGETS:
        for delta in DELTAS:
            if target + delta > len(faces0) or target - delta < 16:
                continue
            key = f"T{target}-D{delta}"
            fine, coarse, stock = snap(target + delta), snap(target - delta), snap(target)
            parts, _ = pe.components(fine, coarse)
            analysis = pe.analyze(fine, coarse)
            savings = [len(x) - len(y) for x, y in parts]
            saving = len(fine) - target
            row = dict(target=target, delta=delta, fineFaces=len(fine),
                       coarseFaces=len(coarse), stockFaces=len(stock),
                       parts=len(parts), eligible=False)
            if (analysis["failedDisks"] or analysis["peak"] > 128 or not savings
                    or min(savings) <= 0):
                row.update(peak=analysis["peak"], failedDisks=analysis["failedDisks"])
                rows.append(row)
                print(key, "ineligible", flush=True)
                continue
            group = sorted(((sorted(x), sorted(y)) for x, y in parts),
                           key=lambda part: (part[0][0], len(part[0]), len(part[1])))
            reachable = {0}
            for value in savings:
                reachable |= {s + value for s in reachable}
            if saving not in reachable or saving != sum(savings) // 2:
                row.update(reason="midpoint mismatch")
                rows.append(row)
                print(key, "midpoint mismatch", flush=True)
                continue
            N = np.asarray([sgeo.operation_costs(posarr, x, y, h2)["N"] for x, y in group],
                           float)
            n_min = N[score.choose(group, sscale(N), saving)].sum()
            need = fine | {f for _, y in group for f in y} | source_set | stock
            lin_avg = np.zeros(len(group))
            for direction in directions:
                xyz, proj, box = camera_direction(posarr, direction)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(source_set, cache))
                lin_avg += score.deltas(group, fine, cache, reference).astype(float)
            chosen = score.choose(group, sscale(norm(lin_avg) + WEIGHT_N * (N / n_min)),
                                  saving)
            mesh = fine.copy()
            for n in chosen:
                left, right = group[n]
                require(mesh.issuperset(left) and mesh.isdisjoint(right), "patch")
                mesh.difference_update(left)
                mesh.update(right)
            require(len(mesh) == target and pe.audit(sorted(mesh), pos) == rim,
                    "eligibility")
            stock_d, stock_n = pair(stock)
            mesh_d, mesh_n = pair(mesh)
            ss0 = cmp.surface_metrics((posarr, sorted(source_set)), (posarr, sorted(stock)),
                                      20000, 20261221)
            ss1 = cmp.surface_metrics((posarr, sorted(source_set)), (posarr, sorted(mesh)),
                                      20000, 20261221)
            views = []
            for signs in DIAGONALS:
                xyz, proj, box = camera(posarr, signs)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(source_set, cache))
                image = score.metrics(reference, score.samples(score.render(mesh, cache)))
                stock_image = score.metrics(reference,
                                            score.samples(score.render(stock, cache)))
                views.append(dict(sse=image["sse"], stockSSE=stock_image["sse"],
                                  ssim=image["ssim"], stockSSIM=stock_image["ssim"],
                                  flip=image["grayFlip"], stockFlip=stock_image["grayFlip"],
                                  xor=image["xor"], stockXor=stock_image["xor"]))
            pooled = 100.0 * sum(v["sse"] for v in views) / sum(
                v["stockSSE"] for v in views) - 100.0
            wins = sum(1 for v in views if v["sse"] < v["stockSSE"])
            ssim = float(np.mean([v["ssim"] for v in views])) >= float(
                np.mean([v["stockSSIM"] for v in views]))
            flip = float(np.mean([v["flip"] for v in views])) <= float(
                np.mean([v["stockFlip"] for v in views]))
            xor = sum(v["xor"] for v in views) <= sum(v["stockXor"] for v in views)
            base = pooled <= -5.0 and wins >= 6 and ssim and flip and xor
            samp_dist = ss1["chamfer_l1_mean"] <= ss0["chamfer_l1_mean"]
            samp_norm = ss1["normal_consistency_absdot"] >= ss0["normal_consistency_absdot"]
            cont_dist = mesh_d <= stock_d
            cont_norm = mesh_n >= stock_n
            row.update(eligible=True, saving=saving, pooledSSEChangePercent=pooled,
                       wins=wins, imageChecks=bool(ssim and flip and xor),
                       sampledDistance=bool(samp_dist), sampledNormal=bool(samp_norm),
                       continuousDistance=bool(cont_dist),
                       continuousNormal=bool(cont_norm),
                       passSampled=bool(base and samp_dist and samp_norm),
                       passContinuous=bool(base and cont_dist and cont_norm))
            rows.append(row)
            print(key, "pooled%", round(pooled, 1), "wins", wins, "passS", row["passSampled"],
                  "passC", row["passContinuous"], flush=True)
    report = dict(asset="assets/models/torus/torus.obj", targets=TARGETS, deltas=DELTAS,
                  weightN=WEIGHT_N, rows=rows, script=sha256(Path(__file__)),
                  seconds=perf_counter() - start, numpy=np.__version__)
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

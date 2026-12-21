"""Measure frozen in-view exact-budget exchange selection and directional stability."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil
import scipy
import skimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_refinement_meshopt as cmp
import pack_endpoint_refinement as pack
import score_endpoint_refinement as score
import screen_endpoint_geometric_selection as geo
from probe_refinement_support import require, sha256

RESULT = pack.base.OUT / "endpoint-view-dependent-selection-20261228.json"


def scaled_linear(lin):
    lin = np.asarray(lin, dtype=np.float64)
    require(bool(np.all(np.isfinite(lin))), "NaN linear terms")
    peak = float(np.max(np.abs(lin))) if lin.size else 0.0
    if peak == 0.0:
        return np.zeros(lin.shape, dtype=np.int64)
    return np.rint(lin / peak * 1e12).astype(np.int64)


def apply_choice(group, fine, chosen):
    mesh = fine.copy()
    for n in chosen:
        a, b = group[n]
        require(mesh.issuperset(a) and mesh.isdisjoint(b), "incompatible group")
        mesh.difference_update(a)
        mesh.update(b)
    return mesh


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    prior, pos, rim, levels = pack.fan.get_levels()
    packed = json.loads(pack.RESULT.read_text())
    require(packed["binary"] == sha256(pack.BINARY) and
            packed["script"] == sha256(Path(pack.__file__)), "stream identity")
    coarse, source, events, _ = pack.decode(pack.BINARY.read_bytes())
    require(source == levels[0] and coarse == levels[16], "stream ends")
    q = json.loads(score.RESULT.read_text())
    require(sha256(Path(score.__file__)) == q["script"], "scoring identity")
    for name, digest in q["helpers"].items():
        folder = pack.base.OUT if name.endswith((".json", ".bin")) else pack.base.HERE
        require(sha256(folder / name) == digest, "helper identity")
    oblique = json.loads(cmp.DIAGONALS.read_text())["views"]
    path = packed["path"]
    tasks = {}
    for stage, (i, j) in enumerate(zip(path, path[1:])):
        if j - i <= 1:
            continue
        k = (i + j) // 2
        tasks[k] = (i, [(a, b) for s, a, b in events if s == stage])
    require(list(tasks) == [1, 3, 6, 9, 13], "budget grid")
    all_faces = sorted(set().union(*levels))
    views = []
    for j in range(3, 11):
        args = score.camera(pos, j, [], oblique)
        cache = {t: score.raster([t], *args) for t in all_faces}
        reference = score.samples(score.render(source, cache))
        views.append((cache, reference))
    rows = {}
    totals = dict(cells=0, strictSSEwins=0, sse95wins=0, ssim=0, flip=0, xor=0,
                  distance=0, normal=0, allChecks=0)
    for k, (i, group) in tasks.items():
        target = len(levels[i]) - len(levels[k])
        stock = q["results"][str(k)]["stock"]
        stock_views = [score.metrics(ref, score.samples(score.render(levels[k], cache)))
                       for cache, ref in views]
        require(stock_views == stock["views"][3:], "stock replay")
        stock_surface = stock["surface"]
        cells = []
        for v in range(8):
            cache, ref = views[v]
            lin = score.deltas(group, levels[i], cache, ref)
            chosen = score.choose(group, scaled_linear(lin), target)
            require(chosen is not None, "infeasible selection")
            mesh = apply_choice(group, levels[i], chosen)
            eligible = (len(mesh) == len(levels[k]) and
                        pack.base.audit(sorted(mesh), pos) == rim)
            require(eligible, "ineligible selection")
            image = score.metrics(ref, score.samples(score.render(mesh, cache)))
            surface = cmp.surface_metrics((pos, sorted(source)), (pos, sorted(mesh)),
                                          20000, 20261221)
            base = stock_views[v]
            checks = dict(
                strictSSE=bool(image["sse"] < base["sse"]),
                sse95=bool(100 * image["sse"] <= 95 * base["sse"]),
                ssim=bool(image["ssim"] >= base["ssim"]),
                flip=bool(image["grayFlip"] <= base["grayFlip"]),
                xor=bool(image["xor"] <= base["xor"]),
                distance=bool(surface["chamfer_l1_mean"] <= stock_surface["chamfer_l1_mean"]),
                normal=bool(surface["normal_consistency_absdot"] >=
                            stock_surface["normal_consistency_absdot"]))
            all_checks = all(checks[x] for x in ("strictSSE", "ssim", "flip", "xor",
                                                 "distance", "normal"))
            for key, name in (("strictSSE", "strictSSEwins"), ("sse95", "sse95wins"),
                              ("ssim", "ssim"), ("flip", "flip"), ("xor", "xor"),
                              ("distance", "distance"), ("normal", "normal")):
                totals[name] += int(checks[key])
            totals["allChecks"] += int(all_checks)
            totals["cells"] += 1
            cells.append(dict(view=v, eligible=eligible, chosen=chosen, image=image,
                              surface=surface, checks=checks, allChecks=all_checks,
                              sseChangePercent=100.0 * image["sse"] / base["sse"] - 100.0))
        reductions = [c["sseChangePercent"] for c in cells]
        rows[str(k)] = dict(target=len(levels[k]), stock=stock, cells=cells,
                            meanSSEChangePercent=float(np.mean(reductions)),
                            minSSEChangePercent=float(np.min(reductions)),
                            maxSSEChangePercent=float(np.max(reductions)))
        print(k, "mean%", round(rows[str(k)]["meanSSEChangePercent"], 1),
              "worst%", round(rows[str(k)]["maxSSEChangePercent"], 1),
              "allChecks", sum(c["allChecks"] for c in cells), flush=True)

    # Directional stability: rotate the scoring direction while keeping its box.
    def rotate_args(direction, box):
        right = np.cross([0, 0, 1], direction)
        right /= np.linalg.norm(right)
        up = np.cross(direction, right)
        xyz = pos @ np.stack([right, up, direction]).T
        x0, y0, x1, y1 = box
        proj = [((x - x0) * (48 / (x1 - x0)), (y1 - y) * (48 / (y1 - y0)))
                for x, y, z in xyz.tolist()]
        return xyz.tolist(), proj, box

    stability = []
    for k in (6, 13):
        i, group = tasks[k]
        target = len(levels[i]) - len(levels[k])
        for v in range(4):
            direction = np.array(oblique[v]["signs"], float) / np.sqrt(3)
            box = oblique[v]["bounds"]
            cache0, ref0 = views[v]
            lin0 = score.deltas(group, levels[i], cache0, ref0).astype(float)
            tangent = np.cross(direction, [0, 0, 1.0])
            tangent /= np.linalg.norm(tangent)
            for angle in (1, 3, 5):
                theta = np.radians(angle)
                moved = np.cos(theta) * direction + np.sin(theta) * tangent
                args = rotate_args(moved, box)
                cache = {t: score.raster([t], *args) for t in all_faces}
                reference = score.samples(score.render(source, cache))
                lin = score.deltas(group, levels[i], cache, reference).astype(float)
                chosen = score.choose(group, scaled_linear(lin), target)
                mesh = apply_choice(group, levels[i], chosen)
                view = score.metrics(ref0, score.samples(score.render(mesh, cache0)))
                base = q["results"][str(k)]["stock"]["views"][3 + v]
                row = dict(budget=k, view=v, angleDegrees=angle,
                           rankSpearman=geo.spearman(lin0, lin),
                           selectionSSEChangePercent=100.0 * view["sse"] / base["sse"] - 100.0)
                stability.append(row)
                print("stability", row, flush=True)
    helpers = [pack.RESULT, pack.BINARY, pack.SPEC, Path(pack.__file__),
               score.RESULT, Path(score.__file__), Path(geo.__file__),
               cmp.DIAGONALS, Path(cmp.__file__), Path(cmp.sh.__file__),
               pack.base.HERE / "gray_flip.py",
               pack.base.HERE / "cluster_decoder_surface_quality.py"]
    report = dict(results=rows, totals=totals, directionalStability=stability,
                  script=sha256(Path(__file__)),
                  helpers={p.name: sha256(p) for p in helpers},
                  scipy=scipy.__version__, skimage=skimage.__version__,
                  python=sys.version, numpy=np.__version__, psutil=psutil.__version__)
    pack.base.save(RESULT, report, start)
    print("totals", totals, "seconds", round(perf_counter() - start, 2), flush=True)


if __name__ == "__main__":
    main()

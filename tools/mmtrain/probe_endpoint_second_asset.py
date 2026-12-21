"""Endpoint exchange structure and in-view selection on torus and rounded cube."""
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
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPEC = HERE / "ENDPOINT_SECOND_ASSET_PROTOCOL_20261230.md"
RESULT = ROOT / "out/endpoint-second-asset-20261230.json"
ASSETS = (
    ("torus", "assets/models/torus/torus.obj", ((0, 12), (12, 16))),
    ("rounded_cube", "assets/models/rounded_cube/rounded_cube.obj", ((0, 6), (6, 7), (7, 16))),
)
DIAGONALS = [(sx, sy, sz) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]


def read_obj(path):
    raw, faces = [], []
    with Path(path).open("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if line.startswith("v "):
                raw.append(tuple(map(float, line.split()[1:4])))
            elif line.startswith("f "):
                face = [int(token.split("/", 1)[0]) - 1 for token in line.split()[1:]]
                for i in range(1, len(face) - 1):
                    faces.append((face[0], face[i], face[i + 1]))
    require(len(set(raw)) == len(raw), "duplicate source positions")
    order = {}
    for face in faces:
        for vertex in face:
            if vertex not in order:
                order[vertex] = len(order)
    require(len(order) == len(raw), "unreferenced source vertices")
    ordered = [None] * len(order)
    for source_id, imported_id in order.items():
        ordered[imported_id] = raw[source_id]
    return np.asarray(ordered, dtype=np.float64), [tuple(order[v] for v in face) for face in faces]


def camera(pos, signs):
    direction = np.asarray(signs, dtype=np.float64) / np.sqrt(3.0)
    right = np.cross([0.0, 0.0, 1.0], direction)
    right /= np.linalg.norm(right)
    up = np.cross(direction, right)
    xyz = pos @ np.stack([right, up, direction]).T
    low, high = xyz.min(axis=0), xyz.max(axis=0)
    pad = 0.04 * max(high[0] - low[0], high[1] - low[1])
    x0, y0, x1, y1 = low[0] - pad, low[1] - pad, high[0] + pad, high[1] + pad
    proj = [((x - x0) * (48.0 / (x1 - x0)), (y1 - y) * (48.0 / (y1 - y0)))
            for x, y, _ in xyz.tolist()]
    return xyz.tolist(), proj, (x0, y0, x1, y1)


def subset_near(savings, target):
    reachable = {0: 0}
    for i, saving in enumerate(savings):
        for total in list(reachable):
            if total + saving not in reachable:
                reachable[total + saving] = reachable[total] | (1 << i)
    chosen_sum = min(reachable, key=lambda value: (abs(value - target), -value))
    return chosen_sum, reachable[chosen_sum]


def scale(lin):
    lin = np.asarray(lin, dtype=np.float64)
    peak = float(np.max(np.abs(lin)))
    return np.rint(lin / peak * 1e12).astype(np.int64) if peak > 0.0 else np.zeros(
        lin.shape, dtype=np.int64)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    report = dict(protocol=sha256(SPEC), script=sha256(Path(__file__)), assets={})
    totals = dict(cells=0, strictSSE=0, sse95=0, ssim=0, flip=0, xor=0, distance=0,
                  normal=0, allChecks=0)
    for name, relative, stages in ASSETS:
        path = ROOT / relative
        pos, faces0 = read_obj(path)
        faces = len(faces0)
        rim = pe.audit(faces0, pos)
        step = (faces // 2) // 16
        step -= step % 2
        targets = [faces - step * i for i in range(1, 17)]
        raw = pe.generate(pos, faces0, targets)
        levels = {0: set(map(pe.canonical, faces0))}
        for i, (target, response) in enumerate(zip(targets, raw, strict=True), 1):
            tri = np.asarray(response["indices"]).reshape(-1, 3).tolist()
            require(len(tri) == target and response["outputTriangles"] == target, "quota")
            require(pe.audit(tri, pos) == rim, "snapshot audit")
            levels[i] = set(map(pe.canonical, tri))
        source_set = levels[0]
        asset = dict(path=relative, hash=sha256(path), sourceFaces=faces, step=step,
                     boundary=len(rim), stages={})
        for a, b in stages:
            parts, _ = pe.components(levels[a], levels[b])
            parts = sorted(((sorted(left), sorted(right)) for left, right in parts),
                           key=lambda part: (part[0][0], len(part[0]), len(part[1])))
            group = parts
            reverse = {pe.canonical((x, z, y)) for x, y, z in levels[a]} & levels[b]
            peaks = [max(len(x), len(y)) for x, y in group]
            savings = [len(x) - len(y) for x, y in group]
            analysis = pe.analyze(levels[a], levels[b])
            require(not reverse and all(s > 0 for s in savings) and max(peaks) <= 128 and
                    analysis["failedDisks"] == 0, "stage eligibility")
            s, _ = subset_near(savings, sum(savings) // 2)
            target_faces = len(levels[a]) - s
            stock_response = pe.generate(pos, faces0, [target_faces])[0]
            stock = np.asarray(stock_response["indices"]).reshape(-1, 3).tolist()
            require(len(stock) == target_faces and pe.audit(stock, pos) == rim, "stock")
            stock_set = set(map(pe.canonical, stock))
            stock_surface = cmp.surface_metrics((pos, sorted(source_set)),
                                                (pos, sorted(stock_set)), 20000, 20261221)
            need = set(levels[a]) | {f for _, y in group for f in y} | source_set | stock_set
            row = dict(fine=a, coarse=b, operations=len(group), maxSide=max(peaks),
                       savingsSum=sum(savings), saving=s, targetFaces=target_faces,
                       reverseReuse=len(reverse), views=[])
            for v, signs in enumerate(DIAGONALS):
                xyz, proj, box = camera(pos, signs)
                cache = {t: score.raster([t], xyz, proj, box) for t in need}
                reference = score.samples(score.render(source_set, cache))
                lin = score.deltas(group, levels[a], cache, reference)
                chosen = score.choose(group, scale(lin), s)
                require(chosen is not None, "infeasible selection")
                mesh = levels[a].copy()
                for n in chosen:
                    left, right = group[n]
                    require(mesh.issuperset(left) and mesh.isdisjoint(right), "patch")
                    mesh.difference_update(left)
                    mesh.update(right)
                require(len(mesh) == target_faces and pe.audit(sorted(mesh), pos) == rim,
                        "mixed eligibility")
                image = score.metrics(reference, score.samples(score.render(mesh, cache)))
                stock_image = score.metrics(reference, score.samples(score.render(stock_set, cache)))
                surface = cmp.surface_metrics((pos, sorted(source_set)), (pos, sorted(mesh)),
                                              20000, 20261221)
                checks = dict(
                    strictSSE=bool(image["sse"] < stock_image["sse"]),
                    sse95=bool(100 * image["sse"] <= 95 * stock_image["sse"]),
                    ssim=bool(image["ssim"] >= stock_image["ssim"]),
                    flip=bool(image["grayFlip"] <= stock_image["grayFlip"]),
                    xor=bool(image["xor"] <= stock_image["xor"]),
                    distance=bool(surface["chamfer_l1_mean"] <= stock_surface["chamfer_l1_mean"]),
                    normal=bool(surface["normal_consistency_absdot"] >=
                                stock_surface["normal_consistency_absdot"]))
                all_checks = all(checks[x] for x in ("strictSSE", "ssim", "flip", "xor",
                                                     "distance", "normal"))
                for key, total in (("strictSSE", "strictSSE"), ("sse95", "sse95"),
                                   ("ssim", "ssim"), ("flip", "flip"), ("xor", "xor"),
                                   ("distance", "distance"), ("normal", "normal")):
                    totals[total] += int(checks[key])
                totals["allChecks"] += int(all_checks)
                totals["cells"] += 1
                row["views"].append(dict(
                    view=v, signs=signs, chosen=chosen, image=image, stockImage=stock_image,
                    surface=surface, checks=checks, allChecks=all_checks,
                    sseChangePercent=100.0 * image["sse"] / stock_image["sse"] - 100.0))
            row["stockSurface"] = stock_surface
            row["wins"] = sum(int(w["checks"]["strictSSE"]) for w in row["views"])
            row["allChecks"] = sum(int(w["allChecks"]) for w in row["views"])
            row["meanSSEChangePercent"] = float(np.mean(
                [w["sseChangePercent"] for w in row["views"]]))
            asset["stages"][f"{a}-{b}"] = row
            print(name, f"{a}-{b}", "target", target_faces, "wins", row["wins"],
                  "allChecks", row["allChecks"], "mean%", round(row["meanSSEChangePercent"], 1),
                  flush=True)
        report["assets"][name] = asset
    report["totals"] = totals
    report.update(seconds=perf_counter() - start, python=sys.version,
                  numpy=np.__version__, psutil=psutil.__version__)
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("totals", totals, "seconds", round(perf_counter() - start, 2), flush=True)


if __name__ == "__main__":
    main()

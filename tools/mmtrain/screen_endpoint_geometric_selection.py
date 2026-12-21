"""Pre-registered view-independent geometric selectors on the frozen endpoint trace."""
import json
import sys
from collections import defaultdict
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
from probe_refinement_support import require, sha256

SPEC = pack.base.HERE / "ENDPOINT_GEOMETRIC_SELECTION_PROTOCOL_20261226.md"
RESULT = pack.base.OUT / "endpoint-geometric-selection-20261226.json"
BUCKET = pack.base.OUT / "endpoint-bucket-20261221.json"
SUPPORT = pack.base.OUT / "refinement-support-20261221.json"
SELECTORS = ("D", "N", "A", "C", "U")


def triangle_arrays(pos, faces):
    tri = pos[np.asarray(faces, dtype=np.int64)].reshape(len(faces), 3, 3)
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    norm = np.linalg.norm(cross, axis=1)
    require(bool(np.all(norm > 0.0)), "degenerate source triangle")
    return tri, 0.5 * norm, cross / norm[:, None]


def point_triangle_dist2(points, tri):
    """Squared distance from each point (N,3) to each triangle (M,3,3): (N,M)."""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    ab, ac = b - a, c - a
    ap = points[:, None, :] - a[None, :, :]
    bp = points[:, None, :] - b[None, :, :]
    cp = points[:, None, :] - c[None, :, :]
    d1 = np.einsum("nmk,mk->nm", ap, ab)
    d2 = np.einsum("nmk,mk->nm", ap, ac)
    d3 = np.einsum("nmk,mk->nm", bp, ab)
    d4 = np.einsum("nmk,mk->nm", bp, ac)
    d5 = np.einsum("nmk,mk->nm", cp, ab)
    d6 = np.einsum("nmk,mk->nm", cp, ac)
    n, m = d1.shape
    shape = (n, m)
    u = np.empty(shape)
    v = np.empty(shape)
    w = np.empty(shape)
    done = np.zeros(shape, dtype=bool)

    def set_region(mask, bu, bv, bw):
        nonlocal done
        sel = mask & ~done
        u[sel], v[sel], w[sel] = bu[sel], bv[sel], bw[sel]
        done |= mask

    set_region((d1 <= 0.0) & (d2 <= 0.0), np.ones(shape), np.zeros(shape), np.zeros(shape))
    set_region((d3 >= 0.0) & (d4 <= d3), np.zeros(shape), np.ones(shape), np.zeros(shape))
    vc = d1 * d4 - d3 * d2
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(d1 != d3, d1 / (d1 - d3), 0.0)
    set_region((vc <= 0.0) & (d1 >= 0.0) & (d3 <= 0.0), 1.0 - t, t, np.zeros(shape))
    set_region((d6 >= 0.0) & (d5 <= d6), np.zeros(shape), np.zeros(shape), np.ones(shape))
    vb = d5 * d2 - d1 * d6
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(d2 != d6, d2 / (d2 - d6), 0.0)
    set_region((vb <= 0.0) & (d2 >= 0.0) & (d6 <= 0.0), 1.0 - t, np.zeros(shape), t)
    va = d3 * d6 - d5 * d4
    edge_b = (d4 - d3) >= 0.0
    edge_c = (d5 - d6) >= 0.0
    denom_edge = (d4 - d3) + (d5 - d6)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(denom_edge != 0.0, (d4 - d3) / denom_edge, 0.0)
    set_region((va <= 0.0) & edge_b & edge_c, np.zeros(shape), 1.0 - t, t)
    denom = va + vb + vc
    require(bool(np.all(done | (denom != 0.0))), "triangle denominator")
    with np.errstate(divide="ignore", invalid="ignore"):
        inv = np.where(denom != 0.0, 1.0 / denom, 0.0)
    interior = ~done
    v_int = vb * inv
    w_int = vc * inv
    u_int = 1.0 - v_int - w_int
    u = np.where(interior, u_int, u)
    v = np.where(interior, v_int, v)
    w = np.where(interior, w_int, w)
    closest = (u[:, :, None] * a[None, :, :] + v[:, :, None] * b[None, :, :] +
               w[:, :, None] * c[None, :, :])
    diff = points[:, None, :] - closest
    return np.einsum("nmk,nmk->nm", diff, diff)


def operation_costs(pos, a, b, h2):
    tri_a, area_a, normal_a = triangle_arrays(pos, a)
    tri_b, area_b, normal_b = triangle_arrays(pos, b)
    total = float(area_a.sum() + area_b.sum())
    samples_a = np.concatenate([tri_a.reshape(-1, 3), tri_a.mean(axis=1)], axis=0)
    samples_b = np.concatenate([tri_b.reshape(-1, 3), tri_b.mean(axis=1)], axis=0)
    weight_a = np.repeat(area_a / 4.0, 4)
    weight_b = np.repeat(area_b / 4.0, 4)
    da = point_triangle_dist2(samples_a, tri_b).min(axis=1)
    db = point_triangle_dist2(samples_b, tri_a).min(axis=1)
    d_cost = float((weight_a * da).sum() + (weight_b * db).sum()) / total
    ca = tri_a.mean(axis=1)
    cb = tri_b.mean(axis=1)
    near_ab = np.argmin(((ca[:, None, :] - cb[None, :, :]) ** 2).sum(axis=2), axis=1)
    near_ba = np.argmin(((cb[:, None, :] - ca[None, :, :]) ** 2).sum(axis=2), axis=1)
    dot_ab = np.abs(np.einsum("mk,mk->m", normal_a, normal_b[near_ab]))
    dot_ba = np.abs(np.einsum("mk,mk->m", normal_b, normal_a[near_ba]))
    n_cost = float(((area_a * (1.0 - dot_ab)).sum() +
                    (area_b * (1.0 - dot_ba)).sum()) / total)
    a_cost = abs(float(area_b.sum() - area_a.sum())) / total
    return dict(D=d_cost, N=n_cost, A=a_cost, C=d_cost / h2 + n_cost)


def scale_costs(costs):
    costs = np.asarray(costs, dtype=np.float64)
    require(bool(np.all(np.isfinite(costs))) and bool(np.all(costs >= 0.0)), "cost values")
    peak = float(costs.max()) if costs.size else 0.0
    if peak > 0.0:
        return np.rint(costs / peak * 1e12).astype(np.int64)
    return np.zeros(costs.shape, dtype=np.int64)


def average_ranks(values):
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(len(values), dtype=np.float64)
    sorted_values = values[order]
    i = 0
    while i < len(values):
        j = i
        while j + 1 < len(values) and sorted_values[j + 1] == sorted_values[i]:
            j += 1
        ranks[order[i:j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    return ranks


def spearman(x, y):
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    if len(x) < 3 or x.min() == x.max() or y.min() == y.max():
        return None
    rx, ry = average_ranks(x), average_ranks(y)
    rx -= rx.mean()
    ry -= ry.mean()
    denom = float(np.sqrt((rx * rx).sum() * (ry * ry).sum()))
    return float((rx * ry).sum() / denom) if denom > 0.0 else None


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
    bucket = json.loads(BUCKET.read_text())
    boxes = json.loads(SUPPORT.read_text())["bounds"]
    oblique = json.loads(cmp.DIAGONALS.read_text())["views"]
    tasks = {}
    path = packed["path"]
    for stage, (i, j) in enumerate(zip(path, path[1:])):
        if j - i <= 1:
            continue
        k = (i + j) // 2
        group = [(a, b) for s, a, b in events if s == stage]
        tasks[k] = (i, group)
    require(list(tasks) == [1, 3, 6, 9, 13], "budget grid")

    all_faces = sorted(set().union(*levels))
    # Replay the archived XYZ additive fit to prove group identity and ordering.
    xyz_costs = {k: np.zeros(len(group), dtype=np.int64) for k, (i, group) in tasks.items()}
    for view in range(3):
        args = score.camera(pos, view, boxes, oblique)
        cache = {t: score.raster([t], *args) for t in all_faces}
        reference = score.samples(score.render(source, cache))
        for k, (i, group) in tasks.items():
            xyz_costs[k] += score.deltas(group, levels[i], cache, reference)
    targets = {}
    for k, (i, group) in tasks.items():
        row = q["results"][str(k)]
        targets[k] = len(levels[i]) - len(levels[k])
        require(row["target"] == len(levels[k]) and row["eligible"], "archived target")
        require(xyz_costs[k].tolist() == row["costs"], "XYZ cost replay")
        require(score.choose(group, xyz_costs[k], targets[k]) == row["chosen"], "XYZ choice replay")
    fitted = perf_counter()
    print("xyz replay seconds", fitted - start, flush=True)

    # View-independent geometric selector costs.
    tri_source, area_source, _ = triangle_arrays(pos, sorted(levels[0]))
    edges = np.stack([tri_source[:, 1] - tri_source[:, 0], tri_source[:, 2] - tri_source[:, 1],
                      tri_source[:, 0] - tri_source[:, 2]], axis=1)
    edge2 = np.einsum("smk,smk->s", edges, edges) / 3.0
    h2 = float((area_source * edge2).sum() / area_source.sum())
    costs = {k: {name: [] for name in SELECTORS} for k in tasks}
    for k, (i, group) in tasks.items():
        for a, b in group:
            row = operation_costs(pos, a, b, h2)
            for name in ("D", "N", "A", "C"):
                costs[k][name].append(row[name])
            costs[k]["U"].append(0.0)
        for name in SELECTORS:
            costs[k][name] = np.asarray(costs[k][name], dtype=np.float64)
    geometry_done = perf_counter()
    print("geometry seconds", geometry_done - fitted, "h2", h2, flush=True)

    choices = {}
    meshes = {}
    for k, (i, group) in tasks.items():
        choices[k], meshes[k] = {}, {}
        for name in SELECTORS:
            scaled = scale_costs(costs[k][name])
            chosen = score.choose(group, scaled, targets[k])
            require(chosen is not None, "infeasible selection")
            mesh = apply_choice(group, levels[i], chosen)
            require(len(mesh) == len(levels[k]) and pack.base.audit(sorted(mesh), pos) == rim,
                    "eligibility")
            choices[k][name] = chosen
            meshes[k][name] = mesh

    # Diagonal scoring views, stock replay, diagonal additive replay, diagnostics.
    diagonal_views = []
    for j in range(3, 11):
        args = score.camera(pos, j, [], oblique)
        cache = {t: score.raster([t], *args) for t in all_faces}
        reference = score.samples(score.render(source, cache))
        diagonal_views.append((cache, reference))
    diagonal_terms = {k: np.zeros(len(group), dtype=np.int64) for k, (i, group) in tasks.items()}
    results = {}
    for k, (i, group) in tasks.items():
        row = q["results"][str(k)]
        stock_views = [score.metrics(ref, score.samples(score.render(levels[k], cache)))
                       for cache, ref in diagonal_views]
        require(stock_views == row["stock"]["views"][3:], "stock replay")
        for cache, ref in diagonal_views:
            diagonal_terms[k] += score.deltas(group, levels[i], cache, ref)
        additive_choice = score.choose(group, diagonal_terms[k], targets[k])
        require(additive_choice == bucket["results"][str(k)]["choices"]["additive"],
                "diagonal additive replay")
        stock_surface = row["stock"]["surface"]
        entry = dict(target=len(levels[k]), stock=dict(
            views=stock_views, transfer=score.aggregate(stock_views), surface=stock_surface),
            selectors={}, diagnostic=dict(h2=h2, diagonalAdditiveChosen=additive_choice))
        diag_terms = diagonal_terms[k].astype(np.float64)
        entry["diagnostic"]["spearman"] = {}
        for name in SELECTORS:
            entry["diagnostic"]["spearman"][name] = spearman(costs[k][name], diag_terms)
        entry["diagnostic"]["spearman"]["XYZ"] = spearman(xyz_costs[k], diag_terms)
        for name in SELECTORS:
            mesh = meshes[k][name]
            views = [score.metrics(ref, score.samples(score.render(mesh, cache)))
                     for cache, ref in diagonal_views]
            transfer = score.aggregate(views)
            surface = cmp.surface_metrics((pos, sorted(source)), (pos, sorted(mesh)), 20000, 20261221)
            wins = sum(x["sse"] < y["sse"] for x, y in zip(views, stock_views))
            passed = (100 * transfer["sse"] <= 95 * entry["stock"]["transfer"]["sse"] and
                      wins >= 6 and transfer["ssim"] >= entry["stock"]["transfer"]["ssim"] and
                      transfer["grayFlip"] <= entry["stock"]["transfer"]["grayFlip"] and
                      transfer["xor"] <= entry["stock"]["transfer"]["xor"] and
                      surface["chamfer_l1_mean"] <= stock_surface["chamfer_l1_mean"] and
                      surface["normal_consistency_absdot"] >=
                      stock_surface["normal_consistency_absdot"])
            entry["selectors"][name] = dict(
                chosen=choices[k][name], costs=costs[k][name].tolist(), views=views,
                transfer=transfer, surface=surface, wins=wins, pass_gate=bool(passed),
                checks=dict(sse5=bool(100 * transfer["sse"] <= 95 * entry["stock"]["transfer"]["sse"]),
                            wins6=bool(wins >= 6),
                            ssim=bool(transfer["ssim"] >= entry["stock"]["transfer"]["ssim"]),
                            flip=bool(transfer["grayFlip"] <= entry["stock"]["transfer"]["grayFlip"]),
                            xor=bool(transfer["xor"] <= entry["stock"]["transfer"]["xor"]),
                            distance=bool(surface["chamfer_l1_mean"] <=
                                          stock_surface["chamfer_l1_mean"]),
                            normal=bool(surface["normal_consistency_absdot"] >=
                                        stock_surface["normal_consistency_absdot"])))
            print(k, name, entry["target"], "sse", transfer["sse"],
                  "stock", entry["stock"]["transfer"]["sse"], "wins", wins,
                  "pass", passed, flush=True)
        results[str(k)] = entry
    summary = {name: sum(results[str(k)]["selectors"][name]["pass_gate"] for k in tasks)
               for name in SELECTORS}
    print("summary passes", summary, flush=True)
    helpers = [SPEC, Path(__file__), pack.RESULT, pack.BINARY, pack.SPEC, Path(pack.__file__),
               score.RESULT, Path(score.__file__), BUCKET, SUPPORT, cmp.DIAGONALS,
               Path(cmp.__file__), Path(cmp.sh.__file__), pack.base.HERE / "gray_flip.py",
               pack.base.HERE / "cluster_decoder_surface_quality.py"]
    report = dict(protocol=sha256(SPEC), script=sha256(Path(__file__)), results=results,
                  summaryPasses=summary, h2=h2,
                  helpers={p.name: sha256(p) for p in helpers},
                  scipy=scipy.__version__, skimage=skimage.__version__,
                  fitSeconds=fitted - start, geometrySeconds=geometry_done - fitted)
    pack.base.save(RESULT, report, start)


if __name__ == "__main__":
    main()

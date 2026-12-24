"""Minimal preflight for equal-budget zero-sum cycle exchange (EBCE)."""
import json
import random
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import probe_endpoint_refinement as pe
import score_endpoint_refinement as score
from audit_endpoint_surface import Surface, directed
from probe_endpoint_second_asset import DIAGONALS, camera, read_obj
from probe_endpoint_fans import valid_group
from probe_refinement_support import require, sha256

ROOT = HERE.parents[1]
OUT = ROOT / "out"
ASSET = ROOT / "assets/models/torus/torus.obj"
RESULT = OUT / "equal-budget-cycle-exchange-v3-20261224.json"
TARGET = 768
FACE_SEEDS = tuple(range(1, 9))
VERTEX_SEEDS = tuple(range(101, 105))
MAX_SWAPS = 40


def make_variant(pos, faces, seed, shuffle_vertices):
    rng = random.Random(seed)
    order = list(range(len(faces)))
    rng.shuffle(order)
    if not shuffle_vertices:
        return pos, [faces[i] for i in order], None
    perm = list(range(len(pos)))
    rng.shuffle(perm)
    inv = [0] * len(perm)
    for i, p in enumerate(perm):
        inv[p] = i
    pos_v = pos[perm]
    faces_v = [tuple(inv[v] for v in faces[i]) for i in order]
    return pos_v, faces_v, perm


def snapshot(pos, faces, pos_v, faces_v, perm):
    del pos, faces
    response = pe.generate(pos_v, faces_v, [TARGET])[0]
    tri = np.asarray(response["indices"]).reshape(-1, 3).tolist()
    if perm is not None:
        tri = [[perm[j] for j in face] for face in tri]
    require(len(tri) == TARGET and response["outputTriangles"] == TARGET, "quota")
    return tri


def surface_pair(full, mesh, pos):
    cut = Surface(mesh, pos)
    forward = directed(full, cut)
    reverse = directed(cut, full)
    return dict(distance=(forward["distance"] + reverse["distance"]) / 2.0,
                normal=(forward["normal"] + reverse["normal"]) / 2.0,
                forward=forward, reverse=reverse)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    pos, faces0 = read_obj(ASSET)
    require(len(faces0) == 1152, "source faces")
    rim = pe.audit(faces0, pos)
    require(not rim, "closed source")
    source = set(map(pe.canonical, faces0))
    require(len(source) == 1152, "source set")

    ref_tri = snapshot(pos, faces0, pos, faces0, None)
    require(pe.audit(ref_tri, pos) == rim, "reference audit")
    ref_set = set(map(pe.canonical, ref_tri))
    require(len(ref_set) == TARGET, "reference faces")
    full = Surface(source, pos)
    ref_surface = surface_pair(full, ref_set, pos)

    report = dict(
        asset=dict(path=ASSET.relative_to(ROOT).as_posix(), sha256=sha256(ASSET)),
        targetFaces=TARGET,
        script=sha256(Path(__file__)),
        helpers={Path(pe.HELPER).name: sha256(pe.HELPER),
                 Path(pe.MODULE).name: sha256(pe.MODULE)},
        referenceSurface=ref_surface,
        variants=[],
        swaps=[],
        totals=dict(variants=0, distinct=0, eligiblePairs=0, failedPairs=0,
                    strictEligiblePairs=0, sectorRescued=0, zeroSavingValid=0,
                    zeroSumPairs=0, testedSwaps=0,
                    legalSwaps=0, geometryNonInferior=0, imageImproved=0,
                    jointPass=0),
    )

    variants = ([(f"face-{seed}", seed, False) for seed in FACE_SEEDS] +
                [(f"vertex-{seed}", seed, True) for seed in VERTEX_SEEDS])
    alt_groups = []
    for label, seed, shuffle_vertices in variants:
        pos_v, faces_v, perm = make_variant(pos, faces0, seed, shuffle_vertices)
        tri = snapshot(pos, faces0, pos_v, faces_v, perm)
        require(pe.audit(tri, pos) == rim, "alternate audit")
        alt_set = set(map(pe.canonical, tri))
        require(len(alt_set) == TARGET, "alternate faces")
        changed = len(alt_set - ref_set)
        distinct = alt_set != ref_set
        entry = dict(label=label, seed=seed, shuffleVertices=shuffle_vertices,
                     distinct=bool(distinct), changed=changed)
        report["totals"]["variants"] += 1
        report["totals"]["distinct"] += int(distinct)
        if not distinct:
            report["variants"].append(entry)
            print(label, "identical", flush=True)
            continue

        parts, edge_peak = pe.components(ref_set, alt_set)
        analysis = pe.analyze(ref_set, alt_set)
        entry.update(analysis)
        entry["edgePeak"] = edge_peak
        report["totals"]["strictEligiblePairs"] += int(analysis["eligible"])
        zero_saving, positive, negative = [], [], []
        rim_failed = over128 = strict_failed = rescued = 0
        for a, b in parts:
            saving = len(a) - len(b)
            da, db = pe.disk(a), pe.disk(b)
            strict_ok = bool(da is not None and db is not None and da == db)
            sector_ok = bool(valid_group(a, b))
            if not strict_ok:
                strict_failed += 1
            if sector_ok and not strict_ok:
                rescued += 1
            if not sector_ok:
                rim_failed += 1
                continue
            if max(len(a), len(b)) > 128:
                over128 += 1
                continue
            if saving == 0:
                zero_saving.append((a, b))
                report["totals"]["zeroSavingValid"] += 1
            elif saving > 0:
                positive.append((saving, a, b))
            else:
                negative.append((saving, a, b))
        pair_count = sum(1 for sp, _, _ in positive for sn, _, _ in negative if sp + sn == 0)
        entry.update(zeroSaving=len(zero_saving), positiveGroups=len(positive),
                     negativeGroups=len(negative), strictFailed=strict_failed,
                     rimFailed=rim_failed, over128Groups=over128,
                     sectorRescued=rescued, sectorEligible=bool(
                         rim_failed == 0 and over128 == 0),
                     zeroSumPairs=pair_count)
        entry["strictEligible"] = bool(analysis["eligible"])
        entry["eligible"] = entry["sectorEligible"]
        report["totals"]["eligiblePairs"] += int(entry["sectorEligible"])
        report["totals"]["failedPairs"] += int(not entry["sectorEligible"])
        report["totals"]["sectorRescued"] += rescued
        report["totals"]["zeroSumPairs"] += pair_count
        alt_groups.append((entry, zero_saving, positive, negative))
        report["variants"].append(entry)
        print(label, "distinct", distinct, "changed", changed, "groups", analysis["groups"],
              "rimFailed", rim_failed, "over128", over128, "rescued", rescued,
              "zeroSaving", len(zero_saving), "zeroSumPairs", pair_count, flush=True)

    candidates = []
    for entry, zero_saving, positive, negative in alt_groups:
        for a, b in zero_saving:
            candidates.append(("zero", entry["label"], [(a, b)]))
        for sp, a_pos, b_pos in positive:
            for sn, a_neg, b_neg in negative:
                if sp + sn == 0:
                    candidates.append(("pair", entry["label"], [(a_pos, b_pos), (a_neg, b_neg)]))
    candidates.sort(key=lambda item: sum(max(len(a), len(b)) for a, b in item[2]))
    report["candidateSwaps"] = len(candidates)
    report["testedSwapCap"] = MAX_SWAPS
    selected = candidates[:MAX_SWAPS]

    survivors = []
    for kind, label, pairs in selected:
        mesh = ref_set.copy()
        legal = True
        for a, b in pairs:
            if not mesh.issuperset(a) or not mesh.isdisjoint(b):
                legal = False
                break
            mesh.difference_update(a)
            mesh.update(b)
        report["totals"]["testedSwaps"] += 1
        if not legal or len(mesh) != TARGET:
            continue
        try:
            border = pe.audit(sorted(mesh), pos)
        except AssertionError:
            continue
        if border != rim:
            continue
        report["totals"]["legalSwaps"] += 1
        surf = surface_pair(full, mesh, pos)
        geometry_ok = bool(surf["distance"] <= ref_surface["distance"] + 1e-12 and
                           surf["normal"] >= ref_surface["normal"] - 1e-12)
        row = dict(kind=kind, variant=label, pairs=len(pairs),
                   groupSizes=[[len(a), len(b)] for a, b in pairs],
                   surface=surf, referenceDistance=ref_surface["distance"],
                   referenceNormal=ref_surface["normal"],
                   geometryNonInferior=geometry_ok, views=[])
        report["totals"]["geometryNonInferior"] += int(geometry_ok)
        report["swaps"].append(row)
        if geometry_ok:
            survivors.append((row, mesh))

    if survivors:
        need = set(source) | set(ref_set)
        for _, mesh in survivors:
            need |= mesh
        for v, signs in enumerate(DIAGONALS):
            xyz, proj, box = camera(pos, signs)
            cache = {t: score.raster([t], xyz, proj, box) for t in need}
            reference = score.samples(score.render(source, cache))
            ref_image = score.metrics(reference, score.samples(score.render(ref_set, cache)))
            for row, mesh in survivors:
                image = score.metrics(reference, score.samples(score.render(mesh, cache)))
                view = dict(view=v, signs=list(signs), image=image, refImage=ref_image,
                            sseChangePercent=100.0 * image["sse"] / ref_image["sse"] - 100.0)
                view["strictSSE"] = bool(image["sse"] < ref_image["sse"])
                view["otherImageOkay"] = bool(
                    image["ssim"] >= ref_image["ssim"] and
                    image["grayFlip"] <= ref_image["grayFlip"] and
                    image["xor"] <= ref_image["xor"])
                row["views"].append(view)
                row["viewWins"] = row.get("viewWins", 0) + int(view["strictSSE"])
                row["allChecks"] = row.get("allChecks", 0) + int(
                    view["strictSSE"] and view["otherImageOkay"])
        for row, _ in survivors:
            row["meanSSEChangePercent"] = float(np.mean(
                [view["sseChangePercent"] for view in row["views"]]))
            row["imageBetter"] = bool(row.get("allChecks", 0) > 0)
            img_sum = sum(view["image"]["sse"] for view in row["views"])
            ref_sum = sum(view["refImage"]["sse"] for view in row["views"])
            row["staticPooledSSEChangePercent"] = 100.0 * img_sum / ref_sum - 100.0
            row["allViewsNonRegressing"] = bool(all(
                view["image"]["sse"] <= view["refImage"]["sse"] and
                view["otherImageOkay"] for view in row["views"]))
            report["totals"]["imageImproved"] += int(row["imageBetter"])
            report["totals"]["jointPass"] += int(row["geometryNonInferior"] and
                                                   row["imageBetter"])
            print("swap", row["variant"], row["kind"], row["groupSizes"],
                  "dist", round(row["surface"]["distance"], 7),
                  "N", round(row["surface"]["normal"], 6),
                  "wins", row.get("viewWins", 0), "allChecks", row.get("allChecks", 0),
                  "mean%", round(row["meanSSEChangePercent"], 2), flush=True)

    non_regressing = sum(
        int(row["staticPooledSSEChangePercent"] < 0.0 and row["allViewsNonRegressing"])
        for row, _ in survivors)
    oracle_img = oracle_ref = 0
    oracle_views = 0
    if survivors:
        for v in range(len(DIAGONALS)):
            ref_sse = survivors[0][0]["views"][v]["refImage"]["sse"]
            best = ref_sse
            for row, _ in survivors:
                if row["views"][v]["otherImageOkay"]:
                    best = min(best, row["views"][v]["image"]["sse"])
            oracle_img += best
            oracle_ref += ref_sse
            oracle_views += int(best < ref_sse)
    oracle_pct = 100.0 * oracle_img / oracle_ref - 100.0 if oracle_ref else 0.0
    gate = dict(
        distinctAlternates=report["totals"]["distinct"] == report["totals"]["variants"],
        anyEligiblePair=report["totals"]["eligiblePairs"] > 0,
        allPairsEligible=report["totals"]["eligiblePairs"] == report["totals"]["distinct"],
        geometryFeasible=report["totals"]["geometryNonInferior"] > 0,
        staticNonRegressingGain=non_regressing > 0,
        perViewOracleSSEChangePercent=oracle_pct,
        perViewOracleImprovedViews=oracle_views,
    )
    gate["passAll"] = bool(gate["distinctAlternates"] and gate["allPairsEligible"] and
                           gate["geometryFeasible"] and gate["staticNonRegressingGain"])

    report.update(
        gate=gate,
        seconds=perf_counter() - start,
        python=sys.version,
        numpy=np.__version__,
        psutil=psutil.__version__,
    )
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False, indent=1)
    print("totals", report["totals"], "gate", report["gate"],
          "seconds", round(report["seconds"], 2), flush=True)


if __name__ == "__main__":
    main()

"""Probe whether the commuting-exchange decomposition extends below 50% faces."""
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_endpoint_refinement as pe
import pack_endpoint_refinement as pack
from probe_endpoint_second_asset import ROOT, read_obj
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
RESULT = pack.base.OUT / "endpoint-lower-budget-20261231.json"
MONKEY_STEP = 30
MONKEY_TARGETS = [7872 - MONKEY_STEP * i for i in range(132)]


def valid_levels(positions, source, rim, targets, step):
    raw = pe.generate(positions, source, targets)
    levels, failures = {}, {}
    for i, (target, response) in enumerate(zip(targets, raw, strict=True)):
        tri = np.asarray(response["indices"]).reshape(-1, 3).tolist()
        try:
            require(len(tri) == target and response["outputTriangles"] == target, "quota")
            require(pe.audit(tri, positions) == rim, "audit")
            levels[i] = set(map(pe.canonical, tri))
        except Exception as error:
            failures[i] = str(error)
    return levels, failures


def consecutive_pairs(levels, step_faces, max_gap=2):
    keys = sorted(levels)
    rows = []
    for a, b in zip(keys, keys[1:]):
        if b - a > max_gap:
            continue
        pair = pe.analyze(levels[a], levels[b])
        rows.append(dict(fine=a, coarse=b, faceDelta=step_faces * (b - a),
                         peak=pair["peak"], failedDisks=pair["failedDisks"],
                         eligible=bool(pair["peak"] <= 128 and pair["failedDisks"] == 0)))
    return rows


def monkey_section(start):
    prior, pos, rim, levels = pack.fan.get_levels()
    positions, source, _ = pe.prepare()
    lv, failures = valid_levels(positions, source, rim, MONKEY_TARGETS, MONKEY_STEP)
    keys = sorted(lv)
    valid_prefix = 0
    while valid_prefix in lv:
        valid_prefix += 1
    reason = dict()
    for text in failures.values():
        reason[text] = reason.get(text, 0) + 1
    # Consecutive-index transitions inside each valid run.
    runs = []
    start_idx = keys[0]
    for a, b in zip(keys, keys[1:] + [None]):
        if b is None or b != a + 1:
            runs.append((start_idx, a))
            start_idx = b
    run_rows = []
    for lo, hi in runs:
        sub = {k: lv[k] for k in range(lo, hi + 1)}
        pairs = consecutive_pairs(sub, MONKEY_STEP, max_gap=1)
        run_rows.append(dict(first=lo, last=hi, targets=[MONKEY_TARGETS[lo], MONKEY_TARGETS[hi]],
                             faces=[len(lv[lo]), len(lv[hi])], transitions=len(pairs),
                             eligible=sum(p["eligible"] for p in pairs),
                             maxPeak=max((p["peak"] for p in pairs), default=0)))
    # Bridging attempts across the failure band.
    bridges = []
    boundary = [k for k in keys if k <= valid_prefix - 1][-1:]
    below = [k for k in keys if k > valid_prefix - 1]
    for a in boundary:
        for b in below[:12]:
            pair = pe.analyze(lv[a], lv[b])
            bridges.append(dict(fine=a, coarse=b, fineFaces=len(lv[a]),
                                coarseFaces=len(lv[b]), peak=pair["peak"],
                                failedDisks=pair["failedDisks"],
                                eligible=bool(pair["peak"] <= 128 and
                                              pair["failedDisks"] == 0)))
    print("monkey valid", len(lv), "of", len(MONKEY_TARGETS), "fail reasons", reason,
          "runs", [(r["first"], r["last"], r["transitions"], r["eligible"]) for r in run_rows],
          flush=True)
    return dict(levels=len(MONKEY_TARGETS), valid=sorted(keys), failures=failures,
                failReasons=reason, runs=run_rows, bridges=bridges, step=MONKEY_STEP,
                seconds=perf_counter() - start)


def second_asset_section(start):
    out = {}
    for name, relative in (("torus", "assets/models/torus/torus.obj"),
                           ("rounded_cube", "assets/models/rounded_cube/rounded_cube.obj")):
        pos, faces0 = read_obj(ROOT / relative)
        faces = len(faces0)
        rim = pe.audit(faces0, pos)
        step0 = (faces // 2) // 16
        step0 -= step0 % 2
        top = faces - 16 * step0
        step2 = (top // 2) // 16
        step2 -= step2 % 2
        targets = [top - step2 * i for i in range(1, 17)]
        lv, failures = valid_levels(pos, faces0, rim, [top] + targets, step2)
        pairs = consecutive_pairs(lv, step2, max_gap=1)
        out[name] = dict(topFaces=top, step=step2, targets=[top] + targets,
                         valid=len(lv), failures=len(failures),
                         transitions=len(pairs),
                         eligible=sum(p["eligible"] for p in pairs),
                         maxPeak=max((p["peak"] for p in pairs), default=0),
                         minFaces=targets[-1])
        print(name, out[name], flush=True)
    return dict(assets=out, seconds=perf_counter() - start)


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    report = dict(monkey=monkey_section(start), secondAssets=second_asset_section(start),
                  seconds=perf_counter() - start,
                  python=sys.version, numpy=np.__version__, psutil=psutil.__version__)
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print("seconds", round(report["seconds"], 1), flush=True)


if __name__ == "__main__":
    main()

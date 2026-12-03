#!/usr/bin/env python3
"""Recompute training choices, interactions, and held-out image gates from pixels."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

import numpy as np
from flip_evaluator import evaluate as flip_evaluate

from audit_base_cut_quota_scores import check_log, psnr, read
from audit_base_cut_scores import ROOT, digest, load

BASE = "certified_partition"
ALTS = ("facing_seam", "visible_seam")
ARM = "render_scored_seam"
TRAIN = tuple(range(0, 12, 2))
TEST = tuple(range(1, 12, 2))
METRICS = ("psnr_db", "ldr_flip")


def sse(references, run):
    return math.fsum(int(np.square(image - load(run["images"][i])).sum(dtype=np.int64))
                     for i, image in references.items())


def flip(reference, candidate):
    paths = [str(ROOT / row["path"].removeprefix("/mnt/e/ManyMesh/")) for row in (reference, candidate)]
    _, mean, _ = flip_evaluate(*paths, "LDR", inputsRGB=True, applyMagma=False,
                              computeMeanError=True, parameters={"ppd": 67.0})
    return float(mean)


def audit_asset(row, geom, atlas, base, proxy):
    if (row["faces"] != geom["faces"] or row["faces"] != base["faces"] or row["faces"] != proxy["faces"]
            or row["group"] != geom["group"] or row["group"] != base["group"] or row["group"] != proxy["group"]):
        raise ValueError("Scored model does not match the archived geometry and budgets")
    refs = {r["distance"]: r for r in atlas["runs"] if r["arm"] == "reference_full"}
    near = min(refs)
    ref = refs[near]
    training = {i: load(ref["images"][i]) for i in TRAIN}
    base_runs = {r["distance"]: r for r in base["runs"]}
    proxy_runs = {(r["distance"], r["arm"]): r for r in proxy["runs"]}
    check_log(base_runs[near], ref)
    base_sse = sse(training, base_runs[near])
    seen = {geom["replay_sha256"][f"{BASE}.obj"]: (None, base_sse)}
    predicted = base_sse
    for pair, planned in zip(row["selection"], geom["candidates"], strict=True):
        if any(pair[k] != v for k, v in planned.items()):
            raise ValueError("Captured pair does not match its preflight")
        values = {BASE: base_sse}
        if pair["choices"][BASE]["rgb_sse"] != base_sse:
            raise ValueError("Archived training SSE changed")
        for arm in ALTS:
            choice = pair["choices"][arm]
            key = geom["obj_sha256"][f"{pair['label']}_{arm}.obj"]
            if key != choice["obj_sha256"]:
                raise ValueError("Training OBJ hash changed")
            run = choice["capture"]
            if key not in seen:
                path = Path(run["command"][-1].removeprefix("/mnt/e/ManyMesh/"))
                if digest(ROOT / path) != key:
                    raise ValueError("Render command did not load the frozen candidate")
                check_log(run, ref)
                seen[key] = (run, sse(training, run))
            stored, value = seen[key]
            if stored != run or value != choice["rgb_sse"]:
                raise ValueError("Choice does not reproduce from its six training frames")
            values[arm] = value
        selected = min((BASE, *ALTS), key=values.__getitem__)
        if selected != pair["chosen"]:
            raise ValueError("Training selection differs from the frozen loss rule")
        predicted += values[selected] - base_sse
    if row["training_captures"] != len(seen) - 1:
        raise ValueError("Incorrect unique training capture count")
    result_runs = {r["distance"]: r for r in row["test_captures"]}
    views = {(r["distance"], r["view"]): r["scores"] for r in row["test_views"]}
    if len(result_runs) != 2 or views.keys() != {(d, i) for d in refs for i in TEST}:
        raise ValueError("Held-out camera list changed")
    actual_training = sse(training, result_runs[near])
    values = defaultdict(list)
    maximum = dict.fromkeys(METRICS, 0.0)
    for d, ref in refs.items():
        arms = {BASE: base_runs[d], ARM: result_runs[d], **{a: proxy_runs[d, a] for a in ALTS}}
        for name, run in arms.items():
            check_log(run, ref)
            if name == ARM:
                chosen_file = Path(run["command"][-1].removeprefix("/mnt/e/ManyMesh/"))
                if digest(ROOT / chosen_file) != row["obj_sha256"][f"{ARM}.obj"]:
                    raise ValueError("Held-out renderer used a different composed mesh")
        for i in TEST:
            image = load(ref["images"][i])
            for name, run in arms.items():
                frame = run["images"][i]
                for metric, value in zip(METRICS, (psnr(image, frame), flip(ref["images"][i], frame)), strict=True):
                    maximum[metric] = max(maximum[metric], abs(value - views[d, i][name][metric]))
                    values[name, metric].append(value)
    stats = {name: {m: math.fsum(values[name, m]) / len(values[name, m]) for m in METRICS}
             for name in (BASE, *ALTS, ARM)}
    return {"asset": row["asset"], "unique_training_frames": 6 * (len(seen) - 1),
            "held_out_frames": 12, "max_metric_errors": maximum, "base_train_sse": base_sse,
            "additive_train_sse_prediction": predicted, "composed_train_sse": actual_training,
            "held_out_metrics": stats}


def audit_effect(rows, audited, control, metric, expected):
    groups = defaultdict(list)
    for row, evidence in zip(rows, audited, strict=True):
        values = evidence["held_out_metrics"]
        groups[row["group"]].append(values[ARM][metric] - values[control][metric])
    values = np.asarray([math.fsum(g) / len(g) for g in groups.values()])
    indices = np.random.default_rng(20261214).integers(len(values), size=(20_000, len(values)))
    interval = np.quantile(values[indices].mean(axis=1), [0.025, 0.975])
    if abs(values.mean() - expected["mean"]) > 1e-9 or not np.allclose(interval, expected["ci95_percentile"], atol=1e-9, rtol=0):
        raise ValueError(f"Held-out grouped interval did not reproduce: {control} {metric}")
    return {"mean": float(values.mean()), "ci95_percentile": interval.tolist()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    paths = (tools / "operator_floor_decomposition_20261201.json",
             tools / "base_cut_bc12_scores_20261203.json", tools / "base_cut_bc13_scores_20261203.json")
    score = read(args.scores)
    if (score["status"] != "complete" or score["geometry_sha256"] != digest(args.geometry)
            or [score[k] for k in ("atlas_sha256", "bc12_scores_sha256", "bc13_scores_sha256")] != [digest(p) for p in paths]):
        raise ValueError("Score and geometry lineage do not match")
    maps = [{r["asset"]: r for r in read(path)["assets"]} for path in (args.geometry, *paths)]
    if len(score["assets"]) != 11 or {a["asset"] for a in score["assets"]} != maps[0].keys():
        raise ValueError("Scored model set differs from frozen geometry")
    audited = [audit_asset(row, *(m[row["asset"]] for m in maps)) for row in score["assets"]]
    errors = {m: max(r["max_metric_errors"][m] for r in audited) for m in METRICS}
    if any(value > 1e-9 for value in errors.values()):
        raise ValueError(f"Raw held-out image metrics disagree with scored data: {errors}")
    effects = {control: {m: audit_effect(score["assets"], audited, control, m, score["effects"][control][m])
                         for m in METRICS} for control in (BASE, *ALTS)}
    passed = all(d["psnr_db"]["ci95_percentile"][0] > 0.5 and d["ldr_flip"]["ci95_percentile"][1] < 0
                 for d in effects.values())
    if score["decision"] != ("quality_gate_passed" if passed else "quality_gate_failed"):
        raise ValueError("Recomputed image metrics disagree with the frozen gate decision")
    receipt = {"status": "pass", "score_sha256": digest(args.scores), "script_sha256": digest(Path(__file__)),
               "training_frames": sum(r["unique_training_frames"] for r in audited),
               "held_out_frames": sum(r["held_out_frames"] for r in audited), "max_metric_errors": errors,
               "effects": effects, "assets": audited}
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(receipt["training_frames"], "training and", receipt["held_out_frames"], "held-out candidate frames verified", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Cheap rank falsification gate for Normal-Cycle Varifold Transport (NCVT).

This does not build a simplifier or render images. It computes an
area-weighted position-normal kernel discrepancy for every exchange group on
the frozen Monkey trace and compares its per-budget ranking with the archived
linear eight-oblique-view diagonal SSE coefficients.
"""

import hashlib
import json
import math
from pathlib import Path
import platform
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import pack_endpoint_refinement as pack
import score_endpoint_refinement as score
from probe_refinement_support import require, sha256
from screen_endpoint_geometric_selection import (
    scale_costs, spearman, triangle_arrays,
)

CARD = HERE / "NORMAL_CYCLE_VARIFOLD_TRANSPORT_CANDIDATE_CARD_20261224.md"
RESULT = pack.base.OUT / "normal-cycle-varifold-exchange-20261224.json"
BUCKET = pack.base.OUT / "endpoint-bucket-20261221.json"
BASELINE = pack.base.OUT / "endpoint-geometric-selection-20261226.json"


def kernel_matrix(centers_a, normals_a, centers_b, normals_b, sigma_x, sigma_n):
    distance_sq = np.sum(
        (centers_a[:, None, :] - centers_b[None, :, :]) ** 2, axis=2)
    normal_dot = np.einsum("ik,jk->ij", normals_a, normals_b)
    normal_distance = np.maximum(0.0, 1.0 - normal_dot)
    return (
        np.exp(-distance_sq / (2.0 * sigma_x * sigma_x)) *
        np.exp(-normal_distance / (sigma_n * sigma_n)))


def varifold_squared(a, b, pos, sigma_x, sigma_n):
    tri_a, area_a, normal_a = triangle_arrays(pos, sorted(a))
    tri_b, area_b, normal_b = triangle_arrays(pos, sorted(b))
    center_a = tri_a.mean(axis=1)
    center_b = tri_b.mean(axis=1)
    k_aa = kernel_matrix(center_a, normal_a, center_a, normal_a, sigma_x, sigma_n)
    k_ab = kernel_matrix(center_a, normal_a, center_b, normal_b, sigma_x, sigma_n)
    k_bb = kernel_matrix(center_b, normal_b, center_b, normal_b, sigma_x, sigma_n)
    value = (
        float(area_a @ k_aa @ area_a) +
        float(area_b @ k_bb @ area_b) -
        2.0 * float(area_a @ k_ab @ area_b))
    return value


def source_edge_median(pos, source_faces):
    edges = set()
    for a, b, c in source_faces:
        for u, v in ((a, b), (b, c), (c, a)):
            edges.add((min(int(u), int(v)), max(int(u), int(v))))
    lengths = [
        float(np.linalg.norm(pos[u] - pos[v])) for u, v in edges
    ]
    return float(np.median(lengths))


def main():
    start = time.perf_counter()
    require(not RESULT.exists(), "output receipt is create-only")
    prior, pos, rim, levels = pack.fan.get_levels()
    packed = json.loads(pack.RESULT.read_text())
    require(packed["binary"] == sha256(pack.BINARY) and
            packed["script"] == sha256(Path(pack.__file__)), "stream identity")
    coarse, source, events, _ = pack.decode(pack.BINARY.read_bytes())
    require(source == levels[0] and coarse == levels[16], "stream ends")
    bucket = json.loads(BUCKET.read_text())
    baseline = json.loads(BASELINE.read_text())
    path = packed["path"]
    tasks = {}
    for stage, (i, j) in enumerate(zip(path, path[1:])):
        if j - i <= 1:
            continue
        k = (i + j) // 2
        group = [(a, b) for s, a, b in events if s == stage]
        tasks[k] = (i, group)
    require(list(tasks) == [1, 3, 6, 9, 13], "budget grid")
    require(sum(len(group) for _, group in tasks.values()) == 1709,
            "unexpected exchange group count")

    sigma_x = source_edge_median(pos, levels[0])
    sigma_n = 0.5
    all_costs = {}
    rank_rows = {}
    for k, (fine_index, group) in tasks.items():
        bucket_row = bucket["results"][str(k)]
        require(len(bucket_row["weights"]) == len(group), "weight count")
        linear = np.zeros(len(group), dtype=np.float64)
        for key, value in bucket_row["terms"]:
            if len(key) == 1:
                linear[key[0]] += float(value)
        costs = np.empty(len(group), dtype=np.float64)
        negative = 0
        for index, (a, b) in enumerate(group):
            value = varifold_squared(a, b, pos, sigma_x, sigma_n)
            if value < -1e-10:
                negative += 1
            costs[index] = math.sqrt(max(0.0, value))
        require(negative == 0, f"negative kernel norm on budget {k}")
        all_costs[k] = costs
        rho = spearman(costs, linear)
        require(rho is not None, "undefined rank correlation")
        baselines = baseline["results"][str(k)]["diagnostic"]["spearman"]
        rank_rows[str(k)] = {
            "groups": len(group),
            "ncvtSpearman": rho,
            "baselineSpearman": baselines,
            "beatsD": rho > baselines["D"],
            "beatsN": rho > baselines["N"],
            "beatsXYZ": rho > baselines["XYZ"],
            "costMin": float(costs.min()),
            "costMax": float(costs.max()),
            "costMean": float(costs.mean()),
        }
        print(k, len(group), round(rho, 6), "D", round(baselines["D"], 6),
              "XYZ", round(baselines["XYZ"], 6), flush=True)

    # Compare cost construction time to the archived geometry-selector run.
    cost_seconds = time.perf_counter() - start
    geometry_seconds = float(baseline["geometrySeconds"])
    mean_rho = float(np.mean([rank_rows[str(k)]["ncvtSpearman"] for k in tasks]))
    beats_d = sum(rank_rows[str(k)]["beatsD"] for k in tasks)
    beats_xyz = sum(rank_rows[str(k)]["beatsXYZ"] for k in tasks)
    runtime_ok = cost_seconds <= 5.0 * geometry_seconds
    rank_pass = mean_rho > 0.35 and beats_d >= 4 and beats_xyz >= 3
    pass_gate = rank_pass and runtime_ok
    report = {
        "scope": "exposed Monkey exchange trace; rank gate only; no selection or rendering",
        "candidateCard": str(CARD.relative_to(ROOT)),
        "cardSha256": sha256(CARD),
        "scriptSha256": sha256(Path(__file__)),
        "inputs": {
            "bucket": str(BUCKET.relative_to(ROOT)),
            "bucketSha256": sha256(BUCKET),
            "baseline": str(BASELINE.relative_to(ROOT)),
            "baselineSha256": sha256(BASELINE),
            "streamBinary": str(pack.BINARY.relative_to(ROOT)),
            "streamBinarySha256": sha256(pack.BINARY),
        },
        "settings": {
            "kernel": "exp(-||x-y||^2/(2 sigma_x^2)) * exp(-(1-n.m)/sigma_n^2)",
            "massWeighting": "unnormalized area A_f",
            "sigmaX": sigma_x,
            "sigmaNSquared": sigma_n * sigma_n,
            "sourceFaceCount": len(levels[0]),
        },
        "rankRows": rank_rows,
        "summary": {
            "meanSpearman": mean_rho,
            "budgetsBeatingD": beats_d,
            "budgetsBeatingXYZ": beats_xyz,
            "meanBaselineSpearman": {
                name: float(np.mean([
                    rank_rows[str(k)]["baselineSpearman"][name] for k in tasks
                ])) for name in ("D", "N", "A", "C", "XYZ")
            },
            "costSeconds": cost_seconds,
            "archivedGeometrySeconds": geometry_seconds,
            "runtimeLimitSeconds": 5.0 * geometry_seconds,
            "runtimeOk": runtime_ok,
            "rankPass": rank_pass,
            "pass": pass_gate,
            "decision": "open_local_simplifier_prototype" if pass_gate else "close_metric",
        },
        "runtimeSeconds": time.perf_counter() - start,
        "platform": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "system": platform.platform(),
        },
    }
    with RESULT.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps({
        "receipt": str(RESULT),
        "meanSpearman": mean_rho,
        "beatsD": beats_d,
        "beatsXYZ": beats_xyz,
        "costSeconds": cost_seconds,
        "runtimeOk": runtime_ok,
        "pass": pass_gate,
        "decision": report["summary"]["decision"],
    }, indent=2))


if __name__ == "__main__":
    main()

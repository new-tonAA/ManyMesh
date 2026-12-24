#!/usr/bin/env python3
"""Algebraic prototype for a Refinable Seam Spline Complex (RSSC)."""

import argparse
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

from probe_refinement_support import require, sha256

CARD = HERE / "REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md"
RESULT = ROOT / "out" / "rssc-seam-spline-20261224.json"
DEGREE = 3
CONTROL_COUNT = 12
LEVEL_COUNT = 3
DENSE_SAMPLES = 2048
RANDOM_SAMPLES = 512
SEED = 20261224


def knot_vector(control_count, degree):
    internal_count = control_count - degree - 1
    require(internal_count >= 0, "invalid control count")
    internal = np.arange(1, internal_count + 1, dtype=np.float64) / (internal_count + 1)
    knots = np.concatenate([
        np.zeros(degree + 1, dtype=np.float64),
        internal,
        np.ones(degree + 1, dtype=np.float64),
    ])
    require(len(knots) == control_count + degree + 1, "knot count")
    return knots


def seam_control_points(control_count):
    index = np.arange(control_count, dtype=np.float64)
    phase = 2.0 * np.pi * index / control_count
    return np.column_stack([
        1.0 + 0.25 * np.cos(phase),
        0.22 * np.sin(phase),
        0.35 * np.sin(2.0 * phase) + 0.08 * phase,
    ])


def find_span(knots, control_count, degree, parameter):
    if parameter >= knots[control_count]:
        return control_count - 1
    if parameter <= knots[degree]:
        return degree
    low = degree
    high = control_count
    middle = (low + high) // 2
    while parameter < knots[middle] or parameter >= knots[middle + 1]:
        if parameter < knots[middle]:
            high = middle
        else:
            low = middle
        middle = (low + high) // 2
    return middle


def de_boor(knots, control, degree, parameter):
    control_count = len(control)
    span = find_span(knots, control_count, degree, parameter)
    points = [control[span - degree + offset].copy() for offset in range(degree + 1)]
    for order in range(1, degree + 1):
        for offset in range(degree, order - 1, -1):
            index = span - degree + offset
            denominator = knots[index + degree - order + 1] - knots[index]
            alpha = 0.0 if denominator <= 0.0 else (
                (parameter - knots[index]) / denominator)
            points[offset] = (1.0 - alpha) * points[offset - 1] + alpha * points[offset]
    return points[degree]


def insert_knot(knots, control, degree, parameter):
    control_count = len(control)
    span = find_span(knots, control_count, degree, parameter)
    require(knots[span] < parameter < knots[span + 1], "strictly new knot")
    new_control = np.zeros((control_count + 1, 3), dtype=np.float64)
    for index in range(control_count + 1):
        if index <= span - degree:
            new_control[index] = control[index]
        elif index <= span:
            denominator = knots[index + degree] - knots[index]
            alpha = 0.0 if denominator <= 0.0 else (
                (parameter - knots[index]) / denominator)
            new_control[index] = ((1.0 - alpha) * control[index - 1] +
                                  alpha * control[index])
        else:
            new_control[index] = control[index - 1]
    new_knots = np.concatenate([
        knots[:span + 1],
        np.asarray([parameter], dtype=np.float64),
        knots[span + 1:],
    ])
    return new_knots, new_control


def refine_knots(knots, control, degree, parameters):
    current_knots = knots.copy()
    current_control = control.copy()
    for parameter in sorted(float(value) for value in parameters):
        if np.any(np.abs(current_knots - parameter) <= 1e-13):
            continue
        current_knots, current_control = insert_knot(
            current_knots, current_control, degree, parameter)
    return current_knots, current_control


def unique_knots(knots):
    result = [float(knots[0])]
    for value in knots[1:]:
        if abs(float(value) - result[-1]) > 1e-13:
            result.append(float(value))
    return np.asarray(result, dtype=np.float64)


def midpoint_refinement(knots):
    values = unique_knots(knots)
    return 0.5 * (values[:-1] + values[1:])


def evaluate_curve(knots, control, parameters, degree=DEGREE):
    return np.asarray([de_boor(knots, control, degree, float(value))
                       for value in parameters], dtype=np.float64)


def point_to_polyline_max(points, polyline):
    points = np.asarray(points, dtype=np.float64)
    polyline = np.asarray(polyline, dtype=np.float64)
    starts = polyline[:-1]
    ends = polyline[1:]
    directions = ends - starts
    lengths_sq = np.einsum("ij,ij->i", directions, directions)
    max_distance = 0.0
    for point in points:
        deltas = point[None, :] - starts
        projections = np.einsum("ij,ij->i", deltas, directions) / np.maximum(
            lengths_sq, 1e-30)
        t = np.clip(projections, 0.0, 1.0)
        closest = starts + t[:, None] * directions
        distances = np.linalg.norm(point[None, :] - closest, axis=1)
        max_distance = max(max_distance, float(distances.min()))
    return max_distance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULT)
    args = parser.parse_args()
    start = time.perf_counter()
    require(not args.output.exists(), "output receipt is create-only")
    base_knots = knot_vector(CONTROL_COUNT, DEGREE)
    base_control = seam_control_points(CONTROL_COUNT)
    dense_parameters = np.linspace(0.0, 1.0, DENSE_SAMPLES)
    dense_curve = evaluate_curve(base_knots, base_control, dense_parameters)
    rng = np.random.default_rng(SEED)
    random_parameters = np.sort(rng.uniform(0.0, 1.0, RANDOM_SAMPLES))
    random_parameters[0] = 0.0
    random_parameters[-1] = 1.0
    levels = []
    current_knots = base_knots.copy()
    current_control = base_control.copy()
    for level in range(LEVEL_COUNT):
        unique = unique_knots(current_knots)
        samples = evaluate_curve(current_knots, current_control, unique)
        approximation_error = point_to_polyline_max(dense_curve, samples)
        levels.append({
            "level": level,
            "controlPoints": int(len(current_control)),
            "uniqueKnots": int(len(unique)),
            "seamVertices": int(len(samples)),
            "seamEdges": int(len(samples) - 1),
            "approximationMaxError": approximation_error,
            "sampleStart": samples[0].tolist(),
            "sampleEnd": samples[-1].tolist(),
            "knots": unique.tolist(),
        })
        if level + 1 < LEVEL_COUNT:
            insertions = midpoint_refinement(current_knots)
            current_knots, current_control = refine_knots(
                current_knots, current_control, DEGREE, insertions)
    level1_knots, level1_control = refine_knots(
        base_knots, base_control, DEGREE, midpoint_refinement(base_knots))
    level2_parameters = midpoint_refinement(level1_knots)
    level2_reversed_knots, level2_reversed_control = refine_knots(
        level1_knots, level1_control, DEGREE, level2_parameters[::-1])
    level2_knots, level2_control = refine_knots(
        level1_knots, level1_control, DEGREE, level2_parameters)
    base_random = evaluate_curve(base_knots, base_control, random_parameters)
    level1_random = evaluate_curve(level1_knots, level1_control, random_parameters)
    level2_random = evaluate_curve(level2_knots, level2_control, random_parameters)
    reversed_random = evaluate_curve(
        level2_reversed_knots, level2_reversed_control, random_parameters)
    common_parameters = unique_knots(level2_knots)
    level1_common = evaluate_curve(level1_knots, level1_control, common_parameters)
    level2_common = evaluate_curve(level2_knots, level2_control, common_parameters)
    reversed_common = evaluate_curve(
        level2_reversed_knots, level2_reversed_control, common_parameters)
    knot_refinement_residual = max(
        float(np.max(np.linalg.norm(level1_random - base_random, axis=1))),
        float(np.max(np.linalg.norm(level2_random - base_random, axis=1))),
    )
    confluence_residual = max(
        float(np.max(np.linalg.norm(level2_common - level1_common, axis=1))),
        float(np.max(np.linalg.norm(level2_common - reversed_common, axis=1))),
    )
    monotone_error = all(
        levels[index + 1]["approximationMaxError"] <
        levels[index]["approximationMaxError"]
        for index in range(len(levels) - 1))
    algebra_ok = bool(
        knot_refinement_residual <= 1e-12 and
        confluence_residual <= 1e-12 and
        monotone_error)
    report = {
        "scope": "synthetic 3D open seam chain; algebraic B-spline knot-refinement and seam-compatibility prototype",
        "candidateCard": str(CARD.relative_to(ROOT)),
        "cardSha256": sha256(CARD),
        "scriptSha256": sha256(Path(__file__)),
        "settings": {
            "degree": DEGREE,
            "controlCount": CONTROL_COUNT,
            "levels": LEVEL_COUNT,
            "denseSamples": DENSE_SAMPLES,
            "randomSamples": RANDOM_SAMPLES,
            "seed": SEED,
        },
        "levels": levels,
        "checks": {
            "knotRefinementCurveResidual": knot_refinement_residual,
            "commonLevelConfluenceResidual": confluence_residual,
            "monotoneApproximationError": bool(monotone_error),
            "openSeamCompatibility": "common knot level evaluated on both independently refined splines",
        },
        "decision": "pass_to_mesh_representation" if algebra_ok else "close_prototype",
        "pass": algebra_ok,
        "runtimeSeconds": time.perf_counter() - start,
        "platform": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "system": platform.platform(),
        },
    }
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps({
        "receipt": str(args.output),
        "knotRefinementCurveResidual": knot_refinement_residual,
        "commonLevelConfluenceResidual": confluence_residual,
        "levelErrors": [row["approximationMaxError"] for row in levels],
        "levelVertices": [row["seamVertices"] for row in levels],
        "pass": algebra_ok,
    }, indent=2))


if __name__ == "__main__":
    main()

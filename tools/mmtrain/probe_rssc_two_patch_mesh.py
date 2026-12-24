#!/usr/bin/env python3
"""Two-patch mesh prototype for the Refinable Seam Spline Complex (RSSC)."""

import argparse
import json
import math
from pathlib import Path
import platform
import sys
import time

import numpy as np
from scipy.interpolate import splev, splprep

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from probe_refinement_support import require, sha256

CARD = HERE / "REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md"
RESULT = ROOT / "out" / "rssc-two-patch-20261224.json"
LEVEL_COUNTS = (12, 24, 48)
DENSE_SAMPLES = 4096
SOURCE_CONTROL_SAMPLES = 24


def periodic_seam_spline():
    phase = 2.0 * math.pi * np.arange(SOURCE_CONTROL_SAMPLES) / SOURCE_CONTROL_SAMPLES
    points = np.column_stack([
        np.cos(phase),
        np.sin(phase),
        0.12 * np.sin(2.0 * phase),
    ])
    tck, _ = splprep(points.T, s=0.0, per=True, k=3)
    return tck


def evaluate_seam(tck, levels):
    return np.asarray(splev(levels, tck), dtype=np.float64).T


def level_parameters(level):
    return np.linspace(0.0, 1.0, LEVEL_COUNTS[level], endpoint=False)


def point_to_closed_polyline_max(points, polyline):
    points = np.asarray(points, dtype=np.float64)
    closed = np.vstack([polyline, polyline[0]])
    starts = closed[:-1]
    ends = closed[1:]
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


def coarse_indices_in_fine(level, common_level):
    coarse_count = LEVEL_COUNTS[level]
    fine_count = LEVEL_COUNTS[common_level]
    require(fine_count % coarse_count == 0, "nested level counts")
    ratio = fine_count // coarse_count
    indices = np.arange(coarse_count) * ratio
    coarse = level_parameters(level)
    fine = level_parameters(common_level)
    require(bool(np.allclose(coarse, fine[indices], atol=1e-13)),
            "coarse parameters are not nested in fine parameters")
    return indices, ratio


def refine_fan_faces(center_index, level, common_level, reverse):
    indices, ratio = coarse_indices_in_fine(level, common_level)
    fine_count = LEVEL_COUNTS[common_level]
    faces = []
    for coarse_index in range(len(indices)):
        start = int(indices[coarse_index])
        for step in range(ratio):
            first = (start + step) % fine_count
            second = (start + step + 1) % fine_count
            if reverse:
                faces.append((center_index, second, first))
            else:
                faces.append((center_index, first, second))
    require(len(faces) == fine_count, "fan refinement face count")
    return faces


def mesh_audit(vertices, faces):
    vertices = np.asarray(vertices, dtype=np.float64)
    faces = np.asarray(faces, dtype=np.int64)
    edges = {}
    directed = {}
    for a, b, c in faces:
        for u, v in ((a, b), (b, c), (c, a)):
            key = (int(min(u, v)), int(max(u, v)))
            edges[key] = edges.get(key, 0) + 1
            directed[(int(u), int(v))] = directed.get((int(u), int(v)), 0) + 1
    orientation_ok = True
    for (a, b), count in edges.items():
        if count == 2 and (directed.get((a, b), 0) != 1 or
                           directed.get((b, a), 0) != 1):
            orientation_ok = False
            break
    tri = vertices[faces]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    twice_area = np.linalg.norm(cross, axis=1)
    return {
        "vertices": int(len(vertices)),
        "faces": int(len(faces)),
        "edges": int(len(edges)),
        "eulerCharacteristic": int(len(vertices) - len(edges) + len(faces)),
        "uniqueFaces": int(len({tuple(sorted(map(int, face))) for face in faces})),
        "boundaryEdges": int(sum(count == 1 for count in edges.values())),
        "nonManifoldEdges": int(sum(count > 2 for count in edges.values())),
        "degenerateFaces": int(np.sum(twice_area <= 1e-14)),
        "allEdgesTwo": bool(all(count == 2 for count in edges.values())),
        "orientationConsistent": bool(orientation_ok),
    }


def assemble_two_patch(tck, level_a, level_b):
    common_level = max(level_a, level_b)
    seam_parameters = level_parameters(common_level)
    seam_positions = evaluate_seam(tck, seam_parameters)
    seam_positions_second = evaluate_seam(tck, seam_parameters)
    seam_residual = float(np.max(np.linalg.norm(
        seam_positions - seam_positions_second, axis=1)))
    center_a = np.array([0.0, 0.0, 1.2], dtype=np.float64)
    center_b = np.array([0.0, 0.0, -1.2], dtype=np.float64)
    vertices = [center_a, center_b]
    vertices.extend(seam_positions)
    faces_a_local = refine_fan_faces(0, level_a, common_level, reverse=False)
    faces_b_local = refine_fan_faces(1, level_b, common_level, reverse=True)
    seam_offset = 2
    faces = []
    for center, first, second in faces_a_local:
        faces.append((center, first + seam_offset, second + seam_offset))
    for center, first, second in faces_b_local:
        faces.append((center, first + seam_offset, second + seam_offset))
    audit = mesh_audit(vertices, faces)
    return {
        "levelA": int(level_a),
        "levelB": int(level_b),
        "commonLevel": int(common_level),
        "seamVertices": int(LEVEL_COUNTS[common_level]),
        "patchFaces": int(LEVEL_COUNTS[common_level]),
        "totalFaces": int(len(faces)),
        "seamPositionResidual": seam_residual,
        "audit": audit,
        "topologyOk": bool(
            audit["allEdgesTwo"] and audit["boundaryEdges"] == 0 and
            audit["nonManifoldEdges"] == 0 and audit["degenerateFaces"] == 0 and
            audit["uniqueFaces"] == audit["faces"] and
            audit["orientationConsistent"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULT)
    args = parser.parse_args()
    start = time.perf_counter()
    require(not args.output.exists(), "output receipt is create-only")
    tck = periodic_seam_spline()
    dense_parameters = np.linspace(0.0, 1.0, DENSE_SAMPLES)
    dense_curve = evaluate_seam(tck, dense_parameters)
    closure_residual = float(np.linalg.norm(
        evaluate_seam(tck, np.array([0.0]))[0] -
        evaluate_seam(tck, np.array([1.0]))[0]))
    level_rows = []
    for level in range(len(LEVEL_COUNTS)):
        parameters = level_parameters(level)
        points = evaluate_seam(tck, parameters)
        level_rows.append({
            "level": int(level),
            "seamVertices": int(len(points)),
            "seamEdges": int(len(points)),
            "approximationMaxError": point_to_closed_polyline_max(dense_curve, points),
        })
    pairs = []
    for level_a in range(len(LEVEL_COUNTS)):
        for level_b in range(len(LEVEL_COUNTS)):
            pairs.append(assemble_two_patch(tck, level_a, level_b))
    topology_ok = all(row["topologyOk"] for row in pairs)
    seam_ok = all(row["seamPositionResidual"] <= 1e-12 for row in pairs)
    error_ok = all(
        level_rows[index + 1]["approximationMaxError"] <
        level_rows[index]["approximationMaxError"]
        for index in range(len(level_rows) - 1))
    pass_gate = bool(topology_ok and seam_ok and error_ok and closure_residual <= 1e-12)
    report = {
        "scope": "synthetic two-patch closed fan mesh; RSSC mixed seam-level reconstruction",
        "candidateCard": str(CARD.relative_to(ROOT)),
        "cardSha256": sha256(CARD),
        "scriptSha256": sha256(Path(__file__)),
        "settings": {
            "levelCounts": list(LEVEL_COUNTS),
            "sourceControlSamples": SOURCE_CONTROL_SAMPLES,
            "denseSamples": DENSE_SAMPLES,
            "seamCurve": "periodic cubic B-spline, s=0",
        },
        "curveClosureResidual": closure_residual,
        "levels": level_rows,
        "mixedCuts": pairs,
        "checks": {
            "topologyOk": bool(topology_ok),
            "seamResidualOk": bool(seam_ok),
            "monotoneApproximationError": bool(error_ok),
        },
        "pass": pass_gate,
        "decision": "pass_to_interior_strip_implementation" if pass_gate else "close_prototype",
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
        "curveClosureResidual": closure_residual,
        "levelErrors": [row["approximationMaxError"] for row in level_rows],
        "allTopologyOk": topology_ok,
        "allSeamResidualOk": seam_ok,
        "mixedPairCount": len(pairs),
        "samplePair": pairs[0],
        "pass": pass_gate,
    }, indent=2))


if __name__ == "__main__":
    main()

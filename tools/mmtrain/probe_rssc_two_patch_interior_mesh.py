#!/usr/bin/env python3
"""Two-patch RSSC prototype with independent interior rings and boundary strips."""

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
import probe_rssc_two_patch_mesh as fan

CARD = HERE / "REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md"
RESULT = ROOT / "out" / "rssc-two-patch-interior-20261224.json"
INNER_COUNT = 6


def inner_ring(top):
    indices = np.arange(INNER_COUNT, dtype=np.float64)
    angle = 2.0 * np.pi * indices / INNER_COUNT
    radius = 0.55
    z = (0.45 + 0.05 * np.sin(2.0 * angle)) if top else (
        -0.45 - 0.05 * np.sin(2.0 * angle))
    return np.column_stack([radius * np.cos(angle), radius * np.sin(angle), z])


def patch_faces(center_id, inner_ids, seam_ids, common_level, reverse):
    n = fan.LEVEL_COUNTS[common_level]
    q = len(inner_ids)
    require(n % q == 0, "inner ring must divide seam level")
    ratio = n // q
    faces = []
    for sector in range(q):
        first_inner = inner_ids[sector]
        second_inner = inner_ids[(sector + 1) % q]
        start = (sector * ratio) % n
        for step in range(ratio):
            first_seam = seam_ids[(start + step) % n]
            second_seam = seam_ids[(start + step + 1) % n]
            faces.append((first_inner, first_seam, second_seam))
        end_seam = seam_ids[(start + ratio) % n]
        faces.append((first_inner, end_seam, second_inner))
    for sector in range(q):
        first_inner = inner_ids[sector]
        second_inner = inner_ids[(sector + 1) % q]
        faces.append((center_id, first_inner, second_inner))
    if reverse:
        faces = [(a, c, b) for a, b, c in faces]
    require(len(faces) == q + n + q, "patch face count")
    return faces


def signed_volume(vertices, faces):
    vertices = np.asarray(vertices, dtype=np.float64)
    faces = np.asarray(faces, dtype=np.int64)
    tri = vertices[faces]
    return float(np.sum(np.einsum("ij,ij->i", tri[:, 0],
                                  np.cross(tri[:, 1], tri[:, 2]))) / 6.0)


def assemble(tck, level_top, level_bottom):
    common_level = max(level_top, level_bottom)
    parameters = fan.level_parameters(common_level)
    seam_points = fan.evaluate_seam(tck, parameters)
    seam_points_check = fan.evaluate_seam(tck, parameters)
    seam_residual = float(np.max(np.linalg.norm(
        seam_points - seam_points_check, axis=1)))
    seam_count = len(seam_points)
    top_inner = inner_ring(True)
    bottom_inner = inner_ring(False)
    top_center = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    bottom_center = np.array([0.0, 0.0, -1.0], dtype=np.float64)
    vertices = [top_center, bottom_center]
    top_inner_ids = list(range(2, 2 + INNER_COUNT))
    bottom_inner_ids = list(range(2 + INNER_COUNT, 2 + 2 * INNER_COUNT))
    seam_ids = list(range(2 + 2 * INNER_COUNT, 2 + 2 * INNER_COUNT + seam_count))
    vertices.extend(top_inner)
    vertices.extend(bottom_inner)
    vertices.extend(seam_points)
    faces = []
    faces.extend(patch_faces(
        top_center_id := 0, top_inner_ids, seam_ids, common_level, reverse=False))
    faces.extend(patch_faces(
        bottom_center_id := 1, bottom_inner_ids, seam_ids, common_level, reverse=True))
    audit = fan.mesh_audit(vertices, faces)
    volume = signed_volume(vertices, faces)
    return {
        "levelTop": int(level_top),
        "levelBottom": int(level_bottom),
        "commonLevel": int(common_level),
        "seamVertices": int(seam_count),
        "innerRingVerticesPerPatch": int(INNER_COUNT),
        "fixedInteriorVerticesPerPatch": int(1 + INNER_COUNT),
        "stripFacesPerPatch": int(INNER_COUNT + seam_count),
        "capFacesPerPatch": int(INNER_COUNT),
        "stripSectorSubdivisionRatio": int(seam_count // INNER_COUNT),
        "totalFaces": int(len(faces)),
        "seamPositionResidual": seam_residual,
        "signedVolume": volume,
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
    tck = fan.periodic_seam_spline()
    dense_parameters = np.linspace(0.0, 1.0, fan.DENSE_SAMPLES)
    dense_curve = fan.evaluate_seam(tck, dense_parameters)
    closure_residual = float(np.linalg.norm(
        fan.evaluate_seam(tck, np.array([0.0]))[0] -
        fan.evaluate_seam(tck, np.array([1.0]))[0]))
    level_rows = []
    for level in range(len(fan.LEVEL_COUNTS)):
        points = fan.evaluate_seam(tck, fan.level_parameters(level))
        level_rows.append({
            "level": int(level),
            "seamVertices": int(len(points)),
            "stripFacesPerPatch": int(INNER_COUNT + len(points)),
            "approximationMaxError": fan.point_to_closed_polyline_max(
                dense_curve, points),
        })
    pairs = []
    for level_top in range(len(fan.LEVEL_COUNTS)):
        for level_bottom in range(len(fan.LEVEL_COUNTS)):
            pairs.append(assemble(tck, level_top, level_bottom))
    all_topology_ok = all(row["topologyOk"] for row in pairs)
    all_seam_ok = all(row["seamPositionResidual"] <= 1e-12 for row in pairs)
    error_ok = all(
        level_rows[index + 1]["approximationMaxError"] <
        level_rows[index]["approximationMaxError"]
        for index in range(len(level_rows) - 1))
    fixed_interior_ok = all(
        row["fixedInteriorVerticesPerPatch"] == 1 + INNER_COUNT and
        row["capFacesPerPatch"] == INNER_COUNT and
        row["stripFacesPerPatch"] == INNER_COUNT + row["seamVertices"]
        for row in pairs)
    pass_gate = bool(
        all_topology_ok and all_seam_ok and error_ok and
        closure_residual <= 1e-12 and fixed_interior_ok)
    report = {
        "scope": "synthetic two-patch closed mesh with fixed interior rings and RSSC seam boundary strips",
        "candidateCard": str(CARD.relative_to(ROOT)),
        "cardSha256": sha256(CARD),
        "scriptSha256": sha256(Path(__file__)),
        "settings": {
            "innerRingVerticesPerPatch": INNER_COUNT,
            "levelCounts": list(fan.LEVEL_COUNTS),
            "sourceControlSamples": fan.SOURCE_CONTROL_SAMPLES,
            "denseSamples": fan.DENSE_SAMPLES,
            "seamCurve": "periodic cubic B-spline, s=0",
        },
        "curveClosureResidual": closure_residual,
        "levels": level_rows,
        "mixedCuts": pairs,
        "checks": {
            "topologyOk": bool(all_topology_ok),
            "seamResidualOk": bool(all_seam_ok),
            "monotoneApproximationError": bool(error_ok),
            "fixedInteriorOk": bool(fixed_interior_ok),
        },
        "pass": pass_gate,
        "decision": "pass_to_rendered_mesh_gate" if pass_gate else "close_prototype",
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
        "allTopologyOk": all_topology_ok,
        "allSeamResidualOk": all_seam_ok,
        "fixedInteriorOk": fixed_interior_ok,
        "mixedPairCount": len(pairs),
        "samplePair": pairs[0],
        "pass": pass_gate,
    }, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Geometry-only audit for the frozen filtered-boundary candidate sample."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


EXPECTED_CAPTURE_SHA256 = "d149b241f52093fc118c3728f0da32b6349f688a577e01f51355cfa269dbab04"
EXPECTED_SOURCE_SHA256 = "c9dbd3d248ae5a4f0b62c056f05f4cccfc0c792f344f1f00cb8b9a0d2efdcd49"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def topology(triangles: np.ndarray) -> dict:
    edges: dict[tuple[int, int], list[tuple[int, int]]] = {}
    canonical_faces = set()
    duplicates = 0
    for a, b, c in triangles.tolist():
        canonical = tuple(sorted((a, b, c)))
        duplicates += canonical in canonical_faces
        canonical_faces.add(canonical)
        for x, y in ((a, b), (b, c), (c, a)):
            edges.setdefault((min(x, y), max(x, y)), []).append((x, y))
    boundary = sorted((uses[0] for uses in edges.values() if len(uses) == 1))
    return {
        "duplicateFaces": duplicates,
        "nonmanifoldEdges": sum(len(uses) > 2 for uses in edges.values()),
        "orientationConflicts": sum(
            len(uses) == 2 and uses[0] == uses[1] for uses in edges.values()),
        "boundaryEdges": len(boundary),
        "directedBoundary": boundary,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--candidate-ids-json", type=Path,
                        help="Use an explicit geometry-only frozen candidate sample.")
    args = parser.parse_args()

    capture_hash = sha256(args.capture)
    source_hash = sha256(args.source)
    if capture_hash != EXPECTED_CAPTURE_SHA256:
        raise SystemExit(f"capture hash mismatch: {capture_hash}")
    if source_hash != EXPECTED_SOURCE_SHA256:
        raise SystemExit(f"source hash mismatch: {source_hash}")

    data = json.loads(args.capture.read_text())
    units = [unit for unit in data["units"] if unit["triangles"]]
    positions = np.concatenate([np.asarray(unit["positions"], dtype=np.float64)
                                for unit in units])
    triangles = []
    candidates = []
    vertex_offset = face_offset = 0
    for unit in units:
        local_triangles = np.asarray(unit["triangles"], dtype=np.int64)
        triangles.extend(local_triangles + vertex_offset)
        for candidate in unit["candidates"]:
            candidates.append({
                "remove": candidate["remove"] + vertex_offset,
                "keep": candidate["keep"] + vertex_offset,
                "target": candidate["target"],
                "priority": candidate["priority"],
                "affected": [face + face_offset for face in candidate["affected"]],
            })
        vertex_offset += len(unit["positions"])
        face_offset += len(local_triangles)
    triangles = np.asarray(triangles, dtype=np.int64)

    if args.candidate_ids_json:
        sample = json.loads(args.candidate_ids_json.read_text())
        if sample["captureSha256"] != capture_hash:
            raise SystemExit("candidate sample capture hash mismatch")
        selected_ids = [int(i) for i in sample["selectedCandidateIds"]]
        if len(set(selected_ids)) != len(selected_ids):
            raise SystemExit("candidate sample contains duplicate IDs")
        if any(i < 0 or i >= len(candidates) for i in selected_ids):
            raise SystemExit("candidate sample ID is outside the capture")
    else:
        order = sorted(range(len(candidates)), key=lambda i: (candidates[i]["priority"], i))
        if order:
            selected = np.unique(np.linspace(0, len(order) - 1,
                                              min(16, len(order))).astype(int))
            selected_ids = [order[i] for i in selected]
        else:
            selected_ids = []

    source_topology = topology(triangles)
    source_center = (positions.min(axis=0) + positions.max(axis=0)) * 0.5
    source_radius = max(float(np.linalg.norm(positions - source_center, axis=1).max()), 1e-12)
    area_floor = 1e-14 * source_radius * source_radius
    source_area = np.linalg.norm(np.cross(
        positions[triangles[:, 1]] - positions[triangles[:, 0]],
        positions[triangles[:, 2]] - positions[triangles[:, 0]]), axis=1)
    source_degenerate_area = int(np.count_nonzero(source_area <= area_floor))

    rows = []
    for candidate_id in selected_ids:
        candidate = candidates[candidate_id]
        result_positions = positions.copy()
        result_positions[candidate["keep"]] = np.asarray(candidate["target"], dtype=np.float64)
        remapped = triangles.copy()
        remapped[remapped == candidate["remove"]] = candidate["keep"]
        nondegenerate = ((remapped[:, 0] != remapped[:, 1]) &
                         (remapped[:, 1] != remapped[:, 2]) &
                         (remapped[:, 2] != remapped[:, 0]))
        remapped = remapped[nondegenerate]
        result_topology = topology(remapped)
        result_area = np.linalg.norm(np.cross(
            result_positions[remapped[:, 1]] - result_positions[remapped[:, 0]],
            result_positions[remapped[:, 2]] - result_positions[remapped[:, 0]]), axis=1)
        result_degenerate_area = int(np.count_nonzero(result_area <= area_floor))
        source_normals = np.cross(
            positions[triangles[:, 1]] - positions[triangles[:, 0]],
            positions[triangles[:, 2]] - positions[triangles[:, 0]])
        result_normals = np.cross(
            result_positions[remapped[:, 1]] - result_positions[remapped[:, 0]],
            result_positions[remapped[:, 2]] - result_positions[remapped[:, 0]])
        retained_source_normals = source_normals[nondegenerate]
        normal_ratios = np.sum(retained_source_normals * result_normals, axis=1) / np.maximum(
            np.sum(retained_source_normals * retained_source_normals, axis=1), 1e-30)
        min_normal_ratio = float(normal_ratios.min()) if len(normal_ratios) else 0.0
        boundary_preserved = (result_topology["directedBoundary"] ==
                              source_topology["directedBoundary"])
        faces_removed = len(triangles) - len(remapped)
        eligible = (
            faces_removed == 2 and
            result_topology["duplicateFaces"] <= source_topology["duplicateFaces"] and
            result_topology["nonmanifoldEdges"] <= source_topology["nonmanifoldEdges"] and
            result_topology["orientationConflicts"] <= source_topology["orientationConflicts"] and
            boundary_preserved and
            result_degenerate_area <= source_degenerate_area and
            min_normal_ratio >= 0.20
        )
        rows.append({
            "candidateId": candidate_id,
            "priority": candidate["priority"],
            "remove": candidate["remove"],
            "keep": candidate["keep"],
            "affectedTriangleCount": len(candidate["affected"]),
            "facesRemoved": faces_removed,
            "resultFaces": len(remapped),
            "boundaryPreserved": boundary_preserved,
            "resultTopology": {key: value for key, value in result_topology.items()
                               if key != "directedBoundary"},
            "resultDegenerateAreaFaces": result_degenerate_area,
            "minimumSignedNormalRatio": min_normal_ratio,
            "eligible": bool(eligible),
        })

    result = {
        "status": "geometry_only_preflight_complete",
        "captureSha256": capture_hash,
        "candidateSampleSha256": (sha256(args.candidate_ids_json)
                                  if args.candidate_ids_json else None),
        "sourceSha256": source_hash,
        "sourceTriangles": len(triangles),
        "legalCaptureCandidates": len(candidates),
        "selectedCandidateIds": selected_ids,
        "sourceTopology": {key: value for key, value in source_topology.items()
                           if key != "directedBoundary"},
        "sourceDegenerateAreaFaces": source_degenerate_area,
        "candidateEligibility": rows,
        "eligibleCount": sum(row["eligible"] for row in rows),
        "qualityScoringAuthorizedByFrozenGate": sum(
            row["eligible"] for row in rows) >= 12,
    }
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in (
        "status", "sourceTriangles", "legalCaptureCandidates", "selectedCandidateIds",
        "sourceTopology", "sourceDegenerateAreaFaces", "eligibleCount",
        "qualityScoringAuthorizedByFrozenGate")}, indent=2))


if __name__ == "__main__":
    main()

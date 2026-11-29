#!/usr/bin/env python3
"""Select a geometry-only, contour-impact-stratified collapse sample."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def project(points: np.ndarray, angle: float, center: np.ndarray,
            radius: float) -> np.ndarray:
    forward = np.array([math.sin(angle), 0.25, math.cos(angle)])
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0.0, 1.0, 0.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    normalized = (points - center) / radius
    return np.column_stack((0.5 + 0.43 * (normalized @ right),
                            0.5 + 0.43 * (normalized @ up)))


def flatten(data: dict) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    units = [unit for unit in data["units"] if unit["triangles"]]
    positions, triangles, candidates = [], [], []
    vertex_offset = face_offset = 0
    for unit in units:
        local_positions = np.asarray(unit["positions"], dtype=np.float64)
        local_triangles = np.asarray(unit["triangles"], dtype=np.int64)
        positions.append(local_positions)
        triangles.append(local_triangles + vertex_offset)
        for candidate in unit["candidates"]:
            candidates.append({
                "remove": candidate["remove"] + vertex_offset,
                "keep": candidate["keep"] + vertex_offset,
                "target": np.asarray(candidate["target"], dtype=np.float64),
                "priority": float(candidate["priority"]),
                "affected": [face + face_offset for face in candidate["affected"]],
            })
        vertex_offset += len(local_positions)
        face_offset += len(local_triangles)
    return np.concatenate(positions), np.concatenate(triangles), candidates


def contour_faces(points: np.ndarray, triangles: np.ndarray, angle: float) -> set[int]:
    forward = np.array([math.sin(angle), 0.25, math.cos(angle)])
    forward /= np.linalg.norm(forward)
    tri_points = points[triangles]
    normals = np.cross(tri_points[:, 1] - tri_points[:, 0],
                       tri_points[:, 2] - tri_points[:, 0])
    facing = normals @ forward
    signs = np.sign(facing)
    edge_uses: dict[tuple[int, int], list[int]] = {}
    for face_id, tri in enumerate(triangles.tolist()):
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            edge_uses.setdefault((min(a, b), max(a, b)), []).append(face_id)
    result: set[int] = set()
    for uses in edge_uses.values():
        if len(uses) == 1 or (len(uses) == 2 and signs[uses[0]] * signs[uses[1]] <= 0):
            result.update(uses)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--per-priority-quartile", type=int, default=4)
    args = parser.parse_args()
    if args.per_priority_quartile < 1:
        parser.error("--per-priority-quartile must be positive")

    data = json.loads(args.capture.read_text())
    points, triangles, candidates = flatten(data)
    center = (points.min(axis=0) + points.max(axis=0)) * 0.5
    radius = max(float(np.linalg.norm(points - center, axis=1).max()), 1e-10)
    priority_order = sorted(range(len(candidates)),
                            key=lambda i: (candidates[i]["priority"], i))
    strata = np.array_split(np.asarray(priority_order, dtype=np.int64), 4)
    candidate_scores = np.zeros(len(candidates), dtype=np.float64)
    view_scores = {}
    for angle in (0.2, 1.7, 3.4):
        silhouette = contour_faces(points, triangles, angle)
        projected = project(points, angle, center, radius)
        scored = np.zeros(len(candidates), dtype=np.float64)
        for candidate_id, candidate in enumerate(candidates):
            if not silhouette.intersection(candidate["affected"]):
                continue
            target = project(candidate["target"][None, :], angle, center, radius)[0]
            moved = max(float(np.linalg.norm(target - projected[candidate["remove"]])),
                        float(np.linalg.norm(target - projected[candidate["keep"]])))
            scored[candidate_id] = moved
        candidate_scores += scored
        view_scores[str(angle)] = {
            "contourAffectedFaceCount": len(silhouette),
            "candidatesWithNonzeroImpact": int(np.count_nonzero(scored)),
            "maxProjectedImpact": float(scored.max(initial=0.0)),
        }

    selected = []
    for quartile, stratum in enumerate(strata):
        ranked = sorted(stratum.tolist(),
                        key=lambda i: (-candidate_scores[i], i))
        selected.extend(ranked[:args.per_priority_quartile])
    result = {
        "status": "geometry_only_sample_frozen",
        "captureSha256": sha256(args.capture),
        "sourceTriangles": int(len(triangles)),
        "legalCandidateCount": len(candidates),
        "views": view_scores,
        "rule": "Within each original-priority quartile, select the highest summed projected movement among candidates whose affected face set touches a projected front/back or open-boundary contour in at least one of three fixed views.",
        "priorityQuartiles": [len(x) for x in strata],
        "selectedCandidateIds": selected,
        "selectedScores": [{"candidateId": int(i),
                            "priority": candidates[i]["priority"],
                            "summedProjectedImpact": float(candidate_scores[i])}
                           for i in selected],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in (
        "status", "sourceTriangles", "legalCandidateCount", "views",
        "selectedCandidateIds", "selectedScores")}, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Recompute selected seam objectives without the spatial grid."""

import argparse
import json
from pathlib import Path

import numpy as np

from preflight_base_cut_seams import digest, edge_incidence
from source_contour_visibility import visible_fraction
from score_endpoint_quota_control import read

ARMS = ("facing_seam", "visible_seam")


def evaluate(asset, owner, seams):
    with np.load(owner, allow_pickle=False) as data:
        nodes, labels = data["nodes"], data["owners"]
    with np.load(seams, allow_pickle=False) as data:
        points, faces = data["points"], data["faces"]
    ids = {int(n): i for i, n in enumerate(nodes)}
    pairs = [p for p in asset["pairs"] if p["status"] == "accepted"]
    borders = []
    for pair in pairs:
        a, b = (ids[i] for i in pair["nodes"])
        left, right = faces[labels == a], faces[labels == b]
        both = np.concatenate((left, right))
        dual = [(edge, [i for i, _ in uses]) for edge, uses in edge_incidence(both).items() if len(uses) == 2]
        seams_per_arm = []
        for arm in ARMS:
            split = np.repeat((0, 1), (len(left), len(right)))
            changed = pair[arm]["changed_face_indices"]
            split[changed] = 1 - split[changed]
            seams_per_arm.append([e for e, (i, j) in dual if split[i] != split[j]])
        borders.append(seams_per_arm)
    unique = set(e for variants in borders for variant in variants for e in variant)
    projected = {e: np.zeros(2) for e in unique}
    source = points[faces]
    normals = np.cross(source[:, 1] - source[:, 0], source[:, 2] - source[:, 0])
    incidence = edge_incidence(faces)
    for k in range(16):
        z = 1 - 2 * (k + 0.5) / 16
        phi = 0.137 + k * np.pi * (3 - np.sqrt(5))
        f = np.r_[np.sqrt(1 - z * z) * np.array([np.cos(phi), np.sin(phi)]), z]
        x = np.cross(f, (0, 0, 1))
        x /= np.linalg.norm(x)
        y = np.cross(x, f)
        p = points @ np.array((x, y, f)).T
        tri = p[faces]
        dot = normals @ f
        for e in unique:
            i, j = (t for t, _ in incidence[e])
            if dot[i] * dot[j] >= 0:
                continue
            a, b = p[list(e)]
            length = np.linalg.norm(b[:2] - a[:2])
            projected[e] += np.array((1.0, visible_fraction(a, b, tri, (i, j)))) * length / 16
    data = []
    error = 0.0
    for pair, lines in zip(pairs, borders, strict=True):
        values = np.asarray([np.sum([projected[e] for e in line], axis=0) for line in lines])
        if values[1, 1] < values[0, 1] - 1e-9 or values[0, 0] < values[1, 0] - 1e-9:
            raise ValueError("Selected cuts contradict one of the frozen objective optima")
        error = max(error, *(abs(values[i, i] - pair[a]["objective"]) for i, a in enumerate(ARMS)))
        data.append({"nodes": pair["nodes"], "rows_facing_then_visible_cols_gross_then_unoccluded": values.tolist()})
    if error > 1e-9:
        raise ValueError("Grid and full-triangle objectives disagree")
    return {"asset": asset["asset"], "pairs": data, "max_objective_error": error}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("geometry", "ownership", "seams", "out"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    args = parser.parse_args()
    owner, geometry = read(args.ownership), read(args.geometry)
    if owner["seam_receipt_sha256"] != digest(args.seams) or geometry["status"] != "complete":
        raise ValueError("Source and completed geometry receipts do not match")
    frozen = {r["asset"]: r for r in owner["assets"]}
    results = []
    for row in geometry["assets"]:
        slug = row["asset"]
        o, s = args.ownership.parent / f"{slug}.npz", args.seams.parent / f"{slug}.npz"
        if digest(o) != frozen[slug]["ownership_sha256"] or digest(s) != frozen[slug]["seams_sha256"]:
            raise ValueError("Frozen source NPZ changed")
        result = evaluate(row, o, s)
        results.append(result)
        print(slug, len(result["pairs"]), result["max_objective_error"], flush=True)
    receipt = {"status": "pass", "geometry_sha256": digest(args.geometry),
               "script_sha256": digest(Path(__file__)), "assets": results}
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()

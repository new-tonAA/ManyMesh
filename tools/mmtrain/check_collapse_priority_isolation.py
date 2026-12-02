#!/usr/bin/env python3
"""Compare welded and independent patch solves on two BC-10 fixtures."""

import argparse
import json
from pathlib import Path

import numpy as np

from preflight_base_cut_seams import ROOT, digest
from prepare_base_cut_controls import audit
from prepare_collapse_priority import CollapsePriorityQEM
from prepare_synchronized_seams import split_input
from score_endpoint_quota_control import read


def oriented_triangles(points, triangles):
    result = set()
    for face in points[triangles]:
        a, b, c = map(tuple, face)
        result.add(min((a, b, c), (b, c, a), (c, a, b)))
    if len(result) != len(triangles):
        raise ValueError("Repeated oriented triangle in the comparison")
    return result


def isolated_assembly(points, faces, owners, quotas, nodes, welded, shared_catalog):
    vertices, triangles, differing = [], [], []
    global_faces = welded.f[welded.alive]
    global_owners = owners[welded.alive]
    locked = sorted(welded.locked)
    for owner, (node, quota) in enumerate(zip(nodes, quotas, strict=True)):
        used, local = split_input(faces[owners == owner])
        pins = np.flatnonzero(np.isin(used, locked))
        isolated = CollapsePriorityQEM(points[used], local, pins, np.zeros(len(local), dtype=np.int64),
                                       np.array([quota]), "marginal_error")
        if shared_catalog:
            isolated.source_locked_edges = welded.source_locked_edges
        count = isolated.advance(int(quota))
        if count != quota:
            raise ValueError(f"Isolated patch {node} reached {count} faces for quota {quota}")
        kept = isolated.f[isolated.alive]
        expected = oriented_triangles(welded.p, global_faces[global_owners == owner])
        actual = oriented_triangles(isolated.p, kept)
        if actual != expected:
            differing.append({"node": int(node), "replaced_faces": len(expected - actual)})
        triangles.append(kept + sum(map(len, vertices)))
        vertices.append(isolated.p)
    merged, inverse = np.unique(np.concatenate(vertices), axis=0, return_inverse=True)
    assembled = inverse[np.concatenate(triangles)]
    return {"faces": len(assembled), "same_oriented_triangles_nodes": len(nodes) - len(differing),
            "replaced_faces": sum(r["replaced_faces"] for r in differing),
            "assembled_topology_matches": audit(merged, assembled) == audit(points, faces),
            "different_nodes": differing}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ownership", required=True, type=Path)
    parser.add_argument("--seams", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    assignment = read(args.ownership)
    if assignment["seam_receipt_sha256"] != digest(args.seams):
        raise ValueError("Seam receipt does not match the archived patch assignment")
    assets = {r["asset"]: r for r in assignment["assets"]}
    report = []
    for slug in ("rock_09", "Ottoman_01"):
        owner_path = args.ownership.parent / f"{slug}.npz"
        seam_path = args.seams.parent / f"{slug}.npz"
        owner_hash, seam_hash = digest(owner_path), digest(seam_path)
        if owner_hash != assets[slug]["ownership_sha256"] or seam_hash != assets[slug]["seams_sha256"]:
            raise ValueError(f"Frozen source artifacts changed: {slug}")
        with np.load(owner_path, allow_pickle=False) as data:
            owners, quotas, nodes = (data[k] for k in ("owners", "quotas", "nodes"))
        with np.load(seam_path, allow_pickle=False) as data:
            points, faces, locked = (data[k] for k in ("points", "faces", "locked"))
        welded = CollapsePriorityQEM(points, faces, locked, owners, quotas, "marginal_error")
        count = welded.advance(int(quotas.sum()))
        if count != quotas.sum() or not np.array_equal(welded.counts, quotas):
            raise ValueError(f"Welded solve did not meet every archived quota: {slug}")
        row = {"asset": slug, "nodes": len(nodes), "welded_faces": count,
               "ownership_sha256": owner_hash, "seam_sha256": seam_hash,
               "local_catalog": isolated_assembly(points, faces, owners, quotas, nodes, welded, False),
               "shared_catalog": isolated_assembly(points, faces, owners, quotas, nodes, welded, True)}
        report.append(row)
        print(slug, *(row[k]["same_oriented_triangles_nodes"] for k in ("local_catalog", "shared_catalog")),
              "of", len(nodes), flush=True)
    path = ROOT / "tools/mmtrain/prepare_collapse_priority.py"
    result = {"status": "post_hoc_geometry_comparison", "script_sha256": digest(Path(__file__)),
              "solver_sha256": digest(path), "assets": report}
    with args.out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main()

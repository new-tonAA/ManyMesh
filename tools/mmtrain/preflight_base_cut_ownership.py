#!/usr/bin/env python3
"""Recover and verify source face ownership from the archived BC-1 cut."""

import argparse
from collections import defaultdict, deque
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from preflight_base_cut_seams import ROOT, digest, edge_incidence, load_obj, welded
from ply_io import load_binary_xyz_ply


def regions(faces, edges, interfaces):
    """Flood connected faces without crossing a protected edge."""
    neighbors = [[] for _ in faces]
    for edge, uses in edges.items():
        if len(uses) == 2 and edge not in interfaces:
            (a, _), (b, _) = uses
            neighbors[a].append(b)
            neighbors[b].append(a)
    labels = np.full(len(faces), -1, dtype=np.int64)
    sizes = []
    for seed in range(len(faces)):
        if labels[seed] >= 0:
            continue
        queue = deque([seed])
        labels[seed] = len(sizes)
        size = 0
        while queue:
            face = queue.popleft()
            size += 1
            for nxt in neighbors[face]:
                if labels[nxt] < 0:
                    labels[nxt] = len(sizes)
                    queue.append(nxt)
        sizes.append(size)
    borders = [set() for _ in sizes]
    for (u, v), uses in edges.items():
        if len(uses) == 1 or (u, v) in interfaces:
            if len(uses) == 2 and labels[uses[0][0]] == labels[uses[1][0]]:
                raise ValueError("Both sides of an interface belong to one region")
            for face, forward in uses:
                borders[labels[face]].add((u, v) if forward else (v, u))
    return labels, sizes, borders


def match_border_vertices(source, cut, cut_indices, raw_cut, raw_source, center, radius, vertices):
    """Use exact normalized matches, then unique epsilon and exact raw evidence."""
    keys = {tuple(point): i for i, point in enumerate(source)}
    raw_lookup = defaultdict(set)
    for original, normalized in zip(raw_source.astype(np.float32),
                                    ((raw_source - center) / radius).astype(np.float32),
                                    strict=True):
        if tuple(normalized) in keys:
            raw_lookup[tuple(original)].add(keys[tuple(normalized)])
    eps = np.finfo(np.float32).eps
    distances, indices = cKDTree(source).query(cut[vertices], k=2)
    raw_matches = defaultdict(set)
    for index, raw in zip(cut_indices, raw_cut, strict=True):
        raw_matches[index].update(raw_lookup.get(tuple(raw), ()))
    mapping = {}
    for vertex, ds, ix in zip(vertices, distances, indices, strict=True):
        if ds[0] == 0 or ds[0] <= eps < ds[1]:
            mapping[vertex] = int(ix[0])
        elif len(raw_matches[vertex]) == 1:
            candidate = next(iter(raw_matches[vertex]))
            if np.linalg.norm(cut[vertex] - source[candidate]) > eps:
                raise ValueError("Raw matches disagree with normalized boundary position")
            mapping[vertex] = candidate
        else:
            raise ValueError("Boundary vertex has no unique source correspondence")
    if len(set(mapping.values())) != len(mapping):
        raise ValueError("Boundary correspondence is not injective")
    return mapping


def face_key(points):
    a, b, c = map(tuple, points)
    return min((a, b, c), (b, c, a), (c, a, b))


def recover(asset, archive_row, seam_dir, output):
    slug = asset["asset"]
    archive = (ROOT / asset["geometry_inputs"]["manymesh_msaa4"]["path"].removeprefix(
        "/mnt/e/ManyMesh/")).parent.parent
    path = seam_dir / f"{slug}.npz"
    graph_path, ply = archive / "lod_graph.json", archive / "selected.ply"
    export = archive / ("export-receipt.json" if (archive / "export-receipt.json").is_file()
                        else "eligibility.json")
    for file, key in ((path, "input_npz_sha256"), (graph_path, "archive_graph_sha256"),
                      (ply, "archive_ply_sha256"), (export, "archive_export_receipt_sha256")):
        if digest(file) != archive_row[key]:
            raise ValueError(f"Provenance hash mismatch: {file.name}")
    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    nodes = {node["id"]: node for node in graph["dag"]}
    selected = graph["selectedNodes"]
    quotas = np.asarray([nodes[i]["tri"] for i in selected])
    frame = json.loads(export.read_text(encoding="utf-8"))["source_frame"]
    center, radius = np.asarray(frame["center"]), frame["radius"]
    original = ROOT / graph["source"].replace("\\", "/").removeprefix("E:/ManyMesh/")
    if digest(original) != asset["source_sha256"]:
        raise ValueError("Original OBJ hash mismatch")
    raw_source, _ = load_obj(original)
    with np.load(path, allow_pickle=False) as data:
        points, faces, locks, seams = (data[key] for key in ("points", "faces", "locked", "seams"))
    seam_set = set(map(tuple, seams))
    source_labels, source_sizes, source_borders = regions(faces, edge_incidence(faces), seam_set)
    raw_cut, cut_faces = load_binary_xyz_ply(ply)
    cut, cut_indices = np.unique(((raw_cut - center) / radius).astype(np.float32),
                                 axis=0, return_inverse=True)
    cut_faces = cut_indices[cut_faces]
    cut_owners = np.repeat(np.arange(len(selected)), quotas)
    if len(cut_owners) != len(cut_faces) or len(faces) != graph["baseTriangles"]:
        raise ValueError("Archived node counts do not agree with actual faces")
    cut_edges = edge_incidence(cut_faces)
    cut_seams = {edge for edge, uses in cut_edges.items()
                 if len(uses) == 2 and cut_owners[uses[0][0]] != cut_owners[uses[1][0]]}
    cut_labels, cut_sizes, cut_borders = regions(cut_faces, cut_edges, cut_seams)
    vertices = sorted({v for border in cut_borders for edge in border for v in edge})
    mapping = match_border_vertices(points, cut, cut_indices, raw_cut, raw_source,
                                     center, radius, vertices)
    if {tuple(sorted((mapping[u], mapping[v]))) for u, v in cut_seams} != seam_set:
        raise ValueError("Mapped cut seam edges do not match BC-1")
    by_border = defaultdict(list)
    for i, border in enumerate(source_borders):
        by_border[frozenset(border)].append(i)
    anchors = {}
    if any(not border for border in cut_borders):
        for face, region in zip(faces, source_labels, strict=True):
            key = face_key(points[face])
            if key in anchors:
                raise ValueError("Duplicate oriented source face")
            anchors[key] = int(region)
    node_by_source_region = np.full(len(source_sizes), -1, dtype=np.int64)
    for region, border in enumerate(cut_borders):
        in_region = cut_labels == region
        owner = np.unique(cut_owners[in_region])
        if len(owner) != 1:
            raise ValueError("A cut region spans multiple archived nodes")
        signature = frozenset((mapping[u], mapping[v]) for u, v in border)
        candidates = by_border[signature]
        if not signature:
            witnesses = {anchors[key] for face in cut_faces[in_region]
                         if (key := face_key(cut[face])) in anchors}
            if len(witnesses) != 1:
                raise ValueError("Closed cut region lacks a unique source face witness")
            candidates = [i for i in candidates if i in witnesses]
        if len(candidates) != 1 or node_by_source_region[candidates[0]] >= 0:
            raise ValueError("Source and cut boundary signatures are not a unique bijection")
        node_by_source_region[candidates[0]] = int(owner[0])
    if np.any(node_by_source_region < 0):
        raise ValueError("A source region has no corresponding cut region")
    owners = node_by_source_region[source_labels]
    source_counts = np.bincount(owners, minlength=len(selected))
    if not np.array_equal(source_counts, [nodes[i]["baseTri"] for i in selected]):
        raise ValueError("Recovered ownership disagrees with archived baseTri")
    if np.any(quotas > source_counts) or np.any((source_counts - quotas) % 2):
        raise ValueError("An archived quota cannot be reached by two-face collapses")
    dest = output / f"{slug}.npz"
    with dest.open("xb") as handle:
        np.savez_compressed(handle, owners=owners, quotas=quotas, nodes=np.asarray(selected))
    return {"status": "mapped", "ownership_sha256": digest(dest),
            "seams_sha256": digest(path), "archive_graph_sha256": digest(graph_path),
            "archive_ply_sha256": digest(ply), "source_faces": len(faces),
            "source_regions": len(source_sizes), "cut_regions": len(cut_sizes),
            "node_source_faces": source_counts.tolist(), "node_quotas": quotas.tolist()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seams", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    frozen = ROOT / "tools/mmtrain/filament_fsr1_iris_xe_20261129.json"
    published = ROOT / "tools/mmtrain/base_cut_bc1_seams_20261202.json"
    if digest(args.seams) != digest(published):
        raise ValueError("Expected the published BC-1 seam receipt")
    receipt = json.loads(args.seams.read_text(encoding="utf-8"))
    if receipt["source_receipt_sha256"] != digest(frozen):
        raise ValueError("Expected the frozen Iris Xe cohort")
    rows = {row["asset"]: row for row in receipt["assets"]}
    args.out.mkdir(parents=True, exist_ok=False)
    results = []
    for asset in json.loads(frozen.read_text(encoding="utf-8"))["assets"]:
        slug = asset["asset"]
        try:
            item = recover(asset, rows[slug], args.seams.parent, args.out)
        except (OSError, ValueError, KeyError) as error:
            item = {"status": "ineligible", "reason": str(error)}
        result = {"asset": slug, "group": asset["group"], **item}
        results.append(result)
        print(slug, item["status"], item.get("reason", ""), flush=True)
    report = {"seam_receipt_sha256": digest(args.seams), "source_receipt_sha256": digest(frozen),
              "script_sha256": digest(Path(__file__)), "assets": results}
    (args.out / "ownership_receipt.json").write_text(json.dumps(report, indent=2) + "\n",
                                                    encoding="utf-8")


if __name__ == "__main__":
    main()

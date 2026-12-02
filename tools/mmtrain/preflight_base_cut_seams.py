#!/usr/bin/env python3
"""Recover source-edge locks from the archived 21-asset ManyMesh cuts."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmgeo"))
from audit_target_budget_visibility import load_obj
from ply_io import load_binary_xyz_ply


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def welded(points, faces):
    points, indices = np.unique(points, axis=0, return_inverse=True)
    return points, indices[faces]


def edge_incidence(faces):
    edges = defaultdict(list)
    for face, (a, b, c) in enumerate(faces.tolist()):
        for u, v in ((a, b), (b, c), (c, a)):
            edges[min(u, v), max(u, v)].append((face, u < v))
    for owners in edges.values():
        if len(owners) > 2 or (len(owners) == 2 and owners[0][1] == owners[1][1]):
            raise ValueError("Nonmanifold or inconsistently oriented edge")
    return edges


def inspect(asset, output):
    inputs = {}
    input_hashes = {}
    for arm in ("reference_msaa4", "manymesh_msaa4", "qem_msaa4", "meshoptimizer_msaa4"):
        record = asset["geometry_inputs"][arm]
        relative = record["path"].removeprefix("/mnt/e/ManyMesh/")
        path = (ROOT / relative).resolve()
        if not path.is_relative_to(ROOT) or digest(path) != record["sha256"]:
            raise ValueError(f"Invalid input provenance for {arm}")
        inputs[arm] = path
        input_hashes[arm] = record["sha256"]
    archive = inputs["manymesh_msaa4"].parent.parent
    receipt_path = archive / ("export-receipt.json" if (archive / "export-receipt.json").is_file()
                              else "eligibility.json")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    graph_path = archive / "lod_graph.json"
    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    ply_path = archive / "selected.ply"
    ply_sha = digest(ply_path)
    adapter_path = archive / "adapter.json"
    adapter = json.loads(adapter_path.read_text(encoding="utf-8"))
    adapted = archive / adapter["output"].replace("\\", "/").rsplit("/", 1)[-1]
    if (ply_sha != adapter["input_sha256"]
            or ply_sha != digest(archive / "selected_ratio_0.5.ply")
            or digest(adapted) != adapter["output_sha256"]
            or adapter["output_sha256"] != receipt["candidate_sha256"]):
        raise ValueError("Graph and scored OBJ do not share the archived cut")
    if receipt["source_sha256"] != asset["source_sha256"]:
        raise ValueError("Source hash disagreement")
    frame = receipt["source_frame"]
    raw_cut_points, cut_faces = load_binary_xyz_ply(ply_path)
    center = np.asarray(frame["center"])
    radius = frame["radius"]
    cut_points = ((raw_cut_points - center) / radius).astype(np.float32)
    obj_points, obj_faces = load_obj(inputs["manymesh_msaa4"])
    # The OBJ exporter changes the index table, but copies normalized faces in order.
    if not np.array_equal(cut_points[cut_faces], obj_points[obj_faces]):
        raise ValueError("Archived cut triangle order differs from the rendered OBJ")
    # selectionFromCut writes contiguous faces by selectedNodes order. It can
    # skip duplicate faces, in which case aggregate counts cannot label them.
    nodes = {node["id"]: node for node in graph["dag"]}
    selected = graph["selectedNodes"]
    counts = [nodes[node]["tri"] for node in selected]
    if (len(set(selected)) != len(selected) or min(counts) <= 0
            or sum(counts) != len(cut_faces)
            or len(cut_faces) != graph["selectedTriangles"]
            or len(cut_faces) != asset["candidate_faces"]):
        raise ValueError("Cannot label all archived faces by selected node")
    groups = np.repeat(np.asarray(selected), counts)
    cut_points, cut_index = np.unique(cut_points, axis=0, return_inverse=True)
    cut_faces = cut_index[cut_faces]
    source_points, source_faces = welded(*load_obj(inputs["reference_msaa4"]))
    if len(source_faces) != asset["source_faces"] or len(source_faces) != graph["baseTriangles"]:
        raise ValueError("Source face count mismatch")
    cut_edges = edge_incidence(cut_faces)
    source_edges = edge_incidence(source_faces)
    seam_edges = sorted(edge for edge, incident in cut_edges.items()
                        if len(incident) == 2 and groups[incident[0][0]] != groups[incident[1][0]])
    owners = [set() for _ in cut_points]
    for face, node in zip(cut_faces, groups, strict=True):
        for vertex in face:
            owners[vertex].add(node)
    locked = np.asarray([v for v, groups_at_vertex in enumerate(owners) if len(groups_at_vertex) > 1],
                        dtype=np.int64)
    source_rel = graph["source"].replace("\\", "/").removeprefix("E:/ManyMesh/")
    raw_source_path = (ROOT / source_rel).resolve()
    if not raw_source_path.is_relative_to(ROOT) or digest(raw_source_path) != asset["source_sha256"]:
        raise ValueError("Original OBJ hash mismatch")
    raw_source, raw_faces = load_obj(raw_source_path)
    if len(raw_faces) != len(source_faces):
        raise ValueError("Original OBJ face count mismatch")
    source_ids = {tuple(point): i for i, point in enumerate(source_points)}
    raw_to_normalized = defaultdict(set)
    for raw, normalized in zip(raw_source.astype(np.float32),
                               ((raw_source - center) / radius).astype(np.float32), strict=True):
        if tuple(normalized) in source_ids:
            raw_to_normalized[tuple(raw)].add(source_ids[tuple(normalized)])
    tolerance = np.finfo(np.float32).eps
    distances, nearest = cKDTree(source_points).query(cut_points[locked], k=2)
    matches = {}
    for v, dist, idx in zip(locked.tolist(), distances, nearest, strict=True):
        if dist[0] == 0 or dist[0] <= tolerance < dist[1]:
            matches[v] = {int(idx[0])}
    unresolved = {v: set() for v in locked.tolist() if v not in matches}
    for v, raw in zip(cut_index.tolist(), raw_cut_points, strict=True):
        if v in unresolved:
            raw_ids = raw_to_normalized.get(tuple(raw), set())
            if len(raw_ids) != 1:
                raise ValueError("Seam vertex has no unique exact float32 source position")
            unresolved[v].update(raw_ids)
    matches.update(unresolved)
    if any(len(ids) != 1 for ids in matches.values()):
        raise ValueError("A welded seam vertex maps to multiple source vertices")
    mapping = {v: next(iter(ids)) for v, ids in matches.items()}
    if len(set(mapping.values())) != len(locked):
        raise ValueError("Multiple seam vertices map to one source vertex")
    max_delta = float(np.linalg.norm(
        cut_points[locked] - source_points[[mapping[v] for v in locked]], axis=1).max(initial=0))
    if max_delta > tolerance:
        raise ValueError("Normalized seam positions differ by more than the export tolerance")
    source_seams = sorted(tuple(sorted((mapping[u], mapping[v]))) for u, v in seam_edges)
    if any(len(source_edges.get(edge, ())) != 2 for edge in source_seams):
        raise ValueError("A selected internal seam has no interior source edge")
    mapped_locks = sorted(mapping.values())
    sidecar = output / (asset["asset"] + ".npz")
    with sidecar.open("xb") as handle:
        np.savez_compressed(handle, points=source_points, faces=source_faces,
                            locked=np.asarray(mapped_locks, dtype=np.int64),
                            seams=np.asarray(source_seams, dtype=np.int64).reshape(-1, 2))
    return {
        "status": "mapped",
        "geometry_sha256": input_hashes,
        "archive_graph_sha256": digest(graph_path),
        "archive_ply_sha256": ply_sha,
        "archive_export_receipt_sha256": digest(receipt_path),
        "archive_adapter_receipt_sha256": digest(adapter_path),
        "selected_nodes": len(selected),
        "source_faces": len(source_faces),
        "target_faces": len(cut_faces),
        "source_vertices": len(source_points),
        "shared_selected_vertices": len(locked),
        "raw_source_disambiguations": len(unresolved),
        "internal_seam_edges": len(source_seams),
        "max_seam_coordinate_delta": max_delta,
        "input_npz_sha256": digest(sidecar),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    source = ROOT / "tools/mmtrain/filament_fsr1_iris_xe_20261129.json"
    receipt = json.loads(source.read_text(encoding="utf-8"))
    assets = receipt["assets"]
    if receipt["status"] != "complete" or len(assets) != 21 or len({a["asset"] for a in assets}) != 21:
        raise ValueError("Expected the complete Iris Xe development cohort")
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    for asset in assets:
        try:
            evidence = inspect(asset, args.out)
        except (ValueError, OSError, KeyError) as error:
            evidence = {"status": "unmapped", "reason": str(error)}
        rows.append({"asset": asset["asset"], "group": asset["group"], **evidence})
        print(asset["asset"], evidence["status"], evidence.get("reason", ""), flush=True)
    result = {"source_receipt_sha256": digest(source),
              "script_sha256": digest(Path(__file__)),
              "assets": rows}
    (args.out / "seam_preflight.json").write_text(json.dumps(result, indent=2) + "\n",
                                                 encoding="utf-8")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Check archived Linux DAG leaves against the original OBJ and its cut PLY."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mmgeo"))
from audit_mixed_group_cut_geometry import (
    node_triangles, oriented_face_key, parse_obj_import_order, read_mmb, sha256 as digest,
    source_face_counter,
)
from ply_io import load_binary_xyz_ply


def position_key(triangle):
    a, b, c = (tuple(v[:3]) for v in triangle)
    return min((a, b, c), (b, c, a), (c, a, b))


def compare_cut(expected, actual):
    extra = list((expected - actual).elements())
    missing = list((actual - expected).elements())
    result = {"exact_faces": sum((expected & actual).values()), "unmatched_decoded": len(extra),
              "unmatched_ply": len(missing), "max_coordinate_discrepancy": None}
    if not extra and not missing:
        return {**result, "verified": True, "max_coordinate_discrepancy": 0.0}
    if len(extra) != len(missing) or len(extra) > 128:
        return {**result, "verified": False}
    first = np.asarray(extra)
    second = np.asarray(missing)
    # The oriented triangle may start at a different corner after f32 rounding.
    delta = np.minimum.reduce([np.max(np.abs(first[:, None] - np.roll(second, i, axis=1)[None]),
                                     axis=(2, 3)) for i in range(3)])
    epsilon = np.finfo(np.float32).eps
    admissible = delta <= epsilon
    # Preserve unique correspondence and reject ambiguities or missing mates.
    if not (np.all(admissible.sum(axis=0) == 1) and np.all(admissible.sum(axis=1) == 1)):
        return {**result, "verified": False}
    return {**result, "verified": True, "max_coordinate_discrepancy": float(delta[admissible].max())}


def verify(source, build, owner_dir):
    metadata = build / "lod_graph.json"
    binary = build / "lod_graph.mmb"
    ply = build / "selected.ply"
    graph = json.loads(metadata.read_text(encoding="utf-8"))
    leaves, selected = graph["leaves"], graph["selectedNodes"]
    rows = {r["id"]: r for r in graph["dag"]}
    mmb = read_mmb(binary, rows)
    vertices, source_triangles, _ = parse_obj_import_order(source)
    if mmb["sourceCount"] != len(vertices) or mmb["leaves"] != leaves:
        raise ValueError("Source vertex or leaf count disagrees with exported graph")
    if any(node["children"] != rows[i]["children"]
           or len(node["indices"]) != 3 * rows[i]["tri"] for i, node in mmb["nodes"].items()):
        raise ValueError("Binary and JSON descendant or face counts disagree")
    leaf_owner = {}
    stack = [(i, i) for i in selected]
    visited = set()
    stage_quotas = []
    while stack:
        node, parent = stack.pop()
        if node in visited:
            raise ValueError("Repeated descendant across selected branches")
        visited.add(node)
        children = mmb["nodes"][node]["children"]
        if children:
            incoming = sum(rows[c]["tri"] for c in children)
            stage_quotas.append({"node": node, "level": rows[node]["level"],
                                 "children": len(children), "input_faces": incoming,
                                 "output_faces": rows[node]["tri"]})
            stack.extend((c, parent) for c in children)
        else:
            leaf_owner[node] = parent
    if sorted(leaf_owner) != sorted(leaves):
        raise ValueError("Selected cut does not partition the original leaves")
    input_faces = source_face_counter(vertices, source_triangles)
    decoded_leaves = Counter()
    face_leaves = {}
    for leaf in leaves:
        node = mmb["nodes"][leaf]
        if node["children"] or any(v >= mmb["sourceCount"] for v in node["indices"]):
            raise ValueError("Base leaf references descendants or generated vertices")
        for _, submesh, face in node_triangles(node, vertices, mmb):
            key = (submesh, oriented_face_key(face))
            decoded_leaves[key] += 1
            face_leaves[key] = leaf
    decoded_cut = Counter(position_key(face) for node in selected
                          for _, _, face in node_triangles(mmb["nodes"][node], vertices, mmb))
    coords, faces = load_binary_xyz_ply(ply)
    direct = compare_cut(decoded_cut, Counter(position_key(coords[face]) for face in faces))
    record = {
        "asset": build.name, "source": str(source), "graph": str(metadata),
        "source_sha256": digest(source), "graph_sha256": digest(metadata),
        "mmb_sha256": digest(binary), "ply_sha256": digest(ply),
        "source_faces": sum(input_faces.values()), "leaf_faces": sum(decoded_leaves.values()),
        "source_vertices": len(vertices), "base_leaves": len(leaves), "selected_faces": len(faces),
        "exact_leaf_coverage": decoded_leaves == input_faces, "selected_nodes": len(selected),
        "intermediate_stages": len(stage_quotas),
        "merges": sum(r["children"] > 1 for r in stage_quotas),
        "count_incompatible_stages": [r for r in stage_quotas
                                      if r["input_faces"] <= r["output_faces"]
                                      or (r["input_faces"] - r["output_faces"]) % 2],
        "selected_cut_coordinate_check": direct,
        "status": "verified" if decoded_leaves == input_faces and direct["verified"] else "mismatch",
    }
    if owner_dir is None or record["status"] != "verified":
        return record
    if any(n != 1 for n in input_faces.values()):
        raise ValueError("Exact coverage leaves ambiguous source face ownership")
    positions = np.asarray([v[0] for v in vertices], dtype=np.float32)
    points, weld = np.unique(positions, axis=0, return_inverse=True)
    triangles, source_leaves = [], []
    for submesh, face in source_triangles:
        corners = [vertices[i][0] + vertices[i][1] + vertices[i][2] for i in face]
        triangles.append(face)
        source_leaves.append(face_leaves[submesh, oriented_face_key(corners)])
    source_owner = np.asarray([leaf_owner[i] for i in source_leaves], dtype=np.int64)
    source_counts = Counter(source_owner.tolist())
    if any(source_counts[i] != rows[i]["baseTri"] for i in selected):
        raise ValueError("Exact source ownership does not match archived per-node source counts")
    npz = owner_dir / f"{build.name}.npz"
    with npz.open("xb") as handle:
        np.savez_compressed(handle, points=points, faces=weld[np.asarray(triangles, dtype=np.int64)],
                            leaf_ids=np.asarray(source_leaves, dtype=np.int64), owners=source_owner,
                            selected=np.asarray(selected, dtype=np.int64),
                            quotas=np.asarray([rows[i]["tri"] for i in selected], dtype=np.int64))
    return {**record, "source_slots_sidecar_sha256": digest(npz),
            "node_source_faces": [source_counts[i] for i in selected]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", required=True, action="append", nargs=2, type=Path,
                        metavar=("SOURCE_OBJ", "BUILD_DIRECTORY"))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--ownership-dir", type=Path)
    args = parser.parse_args()
    if args.ownership_dir is not None:
        args.ownership_dir.mkdir(parents=True, exist_ok=False)
    rows = []
    for source, build in args.pair:
        result = verify(source, build, args.ownership_dir)
        rows.append(result)
        print(build.name, result["status"], result["selected_cut_coordinate_check"], flush=True)
    result = {"script_sha256": digest(Path(__file__)), "assets": rows}
    with args.out.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    main()

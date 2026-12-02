#!/usr/bin/env python3
"""Build matched direct and staged cuts from two verified Linux DAGs."""

import argparse
from collections import Counter
import json
from pathlib import Path
import time

import numpy as np

from preflight_appearance_meshes import export_appearance_objs, same_boundary
from preflight_base_cut_seams import ROOT, digest, load_obj, welded
from prepare_base_cut_controls import audit
from prepare_base_cut_quotas import audit_patch
from prepare_endpoint_quota_control import EndpointQEM
from score_endpoint_quota_control import read
from verify_linux_dag_lineage import compare_cut, position_key
from audit_mixed_group_cut_geometry import node_triangles, parse_obj_import_order, read_mmb
from ply_io import load_binary_xyz_ply


class Ineligible(ValueError):
    pass


def compact(points, faces):
    used, indices = np.unique(faces, return_inverse=True)
    return points[used], indices.reshape(-1, 3)


def normalize(points, frame):
    return ((points - np.asarray(frame["center"])) / frame["radius"]).astype(np.float32).astype(np.float64)


def boundary_match(audit_a, audit_b):
    return (audit_a[1] == audit_b[1]
            and same_boundary({(0, *edge) for edge in audit_a[0]},
                              {(0, *edge) for edge in audit_b[0]}))


def combine(parts):
    points, faces = [], []
    offset = 0
    for p, f in parts:
        points.append(p)
        faces.append(f + offset)
        offset += len(p)
    return welded(np.concatenate(points), np.concatenate(faces))


def solve(points, triangles, original, total_incidence, quota):
    used, indices = np.unique(triangles, return_inverse=True)
    external = np.bincount(original.ravel(), minlength=len(points))[used] < total_incidence[used]
    local = indices.reshape(-1, 3)
    locks = np.flatnonzero(external)
    model = EndpointQEM(points[used], local, locks, np.zeros(len(local), dtype=np.int64),
                        np.array([quota]), True)
    actual = model.advance(quota)
    if actual != quota:
        raise Ineligible(f"Reached {actual} instead of {quota} faces")
    faces = model.f[model.alive]
    if not np.array_equal(model.p[locks], points[used[locks]]) or not model.check_seams():
        raise Ineligible("Source interface positions or edges changed")
    result = used[faces]
    if audit_patch(points, result) != audit_patch(points, original):
        raise Ineligible("Oriented source boundary or cut-open topology changed")
    return result


def prepare(row, source_receipt, sidecars, output):
    started = time.perf_counter()
    slug = row["asset"]
    graph_path = ROOT / row["graph"].replace(chr(92), "/")
    original_obj = ROOT / row["source"].replace(chr(92), "/")
    build = graph_path.parent
    sidecar = sidecars / f"{slug}.npz"
    for path, key in ((graph_path, "graph_sha256"), (original_obj, "source_sha256"),
                      (sidecar, "source_slots_sidecar_sha256"),
                      (build / "selected.ply", "ply_sha256"), (build / "lod_graph.mmb", "mmb_sha256")):
        if digest(path) != row[key]:
            raise ValueError(f"Source lineage hash changed: {path}")
    graph = read(graph_path)
    nodes = {n["id"]: n for n in graph["dag"]}
    with np.load(sidecar, allow_pickle=False) as data:
        points, faces, leaf_ids, selected, quotas = (data[k] for k in
                                                   ("points", "faces", "leaf_ids", "selected", "quotas"))
    if selected.tolist() != graph["selectedNodes"] or quotas.tolist() != [nodes[i]["tri"] for i in selected]:
        raise ValueError("Source sidecar disagrees with selected cuts")
    ref = source_receipt["geometry_inputs"]["reference_full"]
    ref_path = Path(ref["path"])
    if digest(ref_path) != ref["sha256"] or source_receipt["source_sha256"] != row["source_sha256"]:
        raise ValueError("Image reference differs from the exact source")
    archive_dir = ref_path.parent.parent
    receipt = next((archive_dir / name for name in ("export-receipt.json", "eligibility.json")
                    if (archive_dir / name).is_file()), None)
    if receipt is None:
        raise ValueError(f"Missing source frame: {archive_dir}")
    frame = read(receipt)["source_frame"]
    if len(faces) != row["source_faces"] or len(np.unique(faces)) != len(points):
        raise ValueError("Unexpected source vertex or face count")
    points = normalize(points, frame)
    normalized_ref = load_obj(ref_path)
    ref_audit = audit(*normalized_ref)
    if not boundary_match(ref_audit, audit(points, faces)):
        raise ValueError("Normalized original source topology differs from reference")
    incidence = np.bincount(faces.ravel(), minlength=len(points))
    patch_slots = {i: np.flatnonzero(leaf_ids == i) for i in graph["leaves"]}

    def original_slots(node):
        if node not in patch_slots:
            patch_slots[node] = np.sort(np.concatenate([original_slots(c) for c in nodes[node]["children"]]))
        return patch_slots[node]

    stages = {}

    def replay(node):
        children = nodes[node]["children"]
        if not children:
            return faces[original_slots(node)]
        inputs = [replay(c) for c in children]
        stage = {"input_count": sum(len(x) for x in inputs if x is not None),
                 "expected_count": nodes[node]["tri"], "children": len(children)}
        stages[node] = stage
        if any(x is None for x in inputs):
            stage.update(status="unavailable_child")
            return None
        try:
            result = solve(points, np.concatenate(inputs), faces[original_slots(node)], incidence,
                           nodes[node]["tri"])
        except (Ineligible, ValueError) as error:
            stage.update(status="ineligible", reason=str(error))
            return None
        stage.update(status="eligible", faces=len(result))
        return result

    raw, native_faces = load_binary_xyz_ply(build / "selected.ply")
    if len(native_faces) != int(quotas.sum()):
        raise ValueError("Selected PLY cannot be partitioned by node quota")
    native_vertices = normalize(raw, frame)
    imported, _, _ = parse_obj_import_order(original_obj)
    mmb = read_mmb(build / "lod_graph.mmb", selected.tolist())
    direct_parts, staged_parts = [], []
    roots = []
    cursor = 0
    for node, quota in zip(selected.tolist(), quotas.tolist(), strict=True):
        patch = native_faces[cursor:cursor + quota]
        cursor += quota
        expected = Counter(position_key(face) for _, _, face in node_triangles(
            mmb["nodes"][node], imported, mmb))
        if not compare_cut(expected, Counter(position_key(raw[f]) for f in patch))["verified"]:
            raise ValueError(f"Native selected triangle slice differs from node {node}")
        x, y = welded(*compact(native_vertices, patch))
        native = (x, y)
        original = faces[original_slots(node)]
        root = {"node": node, "target_faces": quota, "source_faces": len(original)}
        direct = None
        try:
            direct = solve(points, original, original, incidence, quota)
        except (Ineligible, ValueError) as error:
            root["direct_failure"] = str(error)
        staged = replay(node)
        if staged is None:
            root["staged_failure"] = stages[node]["status"]
        if direct is not None and staged is not None and not boundary_match(
                audit_patch(points, original), audit_patch(x, y)):
            root["native_interface_failure"] = True
        if direct is None or staged is None or root.get("native_interface_failure"):
            direct_parts.append(native)
            staged_parts.append(native)
            root["status"] = "native_fallback"
        else:
            direct_parts.append(compact(points, direct))
            staged_parts.append(compact(points, staged))
            root["status"] = "paired"
        roots.append(root)
    # Native and reconstructed patches can differ by one float32 rounding step
    # at anchored seams. Snap only uniquely identified source boundary vertices.
    from scipy.spatial import cKDTree
    source_tree = cKDTree(points)
    for i, (p, f) in enumerate(direct_parts):
        if roots[i]["status"] == "native_fallback":
            p = p.copy()
            b, _ = audit_patch(p, f)
            keys = {tuple(v): i for i, v in enumerate(p)}
            indices = [keys[v] for v in {u for edge in b for u in edge}]
            distance, nearest = source_tree.query(p[indices], k=2)
            pick = (distance[:, 0] > 0) & (distance[:, 0] <= np.finfo(np.float32).eps)
            if np.any(distance[pick, 1] <= np.finfo(np.float32).eps):
                raise ValueError("Ambiguous native seam position in mixed output")
            p[np.asarray(indices, dtype=np.int64)[pick]] = points[nearest[pick, 0]]
            direct_parts[i] = staged_parts[i] = (p, f)
    paired = {item["node"] for item in roots if item["status"] == "paired"}
    stack = list(paired)
    paired_merges = 0
    while stack:
        children = nodes[stack.pop()]["children"]
        paired_merges += len(children) > 1
        stack.extend(children)
    geometry = {"linux_native": welded(native_vertices, native_faces)}
    report = {"asset": slug, "source_faces": len(faces), "target_faces": int(quotas.sum()),
              "reference_sha256": ref["sha256"], "frame_receipt_sha256": digest(receipt),
              "eligible_source_faces": sum(r["source_faces"] for r in roots if r["status"] == "paired"),
              "paired_nodes": len(paired), "paired_merges": paired_merges,
              "roots": roots, "stages": stages}
    if not paired:
        return {**report, "status": "no_matched_nodes"}
    geometry.update(direct=combine(direct_parts), staged=combine(staged_parts))
    for arm, (p, f) in geometry.items():
        try:
            if len(f) != int(quotas.sum()) or not boundary_match(ref_audit, audit(p, f)):
                raise ValueError("Final face/boundary/topology mismatch")
        except ValueError as error:
            return {**report, "status": "assembly_ineligible", "arm": arm, "reason": str(error)}
    result = export_appearance_objs(output / slug, geometry)
    return {**report, "status": "eligible", "obj_sha256": result,
            "seconds": time.perf_counter() - started}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sidecars", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    lineage = ROOT / "tools/mmtrain/linux_dag_lineage_preflight_20261202.json"
    archived = ROOT / "tools/mmtrain/operator_floor_decomposition_20261201.json"
    refs = {a["asset"]: a for a in read(archived)["assets"]}
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    for row in read(lineage)["assets"]:
        result = prepare(row, refs[row["asset"]], args.sidecars, args.out)
        rows.append(result)
        print(row["asset"], result["status"], result["eligible_source_faces"],
              "paired merges", result["paired_merges"], flush=True)
    artifact = {"status": "complete", "lineage_sha256": digest(lineage),
                "image_archive_sha256": digest(archived), "script_sha256": digest(Path(__file__)),
                "assets": rows}
    (args.out / "geometry_receipt.json").write_text(json.dumps(artifact, indent=2) + "\n",
                                                  encoding="utf-8")


if __name__ == "__main__":
    main()

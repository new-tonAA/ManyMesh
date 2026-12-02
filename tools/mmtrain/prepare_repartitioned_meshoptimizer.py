#!/usr/bin/env python3
"""Move fixed seams inside balanced pairs and compare the same stock solver."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import subprocess
import time

import numpy as np

from check_partition_patch_compatibility import compact, link_ports
from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, edge_incidence
from prepare_base_cut_quotas import audit_patch, lock_owners
from prepare_partition_meshoptimizer import HELPER
from prepare_synchronized_seams import directed_boundary, pair_blocks, read, verify_block_states

ARMS = ("compact_partition", "angular_partition")
ORIGINAL = "compatible_meshoptimizer"
WASM = ROOT / "third_party/meshoptimizer/js/meshopt_simplifier.js"


def components(neighbors, subset):
    remaining = set(subset)
    while remaining:
        pending = [remaining.pop()]
        component = []
        while pending:
            i = pending.pop()
            component.append(i)
            found = remaining.intersection(neighbors[i])
            remaining.difference_update(found)
            pending.extend(found)
        yield component


def dual_edges(faces):
    return [tuple(use[0] for use in uses) for uses in edge_incidence(faces).values() if len(uses) == 2]


def surface_type(points, faces):
    """Characterize each cut-open orientable component by chi and border loops."""
    neighbors = [set() for _ in faces]
    for i, j in dual_edges(faces):
        neighbors[i].add(j)
        neighbors[j].add(i)
    signature = []
    for component in components(neighbors, range(len(faces))):
        patch = faces[component]
        _, descriptor = audit_patch(points, patch)
        [(chi, edge_count)] = descriptor
        border = {tuple(sorted(edge)) for edge in directed_boundary(patch)}
        if len(border) != edge_count:
            raise ValueError("Cut-open border edge count differs from directed incidence")
        adjacency = {edge: set() for edge in border}
        for vertex, ends in link_ports(patch, {v for edge in border for v in edge}).items():
            for fan in ends:
                if fan:
                    a, b = (tuple(sorted((vertex, v))) for v in fan)
                    adjacency[a].add(b)
                    adjacency[b].add(a)
        if any(len(neighbors) != 2 for neighbors in adjacency.values()):
            raise ValueError("Cut-open border walk is not a collection of loops")
        loops = sum(1 for _ in components(adjacency, border))
        signature.append((chi, loops))
    return sorted(signature)


def exchange(labels, weights, neighbors, fixed):
    """Choose balanced, component-preserving downhill moves of two faces."""
    labels = labels.copy()

    def counts():
        return tuple(sum(1 for _ in components(neighbors, np.flatnonzero(labels == side))) for side in (0, 1))

    topology = counts()
    for _ in range(12):
        gain = {i: sum(w if labels[i] != labels[j] else -w for j, w in links.items())
                for i, links in enumerate(weights) if not fixed[i] and any(labels[j] != labels[i] for j in links)}
        candidates = []
        for a in (i for i in gain if labels[i] == 0):
            for b in (i for i in gain if labels[i] == 1):
                improvement = gain[a] + gain[b] - 2 * weights[a].get(b, 0.0)
                if improvement > 1e-12:
                    candidates.append((-improvement, a, b))
        for _, a, b in sorted(candidates):
            labels[a], labels[b] = 1, 0
            if counts() == topology:
                break
            labels[a], labels[b] = 0, 1
        else:
            break
    return labels


def retile(points, faces, original, exterior):
    edges = dual_edges(faces)
    a, b, c = points[faces].transpose(1, 0, 2)
    normals = np.cross(b - a, c - a)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    probability = {edge: float(np.arccos(np.clip(normals[edge[0]] @ normals[edge[1]], -1, 1)) / np.pi)
                   for edge in edges}
    neighbors = [set() for _ in faces]
    for i, j in edges:
        neighbors[i].add(j)
        neighbors[j].add(i)
    fixed = np.isin(faces, exterior).any(axis=1)

    def statistics(labels):
        cut = [e for e in edges if labels[e[0]] != labels[e[1]]]
        return {"cut_edges": len(cut), "angular_cut_cost": sum(1 - 0.75 * probability[e] for e in cut),
                "mean_opposite_facing_probability": float(np.mean([probability[e] for e in cut])) if cut else 0.0}

    layouts, measures = {}, {ORIGINAL: statistics(original)}
    for arm, tilt in zip(ARMS, (0.0, 0.75), strict=True):
        weights = [dict() for _ in faces]
        for (i, j), value in probability.items():
            weights[i][j] = weights[j][i] = 1.0 - tilt * value
        labels = exchange(original, weights, neighbors, fixed)
        layouts[arm] = [faces[labels == side] for side in (0, 1)]
        measures[arm] = {**statistics(labels), "moved_face_indices": np.flatnonzero(labels != original).tolist()}
        if np.any(labels[fixed] != original[fixed]):
            raise ValueError("Repartition changed an exterior face owner")
    return layouts, measures


def simplify(points, requests, folder):
    original_indices, wire = [], []
    for faces, quota in requests:
        used, indices = np.unique(faces, return_inverse=True)
        original_indices.append(used)
        wire.append({"positions": points[used].ravel().tolist(), "indices": indices.ravel().tolist(),
                     "quota": int(quota)})
    request, response = folder / "request.json", folder / "response.json"
    request.write_text(json.dumps(wire, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    command = ["node", str(HELPER), str(request), str(response)]
    start = time.perf_counter()
    subprocess.run(command, check=True, timeout=180)
    elapsed = time.perf_counter() - start
    geometry = []
    for entry, used in zip(read(response), original_indices, strict=True):
        indices = np.asarray(entry["indices"], dtype=np.int64)
        if indices.ndim != 1 or len(indices) % 3 or np.any(indices < 0) or np.any(indices >= len(used)):
            raise ValueError("Invalid meshoptimizer response indices")
        geometry.append(used[indices.reshape(-1, 3)])
    return geometry, {"request_sha256": digest(request), "response_sha256": digest(response),
                      "node_seconds": elapsed, "command": command}


def check_pair(points, sides, reduced, quotas, exterior):
    protected = set(np.intersect1d(*sides)) | set(exterior)
    for src, cut, quota in zip(sides, reduced, quotas, strict=True):
        if len(cut) != quota:
            raise ValueError(f"Simplifier reached {len(cut)} faces for quota {quota}")
        if audit_patch(points, src) != audit_patch(points, cut) or link_ports(src, protected) != link_ports(cut, protected):
            raise ValueError("Simplification changed patch boundary, topology or protected vertex fan")
    labels = np.repeat((0, 1), [len(s) for s in sides])
    new_labels = np.repeat((0, 1), [len(s) for s in reduced])
    if lock_owners(np.concatenate(sides), labels, protected) != lock_owners(np.concatenate(reduced), new_labels, protected):
        raise ValueError("Simplification changed protected vertex ownership")


def prepare(job):
    row, assignment, seam_root, ownership_root, out = job
    start = time.perf_counter()
    slug = row["asset"]
    owner_path, seam_path = ownership_root / f"{slug}.npz", seam_root / f"{slug}.npz"
    if digest(owner_path) != assignment["ownership_sha256"] or digest(seam_path) != assignment["seams_sha256"]:
        raise ValueError(f"Frozen source facets changed: {slug}")
    with np.load(owner_path, allow_pickle=False) as data:
        owners, quotas, nodes = (data[k] for k in ("owners", "quotas", "nodes"))
    with np.load(seam_path, allow_pickle=False) as data:
        points, faces = (data[k] for k in ("points", "faces"))
    directory = out / slug
    directory.mkdir()
    originals = [faces[owners == i] for i in range(len(nodes))]
    requests = list(zip(originals, quotas, strict=True))
    source_incidence = np.bincount(faces.ravel(), minlength=len(points))
    pairs = pair_blocks(faces, owners, originals, quotas)
    cases, diagnostics = {}, []
    for pair in pairs:
        if len(pair) == 1:
            continue
        a, b = (originals[i] for i in pair)
        source = np.concatenate((a, b))
        incidence = np.bincount(source.ravel(), minlength=len(points))
        physical = np.array(sorted({v for e in directed_boundary(source) for v in e}), dtype=np.int64)
        exterior = np.union1d(physical, np.flatnonzero((incidence > 0) & (incidence < source_incidence)))
        labels = np.repeat((0, 1), (len(a), len(b)))
        layout, stats = retile(points, source, labels, exterior)
        record = {"nodes": [int(nodes[i]) for i in pair], "source_faces": [len(a), len(b)],
                  "quotas": [int(quotas[i]) for i in pair], "objectives": stats}
        diagnostics.append(record)
        if not any(stats[arm]["moved_face_indices"] for arm in ARMS):
            record["status"] = "no_op"
            continue
        try:
            signature = [surface_type(points, side) for side in (a, b)]
            for arm, sides in layout.items():
                if [len(s) for s in sides] != [len(a), len(b)]:
                    raise ValueError("Source face counts changed during balanced exchange")
                if [surface_type(points, side) for side in sides] != signature:
                    raise ValueError(f"{arm}: repartition changed cut-open surface type")
        except ValueError as error:
            record.update(status="fallback", reason=str(error))
            continue
        starts = {}
        for arm, sides in layout.items():
            starts[arm] = len(requests)
            requests.extend((side, quotas[i]) for side, i in zip(sides, pair, strict=True))
        cases[pair] = layout, starts, exterior, record

    reduced, worker = simplify(points, requests, directory)
    stock = reduced[:len(nodes)]
    stock_manifest = export_appearance_objs(directory / "replay", {ORIGINAL: compact(points, np.concatenate(stock))})
    if stock_manifest != row["obj_sha256"] or sum(map(len, stock)) != row["target_faces"]:
        raise ValueError(f"Archived compatible stock did not replay: {slug}")
    sources = {arm: originals.copy() for arm in ARMS}
    outputs = {arm: stock.copy() for arm in ARMS}
    coverage = 0
    for pair, (layout, starts, exterior, record) in cases.items():
        choices = {arm: reduced[begin:begin + 2] for arm, begin in starts.items()}
        try:
            for arm in ARMS:
                try:
                    check_pair(points, layout[arm], choices[arm], record["quotas"], exterior)
                except ValueError as error:
                    raise ValueError(f"{arm}: {error}") from error
        except ValueError as error:
            record.update(status="fallback", reason=str(error))
            continue
        for arm in ARMS:
            for node, source, cut in zip(pair, layout[arm], choices[arm], strict=True):
                sources[arm][node], outputs[arm][node] = source, cut
        distinct = stats_distinct(record)
        record.update(status="admitted", distinct=distinct)
        if distinct:
            coverage += sum(record["source_faces"])

    result = {"asset": slug, "group": row["group"], "target_faces": row["target_faces"], "source_faces": len(faces),
              "node_quotas": quotas.tolist(), "distinct_partition_source_faces": coverage, "pairs": diagnostics,
              "replay_obj_sha256": stock_manifest, **worker}
    try:
        for arm in ARMS:
            fixed = [{"source": s, **dict.fromkeys(("locked", "synchronized", "union"), t)}
                     for s, t in zip(sources[arm], outputs[arm], strict=True)]
            verify_block_states(points, fixed, row["target_faces"], faces)
        atomic = [{"source": np.concatenate([originals[i] for i in pair]),
                   "locked": np.concatenate([outputs[ARMS[0]][i] for i in pair]),
                   "synchronized": np.concatenate([outputs[ARMS[1]][i] for i in pair]),
                   "union": np.concatenate([stock[i] for i in pair])} for pair in pairs]
        verify_block_states(points, atomic, row["target_faces"], faces)
    except ValueError as error:
        return {**result, "status": "ineligible", "reason": str(error)}
    hashes = export_appearance_objs(directory, {arm: compact(points, np.concatenate(outputs[arm])) for arm in ARMS})
    return {**result, "status": "eligible", "obj_sha256": hashes, "seconds": time.perf_counter() - start}


def stats_distinct(record):
    return (record["objectives"][ARMS[0]]["moved_face_indices"]
            != record["objectives"][ARMS[1]]["moved_face_indices"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ownership", type=Path, required=True)
    parser.add_argument("--seams", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    records = ROOT / "tools/mmtrain"
    bc3 = records / "base_cut_bc3_geometry_20261202.json"
    bc6 = records / "base_cut_bc6_geometry_20261203.json"
    bc7 = records / "base_cut_bc7_geometry_20261203.json"
    ancestry, old_solver, compatible, owner = map(read, (bc3, bc6, bc7, args.ownership))
    if (ancestry["bc2_ownership_sha256"] != digest(args.ownership)
            or owner["seam_receipt_sha256"] != digest(args.seams)
            or compatible["bc6_geometry_sha256"] != digest(bc6)
            or old_solver["helper_sha256"] != digest(HELPER) or old_solver["wasm_module_sha256"] != digest(WASM)):
        raise ValueError("Archived partition, source or stock WASM lineage changed")
    rows = [r for r in compatible["assets"] if r["status"] == "eligible"]
    if len(rows) != 12:
        raise ValueError("Expected the 12 frozen BC-7 assets")
    assignments = {r["asset"]: r for r in owner["assets"]}
    args.out.mkdir(parents=True, exist_ok=False)
    results = []
    jobs = [(r, assignments[r["asset"]], args.seams.parent, args.ownership.parent, args.out) for r in rows]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for row in pool.map(prepare, jobs):
            results.append(row)
            print(row["asset"], row["status"], row["distinct_partition_source_faces"], row.get("reason", ""), flush=True)
    data = {"status": "complete", "bc7_geometry_sha256": digest(bc7), "script_sha256": digest(Path(__file__)),
            "helper_sha256": digest(HELPER), "wasm_sha256": digest(WASM),
            "node_version": subprocess.check_output(["node", "--version"], text=True).strip(), "assets": results}
    (args.out / "geometry_receipt.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

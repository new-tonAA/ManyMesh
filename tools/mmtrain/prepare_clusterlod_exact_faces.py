#!/usr/bin/env python3
"""Export stock level-one cuts and retarget the fixed BC-15 groups to them."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import time

import numpy as np

from audit_base_cut_quota_scores import read
from bench_upstream_clusterlod import OBJ_SCALE, canonical_faces, restore_indices, run_demo, write_obj
from check_partition_patch_compatibility import compact, link_ports
from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, load_obj, welded
from prepare_base_cut_controls import audit
from prepare_base_cut_quotas import audit_patch
from prepare_grouped_meshoptimizer import ARMS, assemble, cluster_groups
from prepare_repartitioned_meshoptimizer import HELPER, WASM
from run_operator_floor_decomposition_20261201 import write_json

UPSTREAM = "9e1f07b159d3cb777f1c67ed31fc11fd117986f4"
DEMO_SHA256 = "53d61bc0553c48df0127d0aa8b337250980e7244c4fb938413597d319019f91b"
STOCK = "clusterlod_v13"
GROUPED = "retargeted_group_8"
OFFSETS = (0, 2, -2, 4, -4, 8, -8, 16, -16, 32, -32, 64, -64)


def export_stock(full, demo, folder):
    points, faces = welded(full[0].astype(np.float32), full[1])
    scaled = points * OBJ_SCALE
    slots, first = np.unique(faces, return_index=True)
    order = slots[np.argsort(first)]
    obj = folder / "stock_input.obj"
    write_obj(obj, scaled, faces)
    captures = []
    stock = None
    for level in (0, 1):
        positions, indices, clusters, elapsed, _ = run_demo(demo, obj, level, folder)
        restored = restore_indices(positions, indices, scaled, order)
        capture = {"level": level, "faces": len(restored), "clusters": len(clusters), "wall_ms": elapsed,
                   "command": [str(demo), "-n", str(obj)], "dump": str(level),
                   "raw_sha256": digest(folder / f"cut-{level}.obj"),
                   "log_sha256": digest(folder / f"cut-{level}.log")}
        if level == 0:
            if not np.array_equal(canonical_faces(restored), canonical_faces(faces)):
                raise ValueError("Unmodified demo level zero did not cover the same oriented source triangles")
        else:
            stock = compact(points, restored)
        captures.append(capture)
    return stock, {"input_sha256": digest(obj), "captures": captures}


def exact_split(options, ideal, quotas, target):
    """Choose a deterministic exact-sum quota vector over verified group outputs."""
    remaining = [(0, 0)]
    for choices in reversed(options):
        lo, hi = remaining[-1]
        remaining.append((lo + min(choices), hi + max(choices)))
    totals = {0: (0.0, ())}
    for i, choices in enumerate(options):
        lo, hi = remaining[len(options) - 1 - i]
        next_totals = {}
        for subtotal, (cost, path) in sorted(totals.items()):
            for count in sorted(choices):
                current = subtotal + count
                if not current + lo <= target <= current + hi:
                    continue
                candidate = (cost + (count - ideal[i]) ** 2 / quotas[i], path + (count,))
                if current not in next_totals or candidate < next_totals[current]:
                    next_totals[current] = candidate
        totals = next_totals
    return totals.get(target)


def wire_patch(points, patch, quota):
    slots, inverse = np.unique(patch, return_inverse=True)
    return slots, {"positions": points[slots].ravel().tolist(), "indices": inverse.ravel().tolist(), "quota": quota}


def decoded(slots, result):
    indices = np.asarray(result["indices"], dtype=np.int64)
    if indices.ndim != 1 or len(indices) % 3 or np.any(indices < 0) or np.any(indices >= len(slots)):
        raise ValueError("WASM returned an invalid local index")
    return slots[indices.reshape(-1, 3)]


def corrected_worker(out):
    module = WASM.read_text(encoding="utf-8")
    original = "vertex_positions, vertex_positions.length, vertex_positions_stride * 4"
    replacement = "vertex_positions, vertex_positions.length / vertex_positions_stride, vertex_positions_stride * 4"
    if module.count(original) != 2:
        raise ValueError("Vendored wrapper does not match the two count call sites")
    patched = out / "count_corrected_module.cjs"
    patched.write_text(module.replace(original, replacement), encoding="utf-8", newline="\n")
    worker = HELPER.read_text(encoding="utf-8")
    original_import = 'require(path.resolve(__dirname,\n    "../../third_party/meshoptimizer/js/meshopt_simplifier.js"))'
    if worker.count(original_import) != 1:
        raise ValueError("Vendored batch worker does not match frozen source")
    runner = out / "count_corrected_worker.cjs"
    runner.write_text(worker.replace(original_import, 'require("./count_corrected_module.cjs")'),
                      encoding="utf-8", newline="\n")
    return runner, digest(patched)


def run_corrected(points, patches, requests, folder, helper):
    slots, wire = zip(*(wire_patch(points, patches[i], q) for i, q in requests), strict=True)
    measurements = []
    for label, payload in (("forward", wire), ("reverse", wire[::-1])):
        request, response = folder / f"{label}_request.json", folder / f"{label}_response.json"
        request.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False), encoding="utf-8", newline="\n")
        command = ["node", str(helper), str(request), str(response)]
        start = time.perf_counter()
        subprocess.run(command, check=True, timeout=180)
        measurements.append({"request_sha256": digest(request), "response_sha256": digest(response),
                             "wall_seconds": time.perf_counter() - start, "command": command})
    forward, reverse = (read(folder / f"{name}_response.json") for name in ("forward", "reverse"))
    if forward != reverse[::-1]:
        raise ValueError("Corrected WASM outputs still depend on the batch order")
    return [decoded(s, r) for s, r in zip(slots, forward, strict=True)], measurements


def replay_groups(row, args, nodes, points, faces, owners, originals, quotas, members, singles, folder):
    worker_dir = args.bc15_run / row["asset"]
    request, response = worker_dir / "request.json", worker_dir / "response.json"
    if digest(request) != row["worker"]["request_sha256"] or digest(response) != row["worker"]["response_sha256"]:
        raise ValueError("Original grouped worker archive changed")
    levels, _ = cluster_groups(faces, owners, len(nodes))
    groups = sorted({g for level in levels.values() for g in level if len(g) > 1})
    outputs = {}
    for g, wire, result in zip(groups, read(request), read(response), strict=True):
        slots, expected = wire_patch(points, np.concatenate([originals[i] for i in g]), int(quotas[list(g)].sum()))
        if wire != expected:
            raise ValueError("Group order or source slots changed before replay")
        outputs[g] = decoded(slots, result)
    patches = []
    for g in members:
        if len(g) > 1:
            patches.append(outputs[tuple(g)])
        else:
            j = g[0]
            patches.append(decoded(np.unique(originals[j]), singles[j]))
    hashes = export_appearance_objs(folder, {ARMS[-1]: compact(points, np.concatenate(patches))})
    if hashes[f"{ARMS[-1]}.obj"] != row["arms"][ARMS[-1]]["obj_sha256"]:
        raise ValueError("Original group-eight archive did not reproduce the measured mesh bytes")
    return hashes[f"{ARMS[-1]}.obj"]


def retarget(row, assignment, args, target, folder, baseline_response):
    slug = row["asset"]
    owner_file, source_file = (path.parent / f"{slug}.npz" for path in (args.ownership, args.seams))
    response_file = args.bc6_run / slug / "response.json"
    if (digest(owner_file) != assignment["ownership_sha256"] or digest(source_file) != assignment["seams_sha256"]
            or digest(response_file) != baseline_response["response_sha256"]):
        raise ValueError("Frozen source or singleton response changed")
    with np.load(owner_file, allow_pickle=False) as data:
        owners, quotas, nodes = (data[k] for k in ("owners", "quotas", "nodes"))
    with np.load(source_file, allow_pickle=False) as data:
        points, faces = data["points"], data["faces"]
    originals = [faces[owners == i] for i in range(len(quotas))]
    node_slot = {int(node): i for i, node in enumerate(nodes)}
    group_ids = row["arms"][ARMS[-1]]["effective_groups"]
    members = [[node_slot[node] for node in group] for group in group_ids]
    patches = [np.concatenate([originals[j] for j in group]) for group in members]
    old = [int(quotas[group].sum()) for group in members]
    replay = replay_groups(row, args, nodes, points, faces, owners, originals, quotas, members, read(response_file), folder)
    ratio = target / sum(old)
    ideal = [q * ratio for q in old]

    requests = []
    for i, (patch, q, guess) in enumerate(zip(patches, old, ideal, strict=True)):
        center = q + 2 * round((guess - q) / 2)
        requests.extend((i, k) for k in sorted({q, *(center + off for off in OFFSETS)}) if 0 < k <= len(patch))
    outputs, worker = run_corrected(points, patches, requests, folder, args.worker)
    options = [{} for _ in members]
    failures = [{} for _ in members]
    full_incidence = np.bincount(faces.ravel(), minlength=len(points))
    signatures = []
    for patch in patches:
        incidence = np.bincount(patch.ravel(), minlength=len(points))
        shared = set(np.flatnonzero((incidence > 0) & (incidence < full_incidence)))
        signatures.append((audit_patch(points, patch), shared, link_ports(patch, shared)))
    for (i, count), result in zip(requests, outputs, strict=True):
        topo, shared, ports = signatures[i]
        try:
            if len(result) != count:
                raise ValueError(f"Reached {len(result)} of {count} faces")
            if audit_patch(points, result) != topo or link_ports(result, shared) != ports:
                raise ValueError("Group changed topology, border, or vertex-link ports")
        except ValueError as error:
            failures[i][str(count)] = str(error)
        else:
            options[i][count] = result

    records = [{"nodes": group, "old_quota": q, "source_faces": len(patch), "ideal_quota": guess,
                "admitted_quotas": sorted(option), "rejections": rejected}
               for group, q, patch, guess, option, rejected in zip(group_ids, old, patches, ideal, options, failures, strict=True)]
    receipt = {"groups": records, "replayed_sha256": replay, "worker": worker}
    if not all(options):
        return None, {**receipt, "status": "no_group_quota_options"}
    match = exact_split(options, ideal, old, target)
    if match is None:
        return None, {**receipt, "status": "no_exact_group_budget"}
    cost, selected = match
    receipt.update(quota_cost=cost, selected_quotas=list(selected))
    try:
        geometry = assemble(points, patches, [p[q] for p, q in zip(options, selected, strict=True)], audit(points, faces), target)
    except ValueError as error:
        return None, {**receipt, "status": "group_topology_exclusion", "reason": str(error)}
    return geometry, {**receipt, "status": "eligible"}


def prepare(row, atlas, assignment, args, baseline_response):
    start = time.perf_counter()
    slug = row["asset"]
    out = args.out / slug
    out.mkdir()
    source_item = atlas["geometry_inputs"]["reference_full"]
    path = Path(source_item["path"])
    if digest(path) != source_item["sha256"]:
        raise ValueError("Pinned full source OBJ changed")
    full = load_obj(path)
    if len(full[1]) != row["source_faces"] or atlas["candidate_faces"] != row["faces"]:
        raise ValueError("Source or target faces differ from BC-15")
    stock, upstream = export_stock(full, args.demo, out)
    target = len(stock[1])
    record = {"asset": slug, "group": row["group"], "source_faces": len(full[1]), "bc15_faces": row["faces"],
              "stock_faces": target, "source_sha256": source_item["sha256"], "stock": upstream}
    reference = audit(*full)
    try:
        if audit(*stock) != reference:
            raise ValueError("The directed original boundary or component signature changed")
    except ValueError as error:
        return {**record, "status": "stock_topology_exclusion", "reason": str(error), "seconds": time.perf_counter() - start}
    if 10 * abs(target - row["faces"]) > row["faces"]:
        return {**record, "status": "stock_outside_face_band", "seconds": time.perf_counter() - start}
    geometry, grouped = retarget(row, assignment, args, target, out, baseline_response)
    record.update(status=grouped["status"], grouped=grouped, seconds=time.perf_counter() - start)
    if geometry is not None:
        record["obj_sha256"] = export_appearance_objs(out, {STOCK: stock, GROUPED: geometry})
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("upstream", "demo", "ownership", "seams", "bc6-run", "bc15-run", "out"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    for name, value in vars(args).items():
        setattr(args, name, value.resolve())
    tools = ROOT / "tools/mmtrain"
    paths = {"bc15": tools / "base_cut_bc15_geometry_20261203.json", "atlas": tools / "operator_floor_decomposition_20261201.json",
             "bc6": tools / "base_cut_bc6_geometry_20261203.json", "bc3": tools / "base_cut_bc3_geometry_20261202.json",
             "protocol": tools / "BASE_CUT_BC16_PROTOCOL_20261203.md"}
    hashes = {f"{k}_sha256": digest(p) for k, p in paths.items()}
    bc15, atlas, bc6, bc3 = (read(paths[k]) for k in ("bc15", "atlas", "bc6", "bc3"))
    ownership = read(args.ownership)
    git = ["git", "-c", "core.autocrlf=true", "-c", "core.filemode=false", "-C", str(args.upstream)]
    revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    if (revision != UPSTREAM or subprocess.check_output([*git, "status", "--porcelain"], text=True).strip()
            or digest(args.demo) != DEMO_SHA256
            or bc15["bc6_geometry_sha256"] != hashes["bc6_sha256"] or bc6["bc3_geometry_sha256"] != hashes["bc3_sha256"]
            or bc3["bc2_ownership_sha256"] != digest(args.ownership) or ownership["seam_receipt_sha256"] != digest(args.seams)
            or bc6["helper_sha256"] != digest(HELPER) or bc6["wasm_module_sha256"] != digest(WASM)):
        raise ValueError("Upstream, original WASM worker, or frozen cohort lineage does not match")
    args.out.mkdir(parents=True, exist_ok=False)
    args.worker, corrected_hash = corrected_worker(args.out)
    originals, assignments, responses = ({r["asset"]: r for r in d["assets"]} for d in (atlas, ownership, bc6))
    os.environ.pop("CLRT", None)
    rows = []
    for row in bc15["assets"]:
        key = row["asset"]
        result = prepare(row, originals[key], assignments[key], args, responses[key])
        rows.append(result)
        print(key, result["status"], result["stock_faces"], result["bc15_faces"], flush=True)
    write_json(args.out / "geometry_receipt.json", {"status": "complete", "assets": rows, **hashes,
               "script_sha256": digest(Path(__file__)), "stock_revision": revision, "demo_sha256": DEMO_SHA256,
               "corrected_module_sha256": corrected_hash, "corrected_worker_sha256": digest(args.worker),
               "upstream_input_writer_sha256": digest(tools / "bench_upstream_clusterlod.py")})


if __name__ == "__main__":
    main()

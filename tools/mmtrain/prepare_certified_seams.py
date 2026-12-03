#!/usr/bin/env python3
"""Build the BC-12 certified shorter-seam control on the BC-11 cohort."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import subprocess
import time

import numpy as np
import scipy

from check_repartition_headroom import minimum_seam
from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest
from prepare_repartitioned_meshoptimizer import (
    HELPER, WASM, check_pair, compact, directed_boundary, dual_edges, surface_type,
    verify_block_states,
)
from score_endpoint_quota_control import read

BASE = "compact_partition"
ARM = "certified_partition"


def wire_entry(points, faces, quota):
    used, ids = np.unique(faces, return_inverse=True)
    return used, {"positions": points[used].ravel().tolist(), "indices": ids.ravel().tolist(), "quota": int(quota)}


def archived_batch(points, originals, quotas, nodes, prior, folder):
    request_path, response_path = folder / "request.json", folder / "response.json"
    if digest(request_path) != prior["request_sha256"] or digest(response_path) != prior["response_sha256"]:
        raise ValueError("Archived BC-11 worker inputs or output changed")
    request, response = read(request_path), read(response_path)
    source = list(zip(originals, quotas, strict=True))
    selected = list(range(len(source)))
    slot = {int(node): i for i, node in enumerate(nodes)}
    for row in prior["pairs"]:
        a, b = (slot[n] for n in row["nodes"])
        block = np.concatenate((originals[a], originals[b]))
        labels = np.repeat((0, 1), (len(originals[a]), len(originals[b])))
        if row["status"] == "no_op":
            continue
        layouts = []
        try:
            original_types = [surface_type(points, originals[i]) for i in (a, b)]
            for arm in (BASE, "angular_partition"):
                layout = labels.copy()
                moved = row["objectives"][arm]["moved_face_indices"]
                layout[moved] = 1 - layout[moved]
                sides = [block[layout == side] for side in (0, 1)]
                if [surface_type(points, p) for p in sides] != original_types:
                    raise ValueError("Invalid BC-11 source topology")
                layouts.extend(zip(sides, (quotas[a], quotas[b]), strict=True))
        except ValueError:
            if row["status"] != "fallback":
                raise
            continue
        if row["status"] == "admitted":
            selected[a], selected[b] = len(source), len(source) + 1
        source.extend(layouts)
    maps, replayed = zip(*(wire_entry(points, p, q) for p, q in source), strict=True)
    if list(replayed) != request or len(replayed) != len(response):
        raise ValueError("BC-11 worker batch does not replay in its original call order")
    return request, response, [maps[i][np.asarray(response[i]["indices"], dtype=np.int64).reshape(-1, 3)]
                               for i in selected]


def extend_batch(points, request, response, appended, folder):
    maps, wire = zip(*(wire_entry(points, p, q) for p, q in appended), strict=True) if appended else ((), ())
    ask, receive = folder / "request.json", folder / "response.json"
    ask.write_text(json.dumps(request + list(wire), allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    command = ["node", str(HELPER), str(ask), str(receive)]
    start = time.perf_counter()
    subprocess.run(command, check=True, timeout=180)
    result = read(receive)
    if result[:len(response)] != response or len(result) != len(response) + len(appended):
        raise ValueError("BC-11 WASM prefix changed when extending the batch")
    cuts = [used[np.asarray(row["indices"], dtype=np.int64).reshape(-1, 3)]
            for row, used in zip(result[len(response):], maps, strict=True)]
    return cuts, {"command": command, "request_sha256": digest(ask), "response_sha256": digest(receive),
                  "node_seconds": time.perf_counter() - start}


def compare_pair(points, block, labels, exterior, prior):
    edges = dual_edges(block)
    fixed = np.isin(block, exterior).any(axis=1)
    greedy = labels.copy()
    if prior["status"] == "admitted":
        moves = prior["objectives"][BASE]["moved_face_indices"]
        greedy[moves] = 1 - greedy[moves]
    greedy_edges = sum(int(greedy[a] != greedy[b]) for a, b in edges)
    if np.any(greedy[fixed] != labels[fixed]) or greedy.sum() != labels.sum():
        raise ValueError("Archived compact partition violates the frozen inputs")
    greedy_patches = [block[greedy == side] for side in (0, 1)]
    best, result = minimum_seam(labels, fixed, edges)
    record = {"nodes": prior["nodes"], "source_faces": prior["source_faces"], "greedy_edges": greedy_edges, **result}
    if best is None or not result["optimality_proven"]:
        return greedy_patches, None, {**record, "status": "uncertified"}
    if result["optimized_edges"] > greedy_edges:
        raise ValueError("Claimed minimum is worse than the feasible greedy cut")
    if result["optimized_edges"] == greedy_edges:
        return greedy_patches, None, {**record, "status": "no_shorter_cut"}
    patches = [block[best == side] for side in (0, 1)]
    try:
        if [surface_type(points, p) for p in patches] != [surface_type(points, block[labels == i]) for i in (0, 1)]:
            raise ValueError("Cut-open source surface type changed")
    except ValueError as error:
        return greedy_patches, None, {**record, "status": "source_ineligible", "reason": str(error)}
    return greedy_patches, patches, record


def prepare(job):
    prior, assignment, owner_root, seam_root, bc11_run, out = job
    start = time.perf_counter()
    slug = prior["asset"]
    owner_path, seam_path = owner_root / f"{slug}.npz", seam_root / f"{slug}.npz"
    if digest(owner_path) != assignment["ownership_sha256"] or digest(seam_path) != assignment["seams_sha256"]:
        raise ValueError(f"Frozen source files changed: {slug}")
    with np.load(owner_path, allow_pickle=False) as data:
        owners, quotas, nodes = (data[k] for k in ("owners", "quotas", "nodes"))
    with np.load(seam_path, allow_pickle=False) as data:
        points, faces = (data[k] for k in ("points", "faces"))
    total = int(quotas.sum())
    if quotas.tolist() != prior["node_quotas"] or total != prior["target_faces"]:
        raise ValueError(f"Frozen quotas changed: {slug}")
    slots = {int(n): i for i, n in enumerate(nodes)}
    originals = [faces[owners == i] for i in range(len(nodes))]
    greedy = originals.copy()
    proposals, pairs, diagnostics, used = [], [], [], set()
    global_inc = np.bincount(faces.ravel(), minlength=len(points))
    for past in prior["pairs"]:
        pair = tuple(slots[n] for n in past["nodes"])
        if len(pair) != 2 or used.intersection(pair):
            raise ValueError("BC-11 pairs must be disjoint")
        pairs.append(pair)
        used.update(pair)
        a, b = (originals[i] for i in pair)
        block = np.concatenate((a, b))
        inc = np.bincount(block.ravel(), minlength=len(points))
        physical = np.asarray(sorted({v for edge in directed_boundary(block) for v in edge}), dtype=np.int64)
        exterior = np.union1d(physical, np.flatnonzero((inc > 0) & (inc < global_inc)))
        labels = np.repeat((0, 1), (len(a), len(b)))
        old, new, record = compare_pair(points, block, labels, exterior, past)
        diagnostics.append(record)
        for node, patch in zip(pair, old, strict=True):
            greedy[node] = patch
        if new is not None:
            proposals.append((pair, new, exterior, record))
    pairs.extend((i,) for i in range(len(nodes)) if i not in used)

    requests = []
    for pair, patches, _, _ in proposals:
        requests.extend((p, quotas[i]) for i, p in zip(pair, patches, strict=True))
    directory = out / slug
    directory.mkdir()
    request, response, replay = archived_batch(points, originals, quotas, nodes, prior, bc11_run / slug)
    reduced, worker = extend_batch(points, request, response, requests, directory)
    replay_hash = export_appearance_objs(directory / "replay", {BASE: compact(points, np.concatenate(replay))})
    if replay_hash != {k: prior["obj_sha256"][k] for k in (BASE + ".obj", "neutral.mtl")}:
        raise ValueError(f"BC-11 compact hash replay failed: {slug}")
    outputs, candidate_sources = replay.copy(), greedy.copy()
    accepted_faces = 0
    for k, (pair, patches, exterior, record) in enumerate(proposals):
        begin = 2 * k
        candidate = reduced[begin:begin + 2]
        try:
            check_pair(points, patches, candidate, [quotas[i] for i in pair], exterior)
        except ValueError as error:
            record.update(status="simplification_ineligible", reason=str(error))
            continue
        record["status"] = "accepted"
        accepted_faces += sum(record["source_faces"])
        for i, source, cut in zip(pair, patches, candidate, strict=True):
            candidate_sources[i], outputs[i] = source, cut

    result = {"asset": slug, "group": prior["group"], "target_faces": total, "source_faces": len(faces),
              "node_quotas": quotas.tolist(), "accepted_source_faces": accepted_faces,
              "replay_obj_sha256": replay_hash, "pairs": diagnostics, **worker}
    try:
        fixed = [{"source": s, **dict.fromkeys(("locked", "synchronized", "union"), t)}
                 for s, t in zip(candidate_sources, outputs, strict=True)]
        verify_block_states(points, fixed, total, faces)
        atomic = [{"source": np.concatenate([originals[i] for i in pair]),
                   "locked": np.concatenate([replay[i] for i in pair]),
                   "synchronized": np.concatenate([outputs[i] for i in pair]),
                   "union": np.concatenate([replay[i] for i in pair])} for pair in pairs]
        verify_block_states(points, atomic, total, faces)
    except ValueError as error:
        return {**result, "status": "ineligible", "reason": str(error)}
    hashes = export_appearance_objs(directory, {ARM: compact(points, np.concatenate(outputs))})
    return {**result, "status": "eligible", "obj_sha256": hashes, "seconds": time.perf_counter() - start}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ownership", "seams", "bc11-run", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    bc11 = tools / "base_cut_bc11_geometry_20261203.json"
    prior, owner = read(bc11), read(args.ownership)
    expected_owner = read(tools / "base_cut_bc3_geometry_20261202.json")["bc2_ownership_sha256"]
    if (prior["status"] != "complete" or len(prior["assets"]) != 12
            or expected_owner != digest(args.ownership) or owner["seam_receipt_sha256"] != digest(args.seams)
            or prior["helper_sha256"] != digest(HELPER) or prior["wasm_sha256"] != digest(WASM)):
        raise ValueError("BC-11 solver or frozen source artifacts changed")
    assets = {r["asset"]: r for r in owner["assets"]}
    args.out.mkdir(parents=True, exist_ok=False)
    jobs = [(r, assets[r["asset"]], args.ownership.parent, args.seams.parent, args.bc11_run, args.out)
            for r in prior["assets"]]
    done = {}
    with ProcessPoolExecutor(max_workers=2) as pool, (args.out / "progress.jsonl").open("x", encoding="utf-8") as log:
        for task in as_completed([pool.submit(prepare, job) for job in jobs]):
            row = task.result()
            done[row["asset"]] = row
            log.write(json.dumps(row, allow_nan=False) + "\n")
            log.flush()
            print(row["asset"], row["status"], row["accepted_source_faces"], flush=True)
    receipt = {"status": "complete", "bc11_geometry_sha256": digest(bc11), "script_sha256": digest(Path(__file__)),
               "optimizer_sha256": digest(tools / "check_repartition_headroom.py"),
               "helper_sha256": digest(HELPER), "wasm_sha256": digest(WASM), "scipy": scipy.__version__,
               "node_version": subprocess.check_output(["node", "--version"], text=True).strip(),
               "assets": [done[r["asset"]] for r in prior["assets"]]}
    (args.out / "geometry_receipt.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                                                    encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

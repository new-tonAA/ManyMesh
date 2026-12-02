#!/usr/bin/env python3
"""Run and audit stock meshoptimizer at every frozen BC-3 node quota."""

import argparse
import json
from pathlib import Path
import subprocess
import time

import numpy as np

from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, edge_incidence
from prepare_base_cut_controls import audit
from prepare_base_cut_quotas import audit_patch, lock_owners
from score_endpoint_quota_control import read

HELPER = Path(__file__).with_name("meshopt_batch_patches.cjs")


def prepare(row, assignment, owners_root, seam_root, out):
    slug = row["asset"]
    owner_path, seam_path = owners_root / f"{slug}.npz", seam_root / f"{slug}.npz"
    if (digest(owner_path) != assignment["ownership_sha256"]
            or digest(seam_path) != assignment["seams_sha256"]):
        raise ValueError(f"Changed source slots: {slug}")
    with np.load(owner_path, allow_pickle=False) as data:
        owners, quotas, nodes = (data[k] for k in ("owners", "quotas", "nodes"))
    with np.load(seam_path, allow_pickle=False) as data:
        points, faces, locked, seams = (data[k] for k in ("points", "faces", "locked", "seams"))
    if quotas.tolist() != row["node_quotas"] or int(quotas.sum()) != row["target_faces"]:
        raise ValueError(f"Quota disagreement: {slug}")
    directory = out / slug
    directory.mkdir()
    patches = [faces[owners == j] for j in range(len(quotas))]
    index_maps, wire = [], []
    for patch, quota in zip(patches, quotas, strict=True):
        used, indices = np.unique(patch, return_inverse=True)
        index_maps.append(used)
        wire.append({"positions": points[used].ravel().tolist(), "indices": indices.ravel().tolist(),
                     "quota": int(quota)})
    request, output = directory / "request.json", directory / "response.json"
    request.write_text(json.dumps(wire, allow_nan=False) + "\n", encoding="utf-8")
    command = ["node", str(HELPER), str(request), str(output)]
    started = time.perf_counter()
    completed = subprocess.run(command, check=True, encoding="utf-8", capture_output=True, timeout=180)
    milliseconds = 1000 * (time.perf_counter() - started)
    if completed.stderr:
        (directory / "stderr.log").write_text(completed.stderr, encoding="utf-8")
    result = read(output)
    arms, records, labels = [], [], []
    for node, quota, reduced, original, used in zip(nodes, quotas, result, patches,
                                                     index_maps, strict=True):
        indices = np.asarray(reduced["indices"], dtype=np.int64)
        if (indices.ndim != 1 or len(indices) % 3 or np.any(indices < 0)
                or np.any(indices >= len(used))):
            raise ValueError(f"Invalid meshoptimizer indices in {slug}/{node}")
        reduced_faces = used[indices.reshape(-1, 3)]
        record = {"node": int(node), "source_faces": len(original), "faces": len(reduced_faces),
                  "target_faces": int(quota), "simplifier_error": reduced["error"]}
        if len(reduced_faces) != quota:
            record.update(status="missed_quota")
        else:
            try:
                if audit_patch(points, reduced_faces) != audit_patch(points, original):
                    raise ValueError("Patch topology or directed border changed")
            except ValueError as error:
                record.update(status="patch_ineligible", reason=str(error))
            else:
                record.update(status="eligible")
        records.append(record)
        arms.append(reduced_faces)
        labels.extend([len(records) - 1] * len(reduced_faces))
    receipt = {"asset": slug, "group": row["group"], "target_faces": row["target_faces"],
               "command": command, "request_sha256": digest(request),
               "response_sha256": digest(output), "node_worker_wall_ms": milliseconds,
               "nodes": records}
    if any(r["status"] != "eligible" for r in records):
        return {**receipt, "status": "node_ineligible"}
    merged, labels = np.concatenate(arms), np.asarray(labels)
    before = edge_incidence(faces)
    locked_set = set(locked.tolist())
    used, remap = np.unique(merged, return_inverse=True)
    geometry = points[used], remap.reshape(-1, 3)
    try:
        after = edge_incidence(merged)
        if any(len(after.get(tuple(e), ())) != 2 for e in seams):
            raise ValueError("A protected shared interface edge changed")
        if lock_owners(merged, labels, locked) != lock_owners(faces, owners, locked):
            raise ValueError("Protected vertex owners changed")
        if any(e not in before and e[0] in locked_set and e[1] in locked_set for e in after):
            raise ValueError("Introduced a new edge between locked positions")
        if audit(*geometry) != audit(points, faces):
            raise ValueError("Assembled topology or source physical border changed")
    except ValueError as error:
        return {**receipt, "status": "assembly_ineligible", "reason": str(error)}
    hashes = export_appearance_objs(directory, {"partition_meshoptimizer": geometry})
    return {**receipt, "status": "eligible", "obj_sha256": hashes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ownership", required=True, type=Path)
    parser.add_argument("--seams", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    prior = ROOT / "tools/mmtrain/base_cut_bc3_geometry_20261202.json"
    bc3, ownership = read(prior), read(args.ownership)
    if (bc3["status"] != "complete" or bc3["bc2_ownership_sha256"] != digest(args.ownership)
            or ownership["seam_receipt_sha256"] != digest(args.seams)):
        raise ValueError("Expected completed BC-3 inputs")
    by_asset = {x["asset"]: x for x in ownership["assets"]}
    args.out.mkdir(parents=True, exist_ok=False)
    entries = []
    for row in bc3["assets"]:
        result = prepare(row, by_asset[row["asset"]], args.ownership.parent, args.seams.parent, args.out)
        entries.append(result)
        print(row["asset"], result["status"], flush=True)
    report = {"status": "complete", "bc3_geometry_sha256": digest(prior),
              "script_sha256": digest(Path(__file__)), "helper_sha256": digest(HELPER),
              "wasm_module_sha256": digest(ROOT / "third_party/meshoptimizer/js/meshopt_simplifier.js"),
              "node_version": subprocess.check_output(["node", "--version"], text=True).strip(),
              "assets": entries}
    (args.out / "geometry_receipt.json").write_text(json.dumps(report, indent=2) + "\n",
                                                   encoding="utf-8")


if __name__ == "__main__":
    main()

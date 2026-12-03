#!/usr/bin/env python3
"""Prepare exact-face v1.3 controls for the fixed BC-16 partition."""

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import time

import numpy as np

from audit_base_cut_quota_scores import read
from check_partition_patch_compatibility import compact
from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, edge_incidence, load_obj
from prepare_base_cut_controls import audit
from prepare_clusterlod_exact_faces import UPSTREAM, decoded, wire_patch
from prepare_grouped_meshoptimizer import assemble
from prepare_repartitioned_meshoptimizer import components
from prepare_synchronized_seams import directed_boundary
from run_operator_floor_decomposition_20261201 import write_json

GROUPS, LOCKED, RELEASED = ARMS = ("v13_group_quota", "v13_global_locked", "v13_global_released")
WORKER = Path(__file__).with_name("meshopt_v13_pinned_batch.mjs")


def simplify(points, requests, module, folder):
    slots, wire = [], []
    for patch, quota, pins in requests:
        used, request = wire_patch(points, patch, quota)
        request["pins"] = np.flatnonzero(np.isin(used, pins)).tolist()
        wire.append(request)
        slots.append(used)
    runs = []
    for label, items in (("forward", wire), ("reverse", wire[::-1])):
        request = folder / f"{label}_request.json"
        response = folder / f"{label}_response.json"
        request.write_text(json.dumps(items, separators=(",", ":"), allow_nan=False), encoding="utf-8", newline="\n")
        command = ["node", str(WORKER), str(module), str(request), str(response)]
        start = time.perf_counter()
        subprocess.run(command, check=True, timeout=180)
        runs.append({"command": command, "request_sha256": digest(request), "response_sha256": digest(response),
                     "wall_seconds": time.perf_counter() - start})
    forward, reverse = (read(folder / f"{k}_response.json") for k in ("forward", "reverse"))
    if forward != reverse[::-1]:
        raise ValueError("v1.3 batch changed with request order")
    return [decoded(used, output) for used, output in zip(slots, forward, strict=True)], runs


def recover_patches(points, source, patches, candidate, pins):
    """Seam edges partition the dual graph; side hints identify each region."""
    pin_set = set(pins.tolist())
    labels = {}
    for i, patch in enumerate(patches):
        for v in set(patch.ravel().tolist()) - pin_set:
            labels[v] = i
    sides = {edge: i for i, patch in enumerate(patches) for edge in directed_boundary(patch)}
    barriers = {tuple(sorted(edge)) for edge in sides}
    reference_edges, edges = edge_incidence(source), edge_incidence(candidate)
    if any(len(edges.get(e, ())) != len(reference_edges[e]) for e in barriers):
        raise ValueError("A locked interface or physical border edge changed")

    neighbors = [set() for _ in candidate]
    hints = [{labels[v] for v in tri if v in labels} for tri in candidate.tolist()]
    for (u, v), uses in edges.items():
        if (u, v) in barriers:
            for leaf, forward in uses:
                edge = (u, v) if forward else (v, u)
                if edge not in sides:
                    raise ValueError("An interface changed orientation")
                hints[leaf].add(sides[edge])
        elif len(uses) == 2:
            a, b = (leaf for leaf, _ in uses)
            neighbors[a].add(b)
            neighbors[b].add(a)
    owners = np.full(len(candidate), -1, dtype=int)
    for region in components(neighbors, range(len(candidate))):
        compatible = {owner for j in region for owner in hints[j]}
        if len(compatible) != 1:
            raise ValueError("A cut-open region lacks a unique original group owner")
        owners[region] = compatible.pop()
    if np.any(owners < 0) or not pin_set.issubset(candidate.ravel()):
        raise ValueError("The locked cut lost a group or shared source slot")
    return [candidate[owners == i] for i in range(len(patches))]


def prepare(row, assignment, args, module):
    slug = row["asset"]
    start = time.perf_counter()
    folder = args.out / slug
    folder.mkdir()
    owner_path = args.ownership.parent / f"{slug}.npz"
    seam_path = args.seams.parent / f"{slug}.npz"
    if (digest(owner_path), digest(seam_path)) != (assignment["ownership_sha256"], assignment["seams_sha256"]):
        raise ValueError("Frozen ownership or source slot archive changed")
    with np.load(owner_path, allow_pickle=False) as data:
        owners, nodes = (data[k] for k in ("owners", "nodes"))
    with np.load(seam_path, allow_pickle=False) as data:
        points, source = (data[k] for k in ("points", "faces"))
    slots = {int(node): i for i, node in enumerate(nodes)}
    groups = [g["nodes"] for g in row["grouped"]["groups"]]
    quotas = row["grouped"]["selected_quotas"]
    target = row["stock_faces"]
    if sum(quotas) != target or len(owners) != len(source) or sorted(n for g in groups for n in g) != sorted(slots):
        raise ValueError("Frozen group budgets or source partition changed")
    patches = [np.concatenate([source[owners == slots[node]] for node in g]) for g in groups]
    uses = Counter(v for patch in patches for v in np.unique(patch).tolist())
    pins = np.array(sorted(v for v, n in uses.items() if n > 1), dtype=np.int64)
    pin_set = set(pins.tolist())
    extra_pins = sum(len(pin_set.intersection(patch.ravel()) - {v for e in directed_boundary(patch) for v in e})
                     for patch in patches)
    outputs, runs = simplify(points, [(p, q, pins) for p, q in zip(patches, quotas, strict=True)]
                             + [(source, target, pins), (source, target, [])], module, folder)
    topology = audit(points, source)
    arms, meshes = {}, {}
    for arm in ARMS:
        cut = outputs[-2] if arm == LOCKED else outputs[-1]
        actual = [len(p) for p in outputs[:-2]] if arm == GROUPS else [len(cut)]
        expected = quotas if arm == GROUPS else [target]
        record = {"output_faces": sum(actual)}
        arms[arm] = record
        if actual != expected:
            record.update(status="quota_miss", actual=actual, expected=expected)
            continue
        try:
            if arm == RELEASED:
                if audit(points, cut) != topology:
                    raise ValueError("Global released output changed source topology or physical border")
                mesh = compact(points, cut)
            else:
                cuts = outputs[:-2] if arm == GROUPS else recover_patches(points, source, patches, cut, pins)
                mesh = assemble(points, patches, cuts, topology, target)
                record["group_quotas"] = [len(p) for p in cuts]
        except ValueError as error:
            record.update(status="topology_exclusion", reason=str(error))
        else:
            meshes[arm] = mesh
            record.update(status="eligible")
    hashes = export_appearance_objs(folder, meshes) if meshes else {}
    return {"asset": slug, "group": row["group"], "faces": target, "source_sha256": row["source_sha256"], "groups": groups,
            "fixed_quotas": quotas, "shared_pins": len(pins), "extra_pins": extra_pins, "worker": runs,
            "arms": arms, "obj_sha256": hashes, "preparation_seconds": time.perf_counter() - start}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("upstream", "ownership", "seams", "out"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    args = parser.parse_args()
    for name, value in vars(args).items():
        setattr(args, name, value.resolve())
    git = ["git", "-c", "core.autocrlf=true", "-c", "core.filemode=false", "-C", str(args.upstream)]
    if (subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip() != UPSTREAM
            or subprocess.check_output([*git, "status", "--porcelain"], text=True).strip()):
        raise ValueError("Expected the unmodified v1.3 checkout")
    tools = ROOT / "tools/mmtrain"
    paths = {"bc16_geometry": tools / "base_cut_bc16_geometry_20261203.json",
             "protocol": tools / "BASE_CUT_BC18_PROTOCOL_20261203.md",
             "bc3_geometry": tools / "base_cut_bc3_geometry_20261202.json"}
    bc16, bc3, own = (read(p) for p in (paths["bc16_geometry"], paths["bc3_geometry"], args.ownership))
    if bc3["bc2_ownership_sha256"] != digest(args.ownership) or own["seam_receipt_sha256"] != digest(args.seams):
        raise ValueError("Frozen source ownership chain changed")
    cohort = [r for r in bc16["assets"] if r["status"] == "eligible"]
    if len(cohort) != 8:
        raise ValueError("Expected the eight BC-16 exact-face pairs")
    assignments = {r["asset"]: r for r in own["assets"]}
    module = args.upstream / "js/meshopt_simplifier.js"
    args.out.mkdir(parents=True, exist_ok=False)
    assets = []
    for row in cohort:
        result = prepare(row, assignments[row["asset"]], args, module)
        assets.append(result)
        print(row["asset"], {k: r["status"] for k, r in result["arms"].items()}, flush=True)
    write_json(args.out / "geometry_receipt.json", {"status": "complete", "assets": assets, "upstream_commit": UPSTREAM,
              "script_sha256": digest(Path(__file__)), "module_sha256": digest(module), "worker_sha256": digest(WORKER),
              "node_version": subprocess.check_output(["node", "--version"], text=True).strip(),
              **{f"{k}_sha256": digest(p) for k, p in paths.items()}})


if __name__ == "__main__":
    main()

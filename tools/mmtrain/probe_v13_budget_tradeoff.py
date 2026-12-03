#!/usr/bin/env python3
"""Generate a lower-budget, boundary-locked v1.3 control.

This probe keeps the BC-16 ownership and shared-position interface fixed.  It
selects an admitted lower quota for every group, simplifies the whole source
once with those shared positions pinned, and reconstructs the group-owned
mesh.  The unpinned whole-mesh solve at the same target is emitted as the
strong geometry control.  Rendering is intentionally separate so a receipt
cannot be mistaken for a quality result when the hardware renderer is absent.
"""

import argparse
import json
from collections import Counter
from pathlib import Path
import subprocess
import time

import numpy as np

from audit_base_cut_quota_scores import read
from preflight_base_cut_seams import digest, edge_incidence
from prepare_base_cut_quotas import audit_patch
from prepare_base_cut_controls import audit
from preflight_appearance_meshes import export_appearance_objs


WORKER = Path(__file__).with_name("meshopt_v13_pinned_batch.mjs")


def components(neighbors, subset):
    remaining = set(subset)
    while remaining:
        pending = [remaining.pop()]
        component = []
        while pending:
            item = pending.pop()
            component.append(item)
            found = remaining.intersection(neighbors[item])
            remaining.difference_update(found)
            pending.extend(found)
        yield component


def directed_boundary(faces):
    return {(u, v) if uses[0][1] else (v, u)
            for (u, v), uses in edge_incidence(faces).items() if len(uses) == 1}


def link_ports(faces, protected):
    links = {}
    for face in faces.tolist():
        for index, vertex in enumerate(face):
            vertex = int(vertex)
            if vertex not in protected:
                continue
            u, v = int(face[(index + 1) % 3]), int(face[(index + 2) % 3])
            links.setdefault(vertex, {}).setdefault(u, set()).add(v)
            links.setdefault(vertex, {}).setdefault(v, set()).add(u)
    result = {}
    for vertex, link in links.items():
        remaining = set(link)
        paths = []
        while remaining:
            queue = [remaining.pop()]
            ends = []
            while queue:
                item = queue.pop()
                if len(link[item]) == 1:
                    ends.append(item)
                elif len(link[item]) != 2:
                    raise ValueError("invalid protected fan degree")
                for other in link[item] & remaining:
                    remaining.remove(other)
                    queue.append(other)
            if len(ends) not in (0, 2):
                raise ValueError("invalid protected fan endpoints")
            paths.append(tuple(sorted(ends)))
        result[vertex] = sorted(paths)
    return result


def compact(points, faces):
    used, inverse = np.unique(faces, return_inverse=True)
    return points[used], inverse.reshape(-1, 3)


def wire_patch(points, patch, quota):
    slots, inverse = np.unique(patch, return_inverse=True)
    return slots, {"positions": points[slots].ravel().tolist(),
                   "indices": inverse.ravel().tolist(), "quota": quota}


def decoded(slots, result):
    indices = np.asarray(result["indices"], dtype=np.int64)
    if indices.ndim != 1 or len(indices) % 3 or np.any(indices < 0) or np.any(indices >= len(slots)):
        raise ValueError("WASM returned an invalid local index")
    return slots[indices.reshape(-1, 3)]


def simplify(points, requests, module, folder):
    slots, wire = [], []
    for patch, quota, pins in requests:
        used, request = wire_patch(points, patch, quota)
        request["pins"] = np.flatnonzero(np.isin(used, pins)).tolist()
        slots.append(used)
        wire.append(request)
    runs = []
    for label, items in (("forward", wire), ("reverse", wire[::-1])):
        request, response = folder / f"{label}_request.json", folder / f"{label}_response.json"
        request.write_text(json.dumps(items, separators=(",", ":"), allow_nan=False),
                           encoding="utf-8", newline="\n")
        command = ["node", str(WORKER), str(module), str(request), str(response)]
        started = time.perf_counter()
        subprocess.run(command, check=True, timeout=180)
        runs.append({"command": command, "request_sha256": digest(request),
                     "response_sha256": digest(response),
                     "wall_seconds": time.perf_counter() - started})
    forward, reverse = (read(folder / f"{label}_response.json")
                        for label in ("forward", "reverse"))
    if forward != reverse[::-1]:
        raise ValueError("v1.3 batch changed with request order")
    return [decoded(used, output) for used, output in zip(slots, forward, strict=True)], runs


def assemble(points, patches, states, source, quota):
    interfaces = {vertex for patch in patches
                  for vertex in np.unique(patch).tolist()
                  if sum(vertex in np.unique(other) for other in patches) > 1}
    for patch, state in zip(patches, states, strict=True):
        if audit_patch(points, state) != audit_patch(points, patch):
            raise ValueError("group topology changed")
        if link_ports(state, interfaces) != link_ports(patch, interfaces):
            raise ValueError("group interface fan changed")
    cut = np.concatenate(states)
    if len(cut) != quota or audit(points, cut) != source:
        raise ValueError("assembled cut changed exact faces or topology")
    return compact(points, cut)


def recover_patches(source, patches, candidate, pins):
    """Recover group ownership after a whole-mesh locked solve."""
    pin_set = set(pins.tolist())
    labels = {}
    for i, patch in enumerate(patches):
        for vertex in set(patch.ravel().tolist()) - pin_set:
            labels[vertex] = i
    sides = {edge: i for i, patch in enumerate(patches)
             for edge in directed_boundary(patch)}
    barriers = {tuple(sorted(edge)) for edge in sides}
    reference_edges, edges = edge_incidence(source), edge_incidence(candidate)
    if any(len(edges.get(edge, ())) != len(reference_edges[edge]) for edge in barriers):
        raise ValueError("locked interface or physical border changed")
    neighbors = [set() for _ in candidate]
    hints = [{labels[vertex] for vertex in triangle if vertex in labels}
             for triangle in candidate.tolist()]
    for edge, uses in edges.items():
        if edge in barriers:
            for leaf, forward in uses:
                oriented = edge if forward else (edge[1], edge[0])
                if oriented not in sides:
                    raise ValueError("interface orientation changed")
                hints[leaf].add(sides[oriented])
        elif len(uses) == 2:
            first, second = (leaf for leaf, _ in uses)
            neighbors[first].add(second)
            neighbors[second].add(first)
    owners = np.full(len(candidate), -1, dtype=int)
    for region in components(neighbors, range(len(candidate))):
        compatible = {owner for index in region for owner in hints[index]}
        if len(compatible) != 1:
            raise ValueError("cut-open region lacks unique group owner")
        owners[region] = compatible.pop()
    if np.any(owners < 0) or not pin_set.issubset(candidate.ravel()):
        raise ValueError("locked solve lost a group or shared position")
    return [candidate[owners == i] for i in range(len(patches))]


def choose_quotas(groups, steps_below):
    selected = []
    for group in groups:
        values = list(map(int, group["admitted_quotas"]))
        old = int(group["old_quota"])
        try:
            index = values.index(old)
        except ValueError as error:
            raise ValueError("old quota is not in admitted quota grid") from error
        target_index = index - steps_below
        if target_index < 0:
            raise ValueError(f"not enough admitted headroom for {old}")
        selected.append(values[target_index])
    return selected


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset", default="rock_09")
    parser.add_argument("--steps-below", type=int, default=2)
    parser.add_argument("--upstream", type=Path,
                        default=root / "out/research-baselines/meshoptimizer-v1.3")
    parser.add_argument("--bc16", type=Path,
                        default=root / "tools/mmtrain/base_cut_bc16_geometry_20261203.json")
    parser.add_argument("--ownership", type=Path,
                        default=root / "out/base-cut-bc2-ownership-20261202/ownership_receipt.json")
    parser.add_argument("--seams", type=Path,
                        default=root / "out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.steps_below < 1:
        parser.error("--steps-below must be positive")
    bc16 = read(args.bc16)
    row = next((item for item in bc16["assets"] if item["asset"] == args.asset), None)
    if row is None:
        raise ValueError(f"asset not in BC-16 cohort: {args.asset}")
    ownership = read(args.ownership)
    assignment = next(item for item in ownership["assets"] if item["asset"] == args.asset)
    with np.load(args.ownership.parent / f"{args.asset}.npz", allow_pickle=False) as data:
        owners, nodes = (data[key] for key in ("owners", "nodes"))
    with np.load(args.seams.parent / f"{args.asset}.npz", allow_pickle=False) as data:
        points, source = (data[key] for key in ("points", "faces"))
    slots = {int(node): index for index, node in enumerate(nodes)}
    groups = row["grouped"]["groups"]
    quotas = choose_quotas(groups, args.steps_below)
    target = sum(quotas)
    if target >= int(row["stock_faces"]):
        raise ValueError("probe did not reduce the frozen face budget")
    patches = [np.concatenate([source[owners == slots[node]] for node in group["nodes"]])
               for group in groups]
    uses = Counter(vertex for patch in patches for vertex in np.unique(patch).tolist())
    pins = np.array(sorted(vertex for vertex, count in uses.items() if count > 1), dtype=np.int64)
    requests = [(patch, quota, pins) for patch, quota in zip(patches, quotas, strict=True)]
    args.out.mkdir(parents=True, exist_ok=False)
    outputs, runs = simplify(points, requests + [(source, target, pins), (source, target, [])],
                             args.upstream / "js/meshopt_simplifier.js", args.out)
    locked_cut = outputs[-2]
    free_cut = outputs[-1]
    locked_groups = recover_patches(source, patches, locked_cut, pins)
    topology = audit(points, source)
    if audit(points, locked_cut) != topology or audit(points, free_cut) != topology:
        raise ValueError("budget probe changed source topology")
    meshes = {
        "global_locked": assemble(points, patches, locked_groups, topology, target),
        "whole_mesh": compact(points, free_cut),
    }
    hashes = export_appearance_objs(args.out, meshes)
    receipt = {
        "status": "geometry_complete",
        "asset": args.asset,
        "steps_below": args.steps_below,
        "source_faces": int(len(source)),
        "frozen_stock_faces": int(row["stock_faces"]),
        "target_faces": target,
        "face_reduction_fraction": 1.0 - target / int(row["stock_faces"]),
        "groups": groups,
        "selected_quotas": quotas,
        "realized_locked_group_faces": [int(len(patch)) for patch in locked_groups],
        "shared_pins": int(len(pins)),
        "arms": {name: {"faces": int(sum(len(mesh) for mesh in mesh_value))
                        if isinstance(mesh_value, list) else int(len(mesh_value)),
                        "status": "eligible", "obj_sha256": hashes[name + ".obj"]}
                for name, mesh_value in meshes.items()},
        "source_sha256": row["source_sha256"],
        "upstream": {"path": str(args.upstream), "module_sha256": digest(args.upstream / "js/meshopt_simplifier.js")},
        "worker_runs": runs,
        "script_sha256": digest(Path(__file__)),
        "ownership_sha256": digest(args.ownership),
        "seams_sha256": digest(args.seams),
    }
    (args.out / "geometry_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n",
                                                     encoding="utf-8")
    print(json.dumps({"asset": args.asset, "target_faces": target,
                      "stock_faces": int(row["stock_faces"]), "obj_sha256": hashes}, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Prepare nested group-size controls using the frozen placement and WASM solver."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import subprocess
import time

import numpy as np

from check_partition_patch_compatibility import compact, link_ports
from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, edge_incidence
from prepare_base_cut_controls import audit
from prepare_base_cut_quotas import audit_patch
from prepare_repartitioned_meshoptimizer import HELPER, WASM, simplify
from prepare_synchronized_seams import directed_boundary
from run_operator_floor_decomposition_20261201 import write_json
from score_endpoint_quota_control import read

CAPACITIES = (2, 4, 8)
BASE = "compatible_meshoptimizer"
GLOBAL = "global_meshoptimizer"
ARMS = tuple(f"group_{cap}" for cap in CAPACITIES)


def cluster_groups(faces, owners, count):
    weights = Counter()
    for uses in edge_incidence(faces).values():
        if len(uses) == 2:
            i, j = sorted(int(owners[face]) for face, _ in uses)
            if i != j:
                weights[i, j] += 1
    links = sorted(weights, key=lambda edge: (-weights[edge], edge))
    groups = {i: (i,) for i in range(count)}
    labels = list(range(count))
    levels = {}
    for cap in CAPACITIES:
        for i, j in links:
            a, b = sorted((labels[i], labels[j]))
            if a == b or len(groups[a]) + len(groups[b]) > cap:
                continue
            merged = tuple(sorted(groups[a] + groups.pop(b)))
            groups[a] = merged
            for child in merged:
                labels[child] = a
        levels[cap] = sorted(groups.values())
    return levels, weights


def assemble(points, patches, states, source, quota):
    slots = Counter(v for patch in patches for v in np.unique(patch).tolist())
    interfaces = {v for v, n in slots.items() if n > 1}
    edge_labels, face_labels, borders = defaultdict(set), defaultdict(set), defaultdict(set)
    for i, (patch, cut) in enumerate(zip(patches, states, strict=True)):
        if audit_patch(points, cut) != audit_patch(points, patch) or link_ports(cut, interfaces) != link_ports(patch, interfaces):
            raise ValueError(f"Group {i} changed its exterior or shared vertex-link ports")
        for edge in directed_boundary(patch):
            borders[tuple(sorted(edge))].add(i)
        for mesh in (patch, cut):
            for edge in edge_incidence(mesh):
                edge_labels[edge].add(i)
            for face in mesh.tolist():
                face_labels[tuple(sorted(face))].add(i)
    if any(len(owner) > 1 and owner != borders.get(edge) for edge, owner in edge_labels.items()):
        raise ValueError("Selectable groups can claim the same non-interface edge")
    if any(len(owner) > 1 for owner in face_labels.values()):
        raise ValueError("Selectable groups can claim the same face")
    cut = np.concatenate(states)
    if len(cut) != quota or audit(points, cut) != source:
        raise ValueError("Simplified assembly changed exact faces or topology")
    for phase in (0, 1):
        mixed = np.concatenate([c if i % 2 == phase else p for i, (p, c) in enumerate(zip(patches, states, strict=True))])
        if audit(points, mixed) != source:
            raise ValueError("A checkerboard mixed assembly changed topology")
    return compact(points, cut)


def solve_model(row, archive, assignment, args):
    start = time.perf_counter()
    slug = row["asset"]
    out = args.out / slug
    out.mkdir()
    owner_path = args.ownership.parent / f"{slug}.npz"
    seam_path = args.seams.parent / f"{slug}.npz"
    response = args.bc6_run / slug / "response.json"
    if (digest(owner_path) != assignment["ownership_sha256"] or digest(seam_path) != assignment["seams_sha256"]
            or digest(response) != archive["response_sha256"]):
        raise ValueError(f"Frozen source or original solver response changed: {slug}")
    with np.load(owner_path, allow_pickle=False) as data:
        owners, quotas, nodes = (data[k] for k in ("owners", "quotas", "nodes"))
    with np.load(seam_path, allow_pickle=False) as data:
        points, faces = data["points"], data["faces"]
    if int(quotas.sum()) != row["target_faces"] or len(owners) != len(faces):
        raise ValueError(f"Source ownership or quota mismatch: {slug}")
    originals = [faces[owners == i] for i in range(len(quotas))]
    singles = []
    for patch, quota, data in zip(originals, quotas, read(response), strict=True):
        used = np.unique(patch)
        indices = np.asarray(data["indices"], dtype=np.int64)
        if indices.shape != (3 * quota,) or np.any(indices < 0) or np.any(indices >= len(used)):
            raise ValueError(f"Archived singleton does not match its quota or slots: {slug}")
        singles.append(used[indices.reshape(-1, 3)])
    base_hash = export_appearance_objs(out, {BASE: compact(points, np.concatenate(singles))})
    if base_hash != row["obj_sha256"]:
        raise ValueError(f"Could not replay original per-node mesh: {slug}")

    levels, weights = cluster_groups(faces, owners, len(quotas))
    groups = sorted({g for level in levels.values() for g in level if len(g) > 1})
    originals_by_group = {g: np.concatenate([originals[i] for i in g]) for g in groups}
    targets = {g: int(quotas[list(g)].sum()) for g in groups}
    candidates, worker = simplify(points, [(originals_by_group[g], targets[g]) for g in groups], out)
    full_incidence = np.bincount(faces.ravel(), minlength=len(points))
    choices, failures = {}, {}
    for g, mesh in zip(groups, candidates, strict=True):
        try:
            if len(mesh) != targets[g]:
                raise ValueError(f"Reached {len(mesh)} faces for quota {targets[g]}")
            original = originals_by_group[g]
            incidence = np.bincount(original.ravel(), minlength=len(points))
            shared = set(np.flatnonzero((incidence > 0) & (incidence < full_incidence)))
            if audit_patch(points, mesh) != audit_patch(points, original) or link_ports(mesh, shared) != link_ports(original, shared):
                raise ValueError("Cut-open group topology or directed border changed")
        except ValueError as error:
            failures[g] = str(error)
        else:
            choices[g] = mesh

    reference = audit(points, faces)
    arms = {}
    for cap, name in zip(CAPACITIES, ARMS, strict=True):
        level = levels[cap]
        groups_used = sorted(g for g in level if g in choices)
        active = set(groups_used)
        effective = sorted(group for g in level for group in ((g,) if g in active else [(i,) for i in g]))
        labels = {i: j for j, g in enumerate(effective) for i in g}
        records = [{"node_slots": list(g), "source_faces": len(originals_by_group[g]), "quota": targets[g],
                    "introduced": g in active, "failure": failures.get(g)} for g in level if len(g) > 1]
        arm = {"groups": records, "effective_groups": [[int(nodes[i]) for i in g] for g in effective],
               "grouped_source_faces": sum(len(originals_by_group[g]) for g in groups_used),
               "internalized_edges": sum(n for (i, j), n in weights.items() if labels[i] == labels[j])}
        try:
            geometry = assemble(points, [originals_by_group[g] if len(g) > 1 else originals[g[0]] for g in effective],
                                [choices[g] if len(g) > 1 else singles[g[0]] for g in effective],
                                reference, row["target_faces"])
        except ValueError as error:
            arm.update(status="ineligible", reason=str(error))
        else:
            hashes = export_appearance_objs(out, {name: geometry})
            if hashes["neutral.mtl"] != base_hash["neutral.mtl"]:
                raise ValueError("Group export changed the neutral material")
            arm.update(status="eligible", obj_sha256=hashes[f"{name}.obj"])
        arms[name] = arm
    return {"asset": slug, "group": row["group"], "faces": row["target_faces"], "source_faces": len(faces),
            "original_nodes": len(quotas), "original_seam_edges": sum(weights.values()),
            "original_obj_sha256": base_hash, "worker": worker, "arms": arms, "seconds": time.perf_counter() - start}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ownership", "seams", "bc6-run", "out"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    for name, value in vars(args).items():
        setattr(args, name, value.resolve())
    tools = ROOT / "tools/mmtrain"
    paths = {f"bc{i}_geometry": tools / f"base_cut_bc{i}_geometry_20261203.json" for i in (6, 7)}
    paths["bc3_geometry"] = tools / "base_cut_bc3_geometry_20261202.json"
    hashes = {k: digest(p) for k, p in paths.items()}
    bc6, bc7, bc3 = (read(paths[f"bc{i}_geometry"]) for i in (6, 7, 3))
    ownership = read(args.ownership)
    if (bc7["bc6_geometry_sha256"] != hashes["bc6_geometry"] or bc6["bc3_geometry_sha256"] != hashes["bc3_geometry"]
            or bc3["bc2_ownership_sha256"] != digest(args.ownership) or ownership["seam_receipt_sha256"] != digest(args.seams)
            or bc6["helper_sha256"] != digest(HELPER) or bc6["wasm_module_sha256"] != digest(WASM)):
        raise ValueError("WASM solver or frozen input chain changed")
    cohort = [r for r in bc7["assets"] if r["status"] == "eligible"]
    if len(cohort) != 12:
        raise ValueError("Expected the full BC-7 development cohort")
    original, assignments = ({r["asset"]: r for r in doc["assets"]} for doc in (bc6, ownership))
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    for row in cohort:
        slug = row["asset"]
        result = solve_model(row, original[slug], assignments[slug], args)
        rows.append(result)
        print(slug, {k: (a["status"], a["internalized_edges"]) for k, a in result["arms"].items()}, flush=True)
    write_json(args.out / "geometry_receipt.json", {"status": "complete", "assets": rows,
               "node_version": subprocess.check_output(["node", "--version"], text=True).strip(),
               "script_sha256": digest(Path(__file__)), "helper_sha256": digest(HELPER), "wasm_sha256": digest(WASM),
               "protocol_sha256": digest(tools / "BASE_CUT_BC15_PROTOCOL_20261203.md"),
               **{f"{name}_sha256": value for name, value in hashes.items()}})


if __name__ == "__main__":
    main()

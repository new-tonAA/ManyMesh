#!/usr/bin/env python3
"""Check composability of the two captured states of each BC-6 patch."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import time

import numpy as np

from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, edge_incidence
from prepare_base_cut_controls import audit
from prepare_base_cut_quotas import audit_patch, lock_owners
from score_endpoint_quota_control import read


def link_ports(faces, protected):
    links = defaultdict(lambda: defaultdict(set))
    for face in faces.tolist():
        for i, vertex in enumerate(face):
            if vertex in protected:
                u, v = face[(i + 1) % 3], face[(i + 2) % 3]
                links[vertex][u].add(v)
                links[vertex][v].add(u)
    result = {}
    for vertex, link in links.items():
        remaining = set(link)
        paths = []
        while remaining:
            queue = [remaining.pop()]
            ends = []
            while queue:
                u = queue.pop()
                if len(link[u]) == 1:
                    ends.append(u)
                elif len(link[u]) != 2:
                    raise ValueError(f"Invalid source fan degree at {vertex}")
                for v in link[u] & remaining:
                    remaining.remove(v)
                    queue.append(v)
            if len(ends) not in (0, 2):
                raise ValueError(f"Invalid source fan endpoints at {vertex}")
            paths.append(tuple(sorted(ends)))
        result[vertex] = sorted(paths)
    return result


def compact(points, faces):
    used, inv = np.unique(faces, return_inverse=True)
    return points[used], inv.reshape(-1, 3)


def analyze(row, assignment, source_dir, owner_dir, bc6, out):
    slug = row["asset"]
    result = {"asset": slug, "group": row["group"], "target_faces": row["target_faces"],
              "bc6_status": row["status"], "bc6_first_reason": row.get("reason")}
    started = time.perf_counter()
    owner_path, source_path = owner_dir / f"{slug}.npz", source_dir / f"{slug}.npz"
    response = bc6 / slug / "response.json"
    if (digest(owner_path) != assignment["ownership_sha256"]
            or digest(source_path) != assignment["seams_sha256"]
            or digest(response) != row["response_sha256"]):
        raise ValueError(f"BC-6 archived inputs changed: {slug}")
    with np.load(owner_path, allow_pickle=False) as handle:
        owners, nodes, quotas = (handle[k] for k in ("owners", "nodes", "quotas"))
    with np.load(source_path, allow_pickle=False) as handle:
        points, faces, locks, seams = (handle[k] for k in ("points", "faces", "locked", "seams"))
    protected = set(locks.tolist())
    reduced = []
    source_patches = [faces[owners == j] for j in range(len(quotas))]
    seen = set()
    for patch in source_patches:
        slots = set(np.unique(patch).tolist())
        protected.update(seen & slots)
        seen.update(slots)
    protected_ids = sorted(protected)
    edge_owners, face_owners = defaultdict(set), defaultdict(set)
    for j, (node, quota, src, wire) in enumerate(zip(nodes, quotas, source_patches, read(response),
                                                   strict=True)):
        indices = np.asarray(wire["indices"], dtype=np.int64)
        original_slots = np.unique(src)
        if (len(indices) != 3 * quota or np.any(indices < 0)
                or np.any(indices >= len(original_slots))):
            return {**result, "status": "rejected", "reason": "invalid patch quota or indices",
                    "node": int(node)}
        candidate = original_slots[indices.reshape(-1, 3)]
        try:
            if audit_patch(points, candidate) != audit_patch(points, src):
                raise ValueError("Patch topology or oriented border changed")
            if link_ports(src, protected) != link_ports(candidate, protected):
                raise ValueError("Protected vertex fan endpoints changed")
        except ValueError as error:
            return {**result, "status": "rejected", "reason": str(error), "node": int(node)}
        reduced.append(candidate)
        for mesh in (src, candidate):
            for e in edge_incidence(mesh):
                edge_owners[e].add(j)
            for f in mesh.tolist():
                face_owners[tuple(sorted(f))].add(j)
    shared = set(map(tuple, seams))
    source_edges = edge_incidence(faces)
    if shared != {e for e, uses in source_edges.items()
                  if len({owners[fi] for fi, _ in uses}) > 1}:
        raise ValueError(f"Archived source seam list disagrees with patch owners: {slug}")
    conflicts = [(edge, sorted(owners)) for edge, owners in edge_owners.items()
                 if edge not in shared and len(owners) > 1]
    faces_conflict = [(face, sorted(owners)) for face, owners in face_owners.items()
                      if len(owners) > 1]
    if conflicts or faces_conflict:
        return {**result, "status": "rejected", "reason": "overlapping interior edge or face ownership",
                "edge_conflicts": len(conflicts), "face_conflicts": len(faces_conflict),
                "first_edges": conflicts[:4], "first_faces": faces_conflict[:4]}
    full = np.concatenate(reduced)
    output_owners = np.repeat(np.arange(len(reduced)), quotas)
    original_lock_owners = lock_owners(faces, owners, protected_ids)
    try:
        source_audit = audit(points, faces)
        if audit(points, full) != source_audit:
            raise ValueError("Assembled surface topology differs")
        if lock_owners(full, output_owners, protected_ids) != original_lock_owners:
            raise ValueError("Locked position owner membership changed")
        new_chords = 0
        for e, uses in edge_incidence(full).items():
            if e not in source_edges and all(v in protected for v in e):
                labels = {output_owners[fi] for fi, _ in uses}
                if len(uses) != 2 or len(labels) != 1:
                    raise ValueError("A new protected edge is not a single-patch interior")
                new_chords += 1
        # Verify representative mixed cuts independently of the local proof.
        rng = np.random.default_rng(20261207)
        masks = [np.arange(len(reduced)) % 2, 1 - np.arange(len(reduced)) % 2,
                 rng.integers(0, 2, len(reduced)), rng.integers(0, 2, len(reduced))]
        for mask in masks:
            mixed = np.concatenate([reduced[j] if choice else source_patches[j]
                                    for j, choice in enumerate(mask)])
            if audit(points, mixed) != source_audit:
                raise ValueError("Representative mixed-cut assembly changed topology")
    except ValueError as error:
        return {**result, "status": "rejected", "reason": str(error)}
    hashes = export_appearance_objs(out / slug, {"compatible_meshoptimizer": compact(points, full)})
    return {**result, "status": "eligible", "new_internal_chords": new_chords,
            "checked_mixed_cuts": len(masks), "obj_sha256": hashes,
            "seconds": time.perf_counter() - started}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ownership", required=True, type=Path)
    parser.add_argument("--seams", required=True, type=Path)
    parser.add_argument("--bc6", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    recorded = ROOT / "tools/mmtrain/base_cut_bc6_geometry_20261203.json"
    if digest(recorded) != digest(args.bc6):
        raise ValueError("Expected the original BC-6 output receipt")
    data, owners = read(recorded), read(args.ownership)
    prior = ROOT / "tools/mmtrain/base_cut_bc3_geometry_20261202.json"
    if (data["bc3_geometry_sha256"] != digest(prior)
            or read(prior)["bc2_ownership_sha256"] != digest(args.ownership)
            or owners["seam_receipt_sha256"] != digest(args.seams)):
        raise ValueError("Frozen input chain is not bound")
    assignments = {r["asset"]: r for r in owners["assets"]}
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    for row in data["assets"]:
        result = analyze(row, assignments[row["asset"]], args.seams.parent, args.ownership.parent,
                         args.bc6.parent, args.out)
        rows.append(result)
        print(row["asset"], result["status"], result.get("reason", ""),
              result.get("new_internal_chords", ""), flush=True)
    receipt = {"status": "complete", "bc6_geometry_sha256": digest(recorded),
               "script_sha256": digest(Path(__file__)), "assets": rows}
    (args.out / "geometry_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n",
                                                   encoding="utf-8")


if __name__ == "__main__":
    main()

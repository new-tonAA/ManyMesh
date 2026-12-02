#!/usr/bin/env python3
"""Build locked, synchronized and fully merged BC-8 pair controls."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import time

import numpy as np

from check_partition_patch_compatibility import compact, link_ports
from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest, edge_incidence
from prepare_base_cut_controls import audit
from prepare_base_cut_quotas import audit_patch
from prepare_endpoint_quota_control import EndpointQEM
from score_endpoint_quota_control import read

ARMS = ("locked", "synchronized", "union")


class SeamPass(EndpointQEM):
    def __init__(self, points, faces, labels, pins, max_collapses):
        self.labels = labels
        super().__init__(points, faces, pins, np.zeros(len(faces), dtype=np.int64),
                         np.array([len(faces) - 2 * max_collapses]), True)

    def shared_edge(self, u, v):
        pair = self.inc[u] & self.inc[v]
        return len(pair) == 2 and len({self.labels[i] for i in pair}) == 2

    def zipper_edge(self, u, v):
        return (u not in self.locked and v not in self.locked and self.shared_edge(u, v)
                and all(sum(self.shared_edge(x, y) for y in self.neighbors(x)) == 2
                        for x in (u, v)))

    def push(self, u, v):
        if self.zipper_edge(u, v):
            super().push(u, v)

    def legal(self, u, v, target):
        return self.zipper_edge(u, v) and super().legal(u, v, target)


def split_input(faces):
    used, inv = np.unique(faces, return_inverse=True)
    return used, inv.reshape(-1, 3)


def patch_qem(points, faces, pins, quota):
    if len(faces) == quota:
        return faces
    used, local = split_input(faces)
    locks = np.flatnonzero(np.isin(used, pins))
    solver = EndpointQEM(points[used], local, locks, np.zeros(len(faces), dtype=np.int64),
                         np.array([quota]), True)
    actual = solver.advance(quota)
    if actual != quota:
        raise ValueError(f"Endpoint solve reached {actual} instead of {quota} faces")
    result = used[solver.f[solver.alive]]
    if not solver.check_seams() or audit_patch(points, result) != audit_patch(points, faces):
        raise ValueError("Edited a frozen patch boundary or topology")
    return result


def directed_boundary(faces):
    return {(u, v) if uses[0][1] else (v, u) for (u, v), uses in edge_incidence(faces).items()
            if len(uses) == 1}


def synchronized_patches(points, a, b, exterior, limit):
    faces = np.concatenate((a, b))
    labels = np.repeat((0, 1), (len(a), len(b)))
    used, local = split_input(faces)
    solver = SeamPass(points[used], local, labels, np.flatnonzero(np.isin(used, exterior)), limit)
    solver.advance(len(faces) - 2 * limit)
    count = len(solver.actions) // 2 * 2
    if count < 2:
        raise ValueError("Fewer than two synchronized collapses were feasible")
    result = [a.copy(), b.copy()]
    boundaries = [directed_boundary(a), directed_boundary(b)]
    actions = []
    for step in solver.actions[:count]:
        u, v = int(used[step["keep"]]), int(used[step["remove"]])
        actions.append([u, v])
        for j, patch in enumerate(result):
            patch[patch == v] = u
            keep = np.array([len(set(f)) == 3 for f in patch])
            if int((~keep).sum()) != 1:
                raise ValueError("A synchronized collapse did not remove one face per side")
            result[j] = patch[keep]
            boundaries[j] = {(u if i == v else i, u if k == v else k)
                             for i, k in boundaries[j] if {i, k} != {u, v}}
            if boundaries[j] != directed_boundary(result[j]):
                raise ValueError("Synchronized boundary splice changed the directed seam")
    for original, changed in zip((a, b), result, strict=True):
        source_sig = sorted(chi for chi, _ in audit_patch(points, original)[1])
        after_sig = sorted(chi for chi, _ in audit_patch(points, changed)[1])
        if source_sig != after_sig:
            raise ValueError("Internal patch topology changed")
    return result, actions


def pair_blocks(faces, owners, patches, quotas):
    common = Counter(tuple(sorted((int(owners[uses[0][0]]), int(owners[uses[1][0]]))))
                     for uses in edge_incidence(faces).values()
                     if len(uses) == 2 and owners[uses[0][0]] != owners[uses[1][0]])
    paired = set()
    result = []
    for (i, j), count in sorted(common.items(), key=lambda item: (-item[1], item[0])):
        if count < 3 or i in paired or j in paired:
            continue
        if min(len(patches[i]) - quotas[i], len(patches[j]) - quotas[j]) < 4:
            continue
        result.append((i, j))
        paired.update((i, j))
    return result + [(i,) for i in range(len(patches)) if i not in paired]


def solve_block(points, incidence, pair, original, quotas):
    a, b = original
    whole = np.concatenate(original)
    counts = np.bincount(whole.ravel(), minlength=len(points))
    exterior = np.flatnonzero((counts > 0) & (counts < incidence))
    shared = np.intersect1d(a, b)
    locked_pins = np.union1d(exterior, shared)
    q = [int(quotas[i]) for i in pair]
    state = {}
    for label in ("locked", "union", "synchronized"):
        try:
            if label == "locked":
                state[label] = np.concatenate([patch_qem(points, p, locked_pins, t)
                                               for p, t in zip(original, q, strict=True)])
            elif label == "union":
                state[label] = patch_qem(points, whole, exterior, sum(q))
            else:
                limit = min(8, (min(len(a) - q[0], len(b) - q[1]) // 4) * 2)
                edited, actions = synchronized_patches(points, a, b, exterior, limit)
                changed = np.concatenate(edited)
                if audit_patch(points, changed) != audit_patch(points, whole):
                    raise ValueError("Joint edit changed pair exterior or topology")
                edited_pins = np.union1d(exterior, np.intersect1d(*edited))
                state[label] = np.concatenate([patch_qem(points, p, edited_pins, t)
                                               for p, t in zip(edited, q, strict=True)])
        except ValueError as error:
            raise ValueError(f"{label}: {error}") from error
    return state, actions


def verify_block_states(points, blocks, total_faces, source):
    touched = Counter()
    for states in blocks:
        touched.update(np.unique(states["source"]).tolist())
    protected = {v for v, n in touched.items() if n > 1}
    by_edge, by_face, seam = defaultdict(set), defaultdict(set), defaultdict(set)
    for i, states in enumerate(blocks):
        original = states["source"]
        topology = audit_patch(points, original)
        ports = link_ports(original, protected)
        boundary = directed_boundary(original)
        for u, v in boundary:
            seam[tuple(sorted((u, v)))].add(i)
        for mesh in states.values():
            if audit_patch(points, mesh) != topology or link_ports(mesh, protected) != ports:
                raise ValueError("Pair block fails directed border, fan or topology check")
            if not set(mesh.ravel()).issubset(set(original.ravel())):
                raise ValueError("Block references a vertex slot it never owned")
            for e in edge_incidence(mesh):
                by_edge[e].add(i)
            for face in mesh.tolist():
                by_face[tuple(sorted(face))].add(i)
    if any(len(owned) > 1 and owned != seam.get(e) for e, owned in by_edge.items()):
        raise ValueError("Two selectable blocks can claim the same non-interface edge")
    if any(len(s) > 1 for s in by_face.values()):
        raise ValueError("Two selectable blocks can claim the same triangle")
    reference = audit(points, source)
    meshes = {}
    for arm in ARMS:
        f = np.concatenate([b[arm] for b in blocks])
        if len(f) != total_faces or audit(points, f) != reference:
            raise ValueError(f"Assembled {arm} fails matched faces or topology")
        meshes[arm] = compact(points, f)
    # Exercise states across adjacent blocks while keeping each pair atomic.
    mixed = np.concatenate([b[ARMS[i % len(ARMS)]] if i % 4 else b["source"]
                            for i, b in enumerate(blocks)])
    if audit(points, mixed) != reference:
        raise ValueError("Representative mixed cut fails topology")
    return meshes


def prepare(item):
    row, assignment, base, ownership, seams, out = item
    started = time.perf_counter()
    slug = row["asset"]
    owner_path, seam_path = ownership / f"{slug}.npz", seams / f"{slug}.npz"
    response = base / slug / "response.json"
    if (digest(owner_path) != assignment["ownership_sha256"]
            or digest(seam_path) != assignment["seams_sha256"]
            or digest(response) != row["response_sha256"]):
        raise ValueError(f"Frozen geometry changed: {slug}")
    with np.load(owner_path, allow_pickle=False) as data:
        owners, quotas, nodes = (data[k] for k in ("owners", "quotas", "nodes"))
    with np.load(seam_path, allow_pickle=False) as data:
        points, faces = data["points"], data["faces"]
    candidate = read(response)
    patches = [faces[owners == i] for i in range(len(nodes))]
    fallback = [np.unique(p)[np.asarray(r["indices"], dtype=np.int64)].reshape(-1, 3)
                for p, r in zip(patches, candidate, strict=True)]
    blocks, diagnostics = [], []
    incidence = np.bincount(faces.ravel(), minlength=len(points))
    for pair in pair_blocks(faces, owners, patches, quotas):
        originals = [patches[i] for i in pair]
        source = np.concatenate(originals)
        default = np.concatenate([fallback[i] for i in pair])
        states = {arm: default for arm in ARMS}
        if len(pair) == 2:
            record = {"nodes": [int(nodes[k]) for k in pair], "source_faces": len(source),
                      "target_faces": int(sum(quotas[k] for k in pair))}
            try:
                states, edits = solve_block(points, incidence, pair, originals, quotas)
            except ValueError as error:
                record.update(status="fallback", reason=str(error))
            else:
                record.update(status="edited", source_slot_replacements=edits)
            diagnostics.append(record)
        blocks.append({"source": source, **states})
    edited = [r for r in diagnostics if r["status"] == "edited"]
    record = {"asset": slug, "group": row["group"], "source_faces": len(faces),
              "target_faces": int(quotas.sum()), "pair_results": diagnostics,
              "edited_source_faces": sum(r["source_faces"] for r in edited),
              "joint_collapses": sum(len(r["source_slot_replacements"]) for r in edited)}
    if not edited:
        return {**record, "status": "no_qualifying_pairs"}
    try:
        meshes = verify_block_states(points, blocks, int(quotas.sum()), faces)
    except ValueError as error:
        return {**record, "status": "assembly_ineligible", "reason": str(error)}
    hashes = export_appearance_objs(out / slug, meshes)
    return {**record, "status": "eligible", "seconds": time.perf_counter() - started,
            "obj_sha256": hashes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ownership", type=Path, required=True)
    parser.add_argument("--seams", type=Path, required=True)
    parser.add_argument("--bc6", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    stock = ROOT / "tools/mmtrain/base_cut_bc6_geometry_20261203.json"
    compatible = ROOT / "tools/mmtrain/base_cut_bc7_geometry_20261203.json"
    data = read(args.ownership)
    bc3 = ROOT / "tools/mmtrain/base_cut_bc3_geometry_20261202.json"
    if (digest(args.bc6) != digest(stock) or read(compatible)["bc6_geometry_sha256"] != digest(stock)
            or read(stock)["bc3_geometry_sha256"] != digest(bc3)
            or read(bc3)["bc2_ownership_sha256"] != digest(args.ownership)
            or data["seam_receipt_sha256"] != digest(args.seams)):
        raise ValueError("Archived source and compatibility chain mismatch")
    allowed = {r["asset"] for r in read(compatible)["assets"] if r["status"] == "eligible"}
    ownership = {r["asset"]: r for r in data["assets"]}
    args.out.mkdir(parents=True, exist_ok=False)
    jobs = [(row, ownership[row["asset"]], args.bc6.parent, args.ownership.parent,
             args.seams.parent, args.out) for row in read(stock)["assets"] if row["asset"] in allowed]
    output = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        for row in pool.map(prepare, jobs):
            output.append(row)
            print(row["asset"], row["status"], row["joint_collapses"],
                  row["edited_source_faces"], row.get("reason"), flush=True)
    receipt = {"status": "complete", "bc6_sha256": digest(stock),
               "bc7_sha256": digest(compatible), "script_sha256": digest(Path(__file__)),
               "assets": output}
    (args.out / "geometry_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n",
                                                   encoding="utf-8")


if __name__ == "__main__":
    main()

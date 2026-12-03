#!/usr/bin/env python3
"""Replay the global solver's quotas with exactly the original group requests."""

import argparse
from pathlib import Path
import time

import numpy as np

from audit_base_cut_quota_scores import read
from preflight_appearance_meshes import export_appearance_objs
from preflight_base_cut_seams import ROOT, digest
from prepare_base_cut_controls import audit
from prepare_grouped_meshoptimizer import assemble
from prepare_v13_boundary_controls import GROUPS, LOCKED, WORKER, simplify
from run_operator_floor_decomposition_20261201 import (
    EXPECTED_BENCH_SHA256, EXPECTED_BENCH_SOURCE_SHA256, EXPECTED_DEVICE, group_bootstrap, write_json,
)
from score_base_cut_controls import METRICS
from score_v13_boundary_controls import STOCK, classify, evaluate

REPLAY = "v13_replayed_pool_quota"
SEED = 20261219


def prepare(row, archived_request, source_path, module, folder):
    start = time.perf_counter()
    folder.mkdir()
    if digest(source_path) != row["source_slots_sha256"]:
        raise ValueError("Frozen source slots changed")
    with np.load(source_path, allow_pickle=False) as data:
        points, faces = data["points"], data["faces"]
    requests = archived_request[:-2]
    old, new = row["fixed_quotas"], row["arms"][LOCKED]["group_quotas"]
    if [r["quota"] for r in requests] != old or sum(new) != row["faces"]:
        raise ValueError("Archived before/after group budgets changed")
    # Every coordinate is a source slot. Recover its original id before
    # creating the same local order the BC-18 worker used.
    point_slot = {tuple(p): i for i, p in enumerate(points.tolist())}
    if len(point_slot) != len(points):
        raise ValueError("Expected unique welded source coordinates")
    patches, job = [], []
    for r, quota in zip(requests, new, strict=True):
        slots = np.asarray([point_slot[tuple(p)] for p in np.reshape(r["positions"], (-1, 3)).tolist()])
        triangles = slots[np.asarray(r["indices"], dtype=int).reshape(-1, 3)]
        patches.append(triangles)
        job.append((triangles, quota, slots[r["pins"]]))
    outputs, runs = simplify(points, job, module, folder)
    forward = read(folder / "forward_request.json")
    if forward != [dict(r, quota=q) for r, q in zip(requests, new, strict=True)]:
        raise ValueError("The independent solves changed more than quota")
    counts = [len(g) for g in outputs]
    result = {k: row[k] for k in ("asset", "group", "faces", "source_sha256")}
    result.update(old_quotas=old, replayed_quotas=new, actual_quotas=counts, worker=runs,
                  archived_request_sha256=row["worker"][0]["request_sha256"])
    status = {"status": "quota_miss"}
    hashes = {}
    if counts == new:
        try:
            mesh = assemble(points, patches, outputs, audit(points, faces), row["faces"])
        except ValueError as error:
            status = {"status": "topology_exclusion", "reason": str(error)}
        else:
            hashes = export_appearance_objs(folder, {REPLAY: mesh})
            status = {"status": "eligible"}
    return {**result, "arms": {REPLAY: status}, "obj_sha256": hashes, "preparation_seconds": time.perf_counter() - start}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("prior-geometry", "prior-scores", "module", "ownership", "seams", "out"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    parser.add_argument("--geometry-only", action="store_true")
    args = parser.parse_args()
    for k, v in vars(args).items():
        if isinstance(v, Path):
            setattr(args, k, v.resolve())
    tools = ROOT / "tools/mmtrain"
    atlas_path = tools / "operator_floor_decomposition_20261201.json"
    baseline_path = tools / "base_cut_bc3_geometry_20261202.json"
    protocol = tools / "BASE_CUT_BC19_PROTOCOL_20261203.md"
    old, scores, atlas, baseline, ownership = map(read, (args.prior_geometry, args.prior_scores, atlas_path, baseline_path, args.ownership))
    if (old["status"] != "complete" or scores["status"] != "complete" or len(old["assets"]) != 8
            or scores["geometry_sha256"] != digest(args.prior_geometry) or scores["atlas_sha256"] != digest(atlas_path)
            or old["worker_sha256"] != digest(WORKER) or digest(args.module) != old["module_sha256"]
            or old["bc3_geometry_sha256"] != digest(baseline_path) or baseline["bc2_ownership_sha256"] != digest(args.ownership)
            or ownership["seam_receipt_sha256"] != digest(args.seams)
            or digest(Path(atlas["bench"])) != EXPECTED_BENCH_SHA256
            or digest(Path(atlas["bench_source"])) != EXPECTED_BENCH_SOURCE_SHA256):
        raise ValueError("Expected the frozen BC-18 inputs, solver, and renderer")
    fields = {"prior_geometry_sha256": digest(args.prior_geometry), "prior_scores_sha256": digest(args.prior_scores),
              "protocol_sha256": digest(protocol), "module_sha256": digest(args.module),
              "script_sha256": digest(Path(__file__)), "bench_sha256": EXPECTED_BENCH_SHA256, "device": EXPECTED_DEVICE}
    geometry = args.out / "geometry_receipt.json"
    folders = args.out / "geometry"
    if not geometry.exists():
        folders.mkdir(parents=True, exist_ok=False)
        own = {r["asset"]: r for r in ownership["assets"]}
        models = []
        for r in old["assets"]:
            slug = r["asset"]
            source = args.prior_geometry.parent / slug / "forward_request.json"
            if digest(source) != r["worker"][0]["request_sha256"] or r["arms"][LOCKED]["status"] != "eligible":
                raise ValueError("No valid whole-mesh allocation to replay")
            row = prepare({**r, "source_slots_sha256": own[slug]["seams_sha256"]}, read(source),
                          args.seams.parent / f"{slug}.npz", args.module, folders / slug)
            models.append(row)
            print(slug, row["arms"][REPLAY]["status"], flush=True)
        write_json(geometry, {"status": "complete", "assets": models, **fields})
    prepared = read(geometry)
    if prepared["status"] != "complete" or any(prepared[k] != v for k, v in fields.items()):
        raise ValueError("Prepared replay differs from the frozen run")
    if args.geometry_only:
        return
    out = args.out / "captures"
    out.mkdir(exist_ok=False)
    originals, archived = ({r["asset"]: r for r in group["assets"]} for group in (atlas, scores))
    rows = []
    report = {"status": "running", "assets": rows, "geometry_sha256": digest(geometry), **fields}
    receipt = args.out / "score_receipt.json"
    for r in prepared["assets"]:
        slug = r["asset"]
        prior = archived[slug]
        row = evaluate(r, originals[slug], {**prior, "stock_faces": r["faces"]}, atlas, folders / slug, out / slug)
        row["means"].update(prior["means"])
        rows.append(row)
        write_json(receipt, report)
        print(slug, row["new_candidate_frames"], flush=True)
    effects = {}
    for a, b in ((REPLAY, GROUPS), (LOCKED, REPLAY), (REPLAY, STOCK)):
        paired = [r for r in rows if REPLAY in r["means"]]
        metrics = {m: group_bootstrap([{"group": r["group"], "delta": r["means"][a][m] - r["means"][b][m]}
                                        for r in paired], "delta", seed=SEED) for m in METRICS} if paired else {}
        effects[f"{a}_minus_{b}"] = {"models": [r["asset"] for r in paired], "metrics": metrics,
                                     "decision": classify(metrics, len(paired))}
    report.update(status="complete", effects=effects)
    write_json(receipt, report)


if __name__ == "__main__":
    main()

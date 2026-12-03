#!/usr/bin/env python3
"""Verify BC-16 raw stock counts and recompute the paired image-quality gate."""

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from audit_base_cut_quota_scores import check_log, psnr, read
from audit_base_cut_scores import ROOT, digest, load
from audit_render_scored_seams import flip
from prepare_clusterlod_exact_faces import GROUPED, STOCK
from run_operator_floor_decomposition_20261201 import group_bootstrap, write_json
from score_clusterlod_exact_faces import ARMS, SEED

METRICS = ("psnr_db", "ldr_flip")


def check_geometry(row, folder, baseline):
    for cap in row["stock"]["captures"]:
        stem = f"cut-{cap['level']}"
        raw, log = folder / f"{stem}.obj", folder / f"{stem}.log"
        if digest(raw) != cap["raw_sha256"] or digest(log) != cap["log_sha256"]:
            raise ValueError("Stock export archive changed")
        with raw.open(encoding="utf-8") as stream:
            faces = sum(line.startswith("f ") for line in stream)
        if faces != cap["faces"] or faces != (row["source_faces"] if cap["level"] == 0 else row["stock_faces"]):
            raise ValueError("Stock face count differs from native OBJ export")
    tested = 0
    if "grouped" in row:
        for tag, run in zip(("forward", "reverse"), row["grouped"]["worker"], strict=True):
            if (digest(folder / f"{tag}_request.json") != run["request_sha256"]
                    or digest(folder / f"{tag}_response.json") != run["response_sha256"]):
                raise ValueError("Corrected worker request or response archive changed")
        forward, reverse = (read(folder / f"{tag}_response.json") for tag in ("forward", "reverse"))
        if forward != reverse[::-1]:
            raise ValueError("Corrected worker output changed with batch order")
        tested = len(forward)
    if row["status"] != "eligible":
        return tested
    selected = row["grouped"]["selected_quotas"]
    groups = row["grouped"]["groups"]
    if (sum(selected) != row["stock_faces"] or sum(g["old_quota"] for g in groups) != row["bc15_faces"]
            or [g["nodes"] for g in groups] != baseline["arms"]["group_8"]["effective_groups"]
            or any(q not in g["admitted_quotas"] for q, g in zip(selected, groups, strict=True))):
        raise ValueError("Selected quotas are inexact or change the BC-15 effective group layout")
    for arm in ARMS:
        p = folder / f"{arm}.obj"
        with p.open(encoding="utf-8") as stream:
            faces = sum(line.startswith("f ") for line in stream)
        if digest(p) != row["obj_sha256"][p.name] or faces != row["stock_faces"]:
            raise ValueError("Pinned render OBJ does not reproduce the exact count")
    return tested


def audit_images(row, geo, atlas):
    refs = {r["distance"]: r for r in atlas["runs"] if r["arm"] == "reference_full"}
    captures = {(r["distance"], r["arm"]): r for r in row["runs"]}
    reported = {(r["distance"], r["view"]): r["metrics"] for r in row["views"]}
    values = defaultdict(list)
    errors = dict.fromkeys(METRICS, 0.0)
    if set(captures) != {(d, m) for d in refs for m in ARMS} or len(reported) != 24:
        raise ValueError("Recorded camera coverage differs from the frozen set")
    for d, ref in refs.items():
        for arm in ARMS:
            run = captures[d, arm]
            check_log(run, ref)
            obj = ROOT / run["command"][-1].removeprefix("/mnt/e/ManyMesh/")
            if digest(obj) != geo["obj_sha256"][f"{arm}.obj"]:
                raise ValueError("Render command did not load the exact-face geometry")
        for i, item in enumerate(ref["images"]):
            image = load(item)
            for arm in ARMS:
                frame = captures[d, arm]["images"][i]
                for m, result in zip(METRICS, (psnr(image, frame), flip(item, frame)), strict=True):
                    values[arm, m].append(result)
                    errors[m] = max(errors[m], abs(result - reported[d, i][arm][m]))
    return {"asset": row["asset"], "group": row["group"], "errors": errors, "paired_views": len(reported),
            "means": {a: {m: mean(values[a, m]) for m in METRICS} for a in ARMS}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("geometry", "scores", "out"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    atlas_path = tools / "operator_floor_decomposition_20261201.json"
    baseline_path = tools / "base_cut_bc15_geometry_20261203.json"
    score, geometry = read(args.scores), read(args.geometry)
    if (score["status"] != "complete" or score["geometry_sha256"] != digest(args.geometry)
            or score["atlas_sha256"] != digest(atlas_path) or geometry["bc15_sha256"] != digest(baseline_path)):
        raise ValueError("BC-16 evidence lineage changed")
    atlas, baseline, by_asset = ({r["asset"]: r for r in d["assets"]} for d in (read(atlas_path), read(baseline_path), geometry))
    if len(score["assets"]) != 12 or {r["asset"] for r in score["assets"]} != by_asset.keys():
        raise ValueError("Recorded cohort differs from geometry preflight")
    checks = []
    paired_worker_requests = 0
    for row in score["assets"]:
        slug = row["asset"]
        expected = by_asset[slug]
        paired_worker_requests += check_geometry(expected, args.geometry.parent / slug, baseline[slug])
        if row["status"] != ("scored" if expected["status"] == "eligible" else expected["status"]):
            raise ValueError("Stock face budget or topology eligibility changed before capture")
        if row["status"] == "scored":
            checks.append(audit_images(row, expected, atlas[slug]))
            print(slug, "raw metrics verified", flush=True)
    errors = {m: max((r["errors"][m] for r in checks), default=0.0) for m in METRICS}
    if len(checks) != score["scored_models"] or any(v > 1e-9 for v in errors.values()):
        raise ValueError("Independent audit disagrees with recorded counts or raw image metrics")
    effects = {m: group_bootstrap([{"group": r["group"], "delta": r["means"][GROUPED][m] - r["means"][STOCK][m]}
                                   for r in checks], "delta", seed=SEED) for m in METRICS} if checks else {}
    for m, value in effects.items():
        expected = score["effects"][m]
        if (value["group_count"] != expected["group_count"] or abs(value["mean"] - expected["mean"]) > 1e-9
                or not np.allclose(value["ci95_percentile"], expected["ci95_percentile"], atol=1e-9, rtol=0)):
            raise ValueError(f"Paired interval did not reproduce for {m}")
    verdict = "insufficient_exact_pairs"
    if len(checks) >= 8:
        passed = effects["psnr_db"]["ci95_percentile"][0] > 0.5 and effects["ldr_flip"]["ci95_percentile"][1] < 0
        verdict = "static_gate_passed" if passed else "static_gate_failed"
    if verdict != score["decision"]:
        raise ValueError("Audited raw-image gate differs from the registered decision")
    write_json(args.out, {"status": "pass", "decision": verdict, "score_sha256": digest(args.scores),
                         "script_sha256": digest(Path(__file__)), "errors": errors, "effects": effects,
                         "paired_worker_requests": paired_worker_requests,
                         "candidate_frames": 2 * sum(r["paired_views"] for r in checks), "assets": checks})


if __name__ == "__main__":
    main()

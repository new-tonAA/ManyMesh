#!/usr/bin/env python3
"""Audit exact quota changes and raw-frame PSNR in the group replay."""

import argparse
import json
import math
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import read
from audit_base_cut_scores import ROOT, digest
from audit_v13_boundary_controls import audit_frames


def audit_quota_change(current, prior, directory, previous):
    old = previous / "forward_request.json"
    if digest(old) != current["archived_request_sha256"] or digest(old) != prior["worker"][0]["request_sha256"]:
        raise ValueError("Original group requests changed")
    requests, responses = [], []
    for name, run in zip(("forward", "reverse"), current["worker"], strict=True):
        request, response = (directory / f"{name}_{kind}.json" for kind in ("request", "response"))
        if digest(request) != run["request_sha256"] or digest(response) != run["response_sha256"]:
            raise ValueError("Archived group replay batch changed")
        requests.append(read(request))
        responses.append(read(response))
    if requests[0] != requests[1][::-1] or responses[0] != responses[1][::-1]:
        raise ValueError("Replay is order-dependent")
    new = prior["arms"]["v13_global_locked"]["group_quotas"]
    expected = [dict(r, quota=q) for r, q in zip(read(old)[:-2], new, strict=True)]
    if (requests[0] != expected or current["replayed_quotas"] != new
            or current["actual_quotas"] != [len(r["indices"]) // 3 for r in responses[0]]):
        raise ValueError("Replay changed solver inputs beyond requested quotas")
    return len(new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("prior-geometry", "prior-scores", "geometry", "scores", "out"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    score, geometry, prior, old_scores, bc16, atlas = map(read, (
        args.scores, args.geometry, args.prior_geometry, args.prior_scores,
        tools / "base_cut_bc16_scores_20261203.json", tools / "operator_floor_decomposition_20261201.json"))
    if (score["status"] != "complete" or score["geometry_sha256"] != digest(args.geometry)
            or score["prior_geometry_sha256"] != digest(args.prior_geometry)
            or score["prior_scores_sha256"] != digest(args.prior_scores)):
        raise ValueError("A frozen source receipt has changed")
    new, old, comparator, native, references = ({r["asset"]: r for r in d["assets"]}
                                                 for d in (geometry, prior, old_scores, bc16, atlas))
    if len(new) != 8 or {r["asset"] for r in score["assets"]} != new.keys():
        raise ValueError("The cohort has changed")
    rows, requests = [], 0
    for r in score["assets"]:
        slug = r["asset"]
        requests += audit_quota_change(new[slug], old[slug], args.geometry.parent / "geometry" / slug,
                                       args.prior_geometry.parent / slug)
        older = {"runs": [*comparator[slug]["runs"], *native[slug]["runs"]]}
        rows.append(audit_frames(r, new[slug], older, references[slug]))
    if len({r["group"] for r in rows}) != len(rows):
        raise ValueError("Expected one asset in each frozen source group")
    intervals = {}
    for label, old_effect in score["effects"].items():
        a, b = label.split("_minus_")
        values = np.array([r["psnr_db"][a] - r["psnr_db"][b] for r in rows
                           if "v13_replayed_pool_quota" in r["psnr_db"]])
        if not len(values):
            continue
        expected = old_effect["metrics"]["psnr_db"]
        samples = np.random.default_rng(20261219).integers(len(values), size=(20_000, len(values)))
        ci = np.quantile(values[samples].mean(axis=1), [0.025, 0.975])
        if not math.isclose(values.mean(), expected["mean"], abs_tol=1e-9) or not np.allclose(ci, expected["ci95_percentile"], atol=1e-9, rtol=0):
            raise ValueError(f"Independent interval differs for {label}")
        intervals[label] = {"mean": float(values.mean()), "ci95_percentile": ci.tolist()}
    receipt = {"status": "pass", "score_sha256": digest(args.scores), "script_sha256": digest(Path(__file__)),
               "verified_wasm_requests": requests, "rehashed_candidate_frames": sum(r["rehashed_candidate_frames"] for r in rows),
               "max_psnr_error_db": max(r["max_psnr_error_db"] for r in rows), "effects": intervals, "assets": rows}
    with args.out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(receipt, f, indent=2, allow_nan=False)
        f.write("\n")
    print(requests, "requests and", receipt["rehashed_candidate_frames"], "frames verified")


if __name__ == "__main__":
    main()

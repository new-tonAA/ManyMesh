#!/usr/bin/env python3
"""Verify that the global requests differ only by pins and audit image pairs."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

import numpy as np

from audit_base_cut_quota_scores import check_log, psnr, read
from audit_base_cut_scores import ROOT, digest, load


def audit_requests(row, directory):
    requests, responses = [], []
    for name, run in zip(("forward", "reverse"), row["worker"], strict=True):
        request, response = (directory / f"{name}_{kind}.json" for kind in ("request", "response"))
        if digest(request) != run["request_sha256"] or digest(response) != run["response_sha256"]:
            raise ValueError("Pinned solver request or response bytes changed")
        requests.append(read(request))
        responses.append(read(response))
    if requests[0] != requests[1][::-1] or responses[0] != responses[1][::-1]:
        raise ValueError("Forward and reverse batches disagree")
    grouped = requests[0][:-2]
    locked, released = requests[0][-2:]
    if ({k: v for k, v in locked.items() if k != "pins"} != {k: v for k, v in released.items() if k != "pins"}
            or len(locked["pins"]) != row["shared_pins"] or released["pins"]):
        raise ValueError("Global locked and released calls differ beyond their pins")
    global_counts = [len(r["indices"]) // 3 for r in responses[0][-2:]]
    expected = [row["arms"][a]["output_faces"] for a in ("v13_global_locked", "v13_global_released")]
    if ([r["quota"] for r in grouped] != row["fixed_quotas"] or locked["quota"] != row["faces"]
            or global_counts != expected):
        raise ValueError("Exact archived quotas changed")
    return len(grouped) + 2


def audit_frames(row, geometry, archive, atlas):
    refs = {r["distance"]: r for r in atlas["runs"] if r["arm"] == "reference_full"}
    runs = {(r["distance"], r["arm"]): r for r in (*row["runs"], *archive["runs"])}
    values = {(r["distance"], r["view"]): r["metrics"] for r in row["views"]}
    psnrs = defaultdict(list)
    max_error = 0.0
    for d, ref in refs.items():
        selected = {arm: r for (distance, arm), r in runs.items() if distance == d}
        for arm, run in selected.items():
            check_log(run, ref)
            if arm in geometry["arms"]:
                obj = ROOT / run["command"][-1].removeprefix("/mnt/e/ManyMesh/")
                if digest(obj) != geometry["obj_sha256"][f"{arm}.obj"]:
                    raise ValueError("Capture source OBJ changed")
        for v, image in enumerate(ref["images"]):
            ref_rgb = load(image)
            if values[d, v].keys() != selected.keys():
                raise ValueError("Capture arms differ from the paired measurements")
            for arm, run in selected.items():
                value = psnr(ref_rgb, run["images"][v])
                psnrs[arm].append(value)
                max_error = max(max_error, abs(value - values[d, v][arm]["psnr_db"]))
    if max_error > 1e-9 or any(len(v) != 24 for v in psnrs.values()):
        raise ValueError("Independent raw-pixel PSNR did not reproduce")
    return {"asset": row["asset"], "group": row["group"], "rehashed_candidate_frames": sum(len(v) for v in psnrs.values()),
            "max_psnr_error_db": max_error, "psnr_db": {arm: math.fsum(s) / len(s) for arm, s in psnrs.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("geometry", "scores", "out"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    args = parser.parse_args()
    tools = ROOT / "tools/mmtrain"
    bc16_path = tools / "base_cut_bc16_scores_20261203.json"
    atlas_path = tools / "operator_floor_decomposition_20261201.json"
    score, geo, bc16, atlas = map(read, (args.scores, args.geometry, bc16_path, atlas_path))
    if (score["status"] != "complete" or score["geometry_sha256"] != digest(args.geometry)
            or score["bc16_scores_sha256"] != digest(bc16_path) or score["atlas_sha256"] != digest(atlas_path)):
        raise ValueError("The completed run must match the frozen geometry and archived comparators")
    geometry, archive, originals = ({r["asset"]: r for r in d["assets"]} for d in (geo, bc16, atlas))
    if {r["asset"] for r in score["assets"]} != geometry.keys() or len(geometry) != 8:
        raise ValueError("The audited cohort changed")
    rows, exact_pairs = [], 0
    for row in score["assets"]:
        slug = row["asset"]
        exact_pairs += audit_requests(geometry[slug], args.geometry.parent / slug)
        rows.append(audit_frames(row, geometry[slug], archive[slug], originals[slug]))
    effects = {}
    for contrast, original in score["effects"].items():
        a, b = contrast.split("_minus_")
        groups = defaultdict(list)
        for r in rows:
            values = r["psnr_db"]
            if a in values and b in values:
                groups[r["group"]].append(values[a] - values[b])
        if not groups:
            continue
        values = np.asarray([math.fsum(v) / len(v) for v in groups.values()])
        samples = np.random.default_rng(20261218).integers(len(values), size=(20_000, len(values)))
        estimate = float(values.mean())
        ci = np.quantile(values[samples].mean(axis=1), [0.025, 0.975])
        expected = original["metrics"]["psnr_db"]
        if not math.isclose(estimate, expected["mean"], rel_tol=0, abs_tol=1e-9) or not np.allclose(ci, expected["ci95_percentile"], atol=1e-9, rtol=0):
            raise ValueError(f"Independent confidence interval differs for {contrast}")
        effects[contrast] = {"mean": estimate, "ci95_percentile": ci.tolist()}
    result = {"status": "pass", "score_sha256": digest(args.scores), "script_sha256": digest(Path(__file__)),
              "verified_wasm_requests": exact_pairs, "rehashed_candidate_frames": sum(r["rehashed_candidate_frames"] for r in rows),
              "max_psnr_error_db": max(r["max_psnr_error_db"] for r in rows), "effects": effects, "assets": rows}
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(result["verified_wasm_requests"], "WASM requests and", result["rehashed_candidate_frames"], "frames verified")


if __name__ == "__main__":
    main()

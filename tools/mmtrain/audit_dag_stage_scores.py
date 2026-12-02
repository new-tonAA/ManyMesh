#!/usr/bin/env python3
"""Rehash and independently score PSNR for every admitted BC-5 capture."""

import argparse
import json
import math
from pathlib import Path

from audit_base_cut_scores import ROOT, digest, load
from audit_base_cut_quota_scores import check_log, psnr, read


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    archive = ROOT / "tools/mmtrain/operator_floor_decomposition_20261201.json"
    score, geometry, source = [read(p) for p in (args.scores, args.geometry, archive)]
    if (score["status"] != "complete" or score["geometry_sha256"] != digest(args.geometry)
            or score["image_archive_sha256"] != digest(archive)):
        raise ValueError("Incomplete or unbound BC-5 experiment")
    records = {a["asset"]: a for a in geometry["assets"]}
    refs = {a["asset"]: a for a in source["assets"]}
    checked, max_error = 0, 0.0
    deltas = {}
    for row in score["assets"]:
        slug = row["asset"]
        record = records[slug]
        if row["status"] != "scored":
            if record["status"] == "eligible":
                raise ValueError("An eligible asset was not scored")
            continue
        if record["status"] != "eligible" or row["faces"] != record["target_faces"]:
            raise ValueError("Scored geometry failed the frozen budget")
        groups = {k: [] for k in row["means"]}
        runs = {(r["arm"], r["distance"]): r for r in row["runs"]}
        view_scores = {(v["distance"], v["view"]): v["scores"] for v in row["views"]}
        for arm, samples in groups.items():
            for reference in (r for r in refs[slug]["runs"] if r["arm"] == "reference_full"):
                distance = reference["distance"]
                run = runs[arm, distance]
                check_log(run, reference)
                for i, (a, b) in enumerate(zip(reference["images"], run["images"], strict=True)):
                    numeric = psnr(load(a), b)
                    stored = view_scores[distance, i][arm]["psnr_db"]
                    max_error = max(max_error, abs(stored - numeric))
                    samples.append(numeric)
                    checked += 1
            if len(samples) != 24:
                raise ValueError("Expected 24 checked draws per asset and arm")
        means = {arm: math.fsum(xs) / len(xs) for arm, xs in groups.items()}
        deltas[slug] = means["direct"] - means["staged"]
        max_error = max(max_error, abs(deltas[slug] - row["direct_minus_staged"]["psnr_db"]))
    if not checked or max_error > 1e-9:
        raise ValueError("Independent PSNR audit failed")
    result = {"status": "pass", "score_sha256": digest(args.scores),
              "script_sha256": digest(Path(__file__)), "checked_capture_frames": checked,
              "max_abs_psnr_error_db": max_error, "direct_minus_staged_db": deltas}
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"Verified {checked} frames, maximum difference {max_error:.3g} dB", flush=True)


if __name__ == "__main__":
    main()

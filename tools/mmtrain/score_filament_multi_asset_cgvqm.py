#!/usr/bin/env python3
"""Score validated lossless AA-screen videos with the pinned CGVQM adapter."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np


ASSETS = ("camera", "cloth", "material_sphere", "monkey", "rounded_cube",
          "shapes", "sphere", "torus")
MODES = ("native", "taa", "msaa4")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video-validation", type=Path, required=True)
    parser.add_argument("--adapter", type=Path, required=True)
    parser.add_argument("--cgvqm-root", type=Path, required=True)
    parser.add_argument("--torch-home", type=Path, required=True)
    parser.add_argument("--run-root", type=Path, required=True,
                        help="ignored output directory for per-pair adapter receipts")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    validation = json.loads(args.video_validation.read_text(encoding="utf-8"))
    for asset in ASSETS:
        for mode in MODES:
            for arm in (f"source_{mode}", f"cut_{mode}"):
                record = validation["assets"][asset][arm]
                video = Path(record["video_path"])
                if not record["pixel_exact"] or sha256(video) != record["video_sha256"]:
                    raise ValueError(f"Video validation/hash mismatch: {asset}/{arm}")

    results = {asset: {} for asset in ASSETS}
    total = len(ASSETS) * len(MODES)
    completed = 0
    for asset in ASSETS:
        for mode in MODES:
            distorted = Path(validation["assets"][asset][f"cut_{mode}"]["video_path"])
            reference = Path(validation["assets"][asset][f"source_{mode}"]["video_path"])
            output = args.run_root.resolve() / "cgvqm" / asset / f"{mode}.json"
            output.parent.mkdir(parents=True, exist_ok=True)
            command = [
                sys.executable, str(args.adapter.resolve()),
                "--cgvqm-root", str(args.cgvqm_root.resolve()),
                "--distorted", str(distorted.resolve()),
                "--reference", str(reference.resolve()),
                "--out", str(output.resolve()),
                "--model", "CGVQM-5", "--device", "cpu", "--patch-pool", "mean",
                "--patch-scale", "4", "--cpu-threads", "4",
                "--torch-home", str(args.torch_home.resolve()),
            ]
            start = time.perf_counter()
            process = subprocess.run(command, capture_output=True, text=True)
            elapsed = time.perf_counter() - start
            if process.returncode:
                raise RuntimeError(
                    f"CGVQM failed for {asset}/{mode}:\n{process.stderr}\n{process.stdout}")
            run = json.loads(output.read_text(encoding="utf-8"))
            results[asset][mode] = {
                "score": run["score"],
                "elapsed_seconds": elapsed,
                "receipt_path": str(output.resolve()),
                "receipt_sha256": sha256(output),
                "reference_video_sha256": run["reference"]["sha256"],
                "candidate_video_sha256": run["distorted"]["sha256"],
            }
            completed += 1
            print(f"CGVQM-5 {asset}/{mode}: {run['score']:.6f} "
                  f"({completed}/{total})", flush=True)

    aggregate = {"asset_count": len(ASSETS), "by_mode": {}}
    first_run_path = Path(results[ASSETS[0]][MODES[0]]["receipt_path"])
    first_run = json.loads(first_run_path.read_text(encoding="utf-8"))
    runtime = {
        "upstreamRepository": first_run["upstreamRepository"],
        "upstreamCommit": first_run["upstreamCommit"],
        "decoder": first_run["decoder"],
        "opencvVersion": first_run["opencvVersion"],
        "torchVersion": first_run["torchVersion"],
        "torchvisionVersion": first_run["torchvisionVersion"],
        "device": first_run["device"],
        "cpuThreads": first_run["cpuThreads"],
        "patchPool": first_run["patchPool"],
        "patchScale": first_run["patchScale"],
        "calibrationWeightsSha256": first_run["calibrationWeightsSha256"],
        "r3d18WeightsSha256": first_run["r3d18WeightsSha256"],
    }
    for mode in MODES:
        scores = [results[asset][mode]["score"] for asset in ASSETS]
        aggregate["by_mode"][mode] = {
            "mean_of_asset_scores": float(np.mean(scores)),
            "median_of_asset_scores": float(np.median(scores)),
            "per_asset_scores": {asset: results[asset][mode]["score"]
                                 for asset in ASSETS},
        }
    receipt = {
        "schema": "manymesh-filament-multi-asset-cgvqm-screen-v1",
        "metric": "CGVQM-5",
        "score_direction": "higher_is_better",
        "comparison": "cut video against full-source video with matching AA mode",
        "runtime": runtime,
        "batch_scorer_sha256": sha256(Path(__file__).resolve()),
        "assets": results,
        "aggregate": aggregate,
        "limits": [
            "The eight assets are repository development fixtures, not held-out confirmation assets.",
            "Cross-AA score differences are descriptive because each mode has its own reference video.",
            "CGVQM is a full-reference proxy and does not replace human preference or mobile timing.",
        ],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()

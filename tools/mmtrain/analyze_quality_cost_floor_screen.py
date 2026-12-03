#!/usr/bin/env python3
"""Apply the fixed quality-floor/cost gate to an existing GPU capture.

This is a screening analysis, not a new capture.  It prevents a faster but
visibly worse cut from being reported as a performance win.  The capture is
the local Iris Xe/D3D12 development receipt; it is not mobile evidence.
"""

import argparse
import hashlib
import json
from pathlib import Path
from statistics import median


QUALITY_FLOOR = {
    "psnr_db_delta_min": -0.10,
    "ssim_delta_min": -0.001,
    "flip_delta_max": 0.0001,
    "silhouette_delta_max": 0.0001,
}
COST_REDUCTION_MIN = 0.05
CANDIDATES = (
    "qem-msaa4", "meshopt-msaa4", "cluster1-msaa4", "cluster2-msaa4",
    "mix10-msaa4", "mix20-msaa4", "mix30-msaa4",
)
DEFAULT_CANDIDATES = ("mix10-msaa4", "mix20-msaa4", "mix30-msaa4")
CONTROL_ONLY = {"qem-msaa4", "meshopt-msaa4", "cluster1-msaa4", "cluster2-msaa4"}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def summarize(mode):
    samples = mode.get("gpu_ms")
    if not isinstance(samples, list) or not samples:
        raise ValueError("mode has no GPU samples")
    if any(float(value) <= 0 for value in samples):
        raise ValueError("GPU samples must be positive")
    quality = mode["quality"]
    required = ("psnr_db", "ssim", "flip")
    if any(key not in quality for key in required):
        raise ValueError("mode lacks a required quality metric")
    if "silhouette_xor_fraction" not in mode:
        raise ValueError("mode lacks silhouette_xor_fraction")
    return {
        "p50_ms": median(float(value) for value in samples),
        "psnr_db": float(quality["psnr_db"]),
        "ssim": float(quality["ssim"]),
        "flip": float(quality["flip"]),
        "silhouette": float(mode["silhouette_xor_fraction"]),
    }


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=root /
                        "tools/mmtrain/equal_gpu_time_instance_mix_capture_20261128.json")
    parser.add_argument("--baseline", default="meshopt-msaa4",
                        help="frozen strong-control mode used for the quality/cost floor")
    parser.add_argument("--candidates", nargs="+", default=DEFAULT_CANDIDATES,
                        choices=CANDIDATES)
    parser.add_argument("--output", type=Path, default=root /
                        "out/quality-cost-floor-screen-20261203.json")
    args = parser.parse_args()
    receipt = json.loads(args.input.read_text(encoding="utf-8"))
    if receipt.get("adapter", {}).get("device") != "Intel(R) Iris(R) Xe Graphics" \
            or receipt.get("adapter", {}).get("backend_type") != "D3D12":
        raise ValueError("expected the frozen Iris Xe/D3D12 development capture")

    rows = {candidate: [] for candidate in args.candidates}
    for layout, scene in receipt["scenes"].items():
        for view_index, view in enumerate(scene["views"]):
            if args.baseline not in view["modes"]:
                raise ValueError(f"missing baseline {layout}/{view_index}/{args.baseline}")
            baseline = summarize(view["modes"][args.baseline])
            for candidate in args.candidates:
                if candidate not in view["modes"]:
                    raise ValueError(f"missing mode {layout}/{view_index}/{candidate}")
                mode = summarize(view["modes"][candidate])
                delta = {
                    "psnr_db": mode["psnr_db"] - baseline["psnr_db"],
                    "ssim": mode["ssim"] - baseline["ssim"],
                    "flip": mode["flip"] - baseline["flip"],
                    "silhouette": mode["silhouette"] - baseline["silhouette"],
                }
                cost_ratio = mode["p50_ms"] / baseline["p50_ms"]
                quality_pass = (
                    delta["psnr_db"] >= QUALITY_FLOOR["psnr_db_delta_min"]
                    and delta["ssim"] >= QUALITY_FLOOR["ssim_delta_min"]
                    and delta["flip"] <= QUALITY_FLOOR["flip_delta_max"]
                    and delta["silhouette"] <= QUALITY_FLOOR["silhouette_delta_max"])
                cost_pass = cost_ratio <= 1.0 - COST_REDUCTION_MIN
                rows[candidate].append({
                    "layout": layout, "view": view_index,
                    "candidate_p50_ms": mode["p50_ms"],
                    "baseline_p50_ms": baseline["p50_ms"],
                    "cost_ratio": cost_ratio, "quality_delta": delta,
                    "quality_pass": quality_pass, "cost_pass": cost_pass,
                    "pass": quality_pass and cost_pass,
                })

    candidates = []
    for candidate, candidate_rows in rows.items():
        passing = [row for row in candidate_rows if row["pass"]]
        quality_rows = [row for row in candidate_rows if row["quality_pass"]]
        per_layout = {}
        for layout in sorted({row["layout"] for row in candidate_rows}):
            layout_rows = [row for row in passing if row["layout"] == layout]
            per_layout[layout] = {"passing_views": len(layout_rows),
                                  "required_views": 2,
                                  "passes_layout_rule": len(layout_rows) >= 2}
        layout_gate = sum(item["passes_layout_rule"] for item in per_layout.values()) >= 2
        if candidate in CONTROL_ONLY:
            disposition = "control_only_not_a_new_method"
        else:
            disposition = "advance_to_heldout" if layout_gate else "close_current_variant"
        candidates.append({
            "candidate": candidate,
            "views": len(candidate_rows),
            "quality_floor_views": len(quality_rows),
            "cost_floor_views": sum(row["cost_pass"] for row in candidate_rows),
            "paired_pass_views": len(passing),
            "median_cost_ratio": median(row["cost_ratio"] for row in candidate_rows),
            "median_quality_delta": {
                key: median(row["quality_delta"][key] for row in candidate_rows)
                for key in ("psnr_db", "ssim", "flip", "silhouette")},
            "per_layout": per_layout,
            "passes_development_gate": layout_gate,
            "disposition": disposition,
            "rows": candidate_rows,
        })

    report = {
        "status": "quality_cost_floor_screen",
        "input_sha256": sha256(args.input),
        "hardware": receipt["adapter"],
        "quality_floor": QUALITY_FLOOR,
        "cost_reduction_min_fraction": COST_REDUCTION_MIN,
        "baseline": args.baseline,
        "candidates": candidates,
        "limitations": [
            "reuses a development capture and overlapping views",
            "GPU timestamp is an offscreen pass, not complete frame time",
            "Iris Xe/D3D12 desktop evidence only; no phone or power result",
            "the screen evaluates existing controls, not a new selection method",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"],
                      "candidates": [{"name": row["candidate"],
                                      "paired_pass_views": row["paired_pass_views"],
                                      "median_cost_ratio": row["median_cost_ratio"],
                                      "disposition": row["disposition"]}
                                     for row in candidates]}, indent=2))


if __name__ == "__main__":
    main()

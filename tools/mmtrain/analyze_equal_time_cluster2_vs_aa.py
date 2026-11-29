"""Analyze the frozen local equal-GPU-time cluster2 versus AA capture."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/EQUAL_GPU_TIME_CLUSTER2_VS_AA_PROSPECTIVE_20261128.md"
EXPECTED_PROTOCOL_SHA256 = "123b6bd49ac9e627ab3a41475cb433c0e3139006f69778d07cfb9e9983e44680"
EXPECTED_RECEIPT_SHA256 = "b05498c5c6eac873d0df94d2f749e5cae1051e65b54c7c82cd266ae7c4c87adf"
SOURCE_MODES = ("source-native", "source-msaa4", "source-smaa",
                "source-linear", "source-cubic")
TIME_TOLERANCE = 1.05
PASS_MARGINS = {"psnr_db": -0.10, "ssim": -0.001, "flip": -0.0001}
SCENES = ("display-wall", "layered-aisles", "mixed-scale")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def summarize(mode):
    times = np.asarray(mode["gpu_ms"], dtype=np.float64)
    if times.shape != (72,) or not np.isfinite(times).all() or np.any(times <= 0):
        raise ValueError("Each mode/view must have exactly 72 positive GPU timestamps")
    quality = {key: float(mode["quality"][key]) for key in ("psnr_db", "ssim", "flip")}
    if not all(math.isfinite(value) for value in quality.values()):
        raise ValueError("Non-finite image metric")
    return {"p50_ms": float(np.median(times)),
            "p95_ms": float(np.percentile(times, 95)),
            "quality": quality}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT /
                        "out/equal-gpu-reconstructed-20261128/time-screen-retry1-result.json")
    parser.add_argument("--output", type=Path, default=ROOT /
                        "out/equal-gpu-reconstructed-20261128/time-screen-analysis.json")
    args = parser.parse_args()
    protocol_hash = digest(PROTOCOL)
    if protocol_hash != EXPECTED_PROTOCOL_SHA256:
        raise ValueError(f"Protocol hash changed: {protocol_hash}")
    receipt_hash = digest(args.input)
    if receipt_hash != EXPECTED_RECEIPT_SHA256:
        raise ValueError(f"Capture receipt hash changed: {receipt_hash}")
    receipt = json.loads(args.input.read_text(encoding="utf-8"))
    if receipt["adapter"].get("device") != "Intel(R) Iris(R) Xe Graphics" or \
            receipt["adapter"].get("backend_type") != "D3D12":
        raise ValueError("Capture is not from the pinned local Iris Xe/D3D12 adapter")
    if tuple(receipt["scenes"]) != SCENES:
        raise ValueError("Scene order or set differs from the frozen protocol")
    if receipt["frames_per_batch"] != 24 or receipt["batches"] != 3:
        raise ValueError("Frame batch contract differs from the frozen protocol")
    expected_assets = set(receipt["candidate_eligibility"]["time_screen_candidates"])
    if len(expected_assets) != 9 or expected_assets != set(
            receipt["candidate_eligibility"]["selected_assets"]):
        raise ValueError("Frozen candidate cohort changed")

    rows = []
    descriptive_msaa = []
    per_scene = {}
    for scene in SCENES:
        scene_rows = []
        data = receipt["scenes"][scene]
        if len(data["views"]) != 3 or len(data["asset_order"]) < 5:
            raise ValueError(f"Scene contract failed for {scene}")
        for view_index, view in enumerate(data["views"]):
            geometry = summarize(view["modes"]["cluster2-msaa4"])
            source_stats = {name: summarize(view["modes"][name]) for name in SOURCE_MODES}
            matched = []
            for source_name, source in source_stats.items():
                ratio = geometry["p50_ms"] / source["p50_ms"]
                if 1.0 / TIME_TOLERANCE <= ratio <= TIME_TOLERANCE:
                    deltas = {key: geometry["quality"][key] - source["quality"][key]
                              for key in ("psnr_db", "ssim", "flip")}
                    passing = (deltas["psnr_db"] >= PASS_MARGINS["psnr_db"]
                               and deltas["ssim"] >= PASS_MARGINS["ssim"]
                               and deltas["flip"] <= PASS_MARGINS["flip"])
                    row = {"scene": scene, "view_index": view_index,
                           "geometry_mode": "cluster2-msaa4",
                           "source_mode": source_name,
                           "geometry_p50_ms": geometry["p50_ms"],
                           "source_p50_ms": source["p50_ms"],
                           "time_ratio": ratio,
                           "geometry_p95_ms": geometry["p95_ms"],
                           "source_p95_ms": source["p95_ms"],
                           "delta_psnr_db": deltas["psnr_db"],
                           "delta_ssim": deltas["ssim"],
                           "delta_flip": deltas["flip"],
                           "all_metric_pass": passing}
                    matched.append(row)
                    rows.append(row)
                    scene_rows.append(row)
            msaa = source_stats["source-msaa4"]
            descriptive_msaa.append({
                "scene": scene, "view_index": view_index,
                "cluster2_p50_ms": geometry["p50_ms"],
                "source_msaa4_p50_ms": msaa["p50_ms"],
                "time_ratio": geometry["p50_ms"] / msaa["p50_ms"],
                "delta_psnr_db": geometry["quality"]["psnr_db"] - msaa["quality"]["psnr_db"],
                "delta_ssim": geometry["quality"]["ssim"] - msaa["quality"]["ssim"],
                "delta_flip": geometry["quality"]["flip"] - msaa["quality"]["flip"],
                "silhouette_xor_fraction": view["modes"]["cluster2-msaa4"][
                    "silhouette_xor_fraction"],
            })
        per_scene[scene] = {
            "matched_view_count": len(scene_rows),
            "all_metric_pass_count": sum(row["all_metric_pass"] for row in scene_rows),
            "median_delta_flip_if_matched": (
                float(np.median([row["delta_flip"] for row in scene_rows]))
                if scene_rows else None),
        }

    advance_scenes = sum(
        value["matched_view_count"] >= 2 and value["all_metric_pass_count"] >= 2
        for value in per_scene.values())
    flip_regression = any(
        value["matched_view_count"] >= 2 and value["median_delta_flip_if_matched"] > 0.0001
        for value in per_scene.values())
    if not rows:
        decision = "budget_mismatch_no_quality_decision"
    elif advance_scenes >= 2 and not flip_regression:
        decision = "advance_to_asset_heldout_screen"
    else:
        decision = "close_this_fixed_cluster2_equal_time_configuration"

    output = {
        "status": "prospective_equal_gpu_time_capture_analyzed",
        "decision": decision,
        "protocol_sha256": protocol_hash,
        "capture_receipt_sha256": receipt_hash,
        "capture_script_sha256": receipt["scripts"]["tools\\mmtrain\\bench_equal_budget_reconstructed_inputs.py"],
        "hardware": receipt["adapter"],
        "time_tolerance": TIME_TOLERANCE,
        "pass_margins": PASS_MARGINS,
        "candidate_assets": sorted(expected_assets),
        "within_budget_pair_count": len(rows),
        "all_metric_pass_count": sum(row["all_metric_pass"] for row in rows),
        "scenes_meeting_two_of_three_view_rule": advance_scenes,
        "per_scene": per_scene,
        "matched_pairs": rows,
        "descriptive_unmatched_cluster2_vs_source_msaa4": descriptive_msaa,
        "limitations": [
            "If no pairs fall within the frozen time band, the result cannot rank quality at equal cost.",
            "The source MSAA comparison outside that band is descriptive and is not counted as an equal-time result.",
            "The cohort is reused development data with overlapping assets across scenes; views are not independent samples.",
            "This measures offscreen D3D12 GPU pass time, not complete frame time, mobile hardware, or user preference.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps({"status": output["status"], "decision": decision,
                      "time_matched_pairs": len(rows),
                      "all_metric_passes": output["all_metric_pass_count"],
                      "descriptive_cluster2_vs_source_msaa4_p50_ratio": float(np.median(
                          [row["time_ratio"] for row in descriptive_msaa]))},
                     separators=(",", ":")))


if __name__ == "__main__":
    main()

"""Score the frozen prospective geometry/AA capture without pooling views as assets."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_AA_PROSPECTIVE_20261213_PROTOCOL.md"
RUNNER = ROOT / "tools/mmtrain/bench_equal_budget_reconstructed_inputs.py"
PREFLIGHT = ROOT / "out/equal-gpu-prospective-20261213/preflight.json"
SOURCE_MODES = (
    "source-native", "source-msaa4", "source-smaa", "source-linear", "source-cubic",
)
GEOMETRY_MODES = ("qem-msaa4", "meshopt-msaa4", "cluster1-msaa4", "cluster2-msaa4")
PRIMARY = "cluster2-msaa4"
TIME_TOLERANCE = 1.05
MARGINS = {
    "psnr_db": -0.10,
    "ssim": -0.001,
    "flip": -0.0001,
    "silhouette_xor_fraction": 0.0001,
}
EXPECTED_ASSETS = [
    "Avocado", "BarramundiFish", "GlassVaseFlowers", "IridescenceLamp",
    "Lantern", "SheenChair", "SheenCloth", "ToyCar", "WaterBottle",
]
EXPECTED_SCENES = ("display-wall", "layered-aisles", "mixed-scale", "mixed-scale-alt")
LAYOUT_MAJORITY = 2


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def summarize(mode):
    timings = np.asarray(mode["gpu_ms"], dtype=np.float64)
    if timings.shape != (72,) or not np.isfinite(timings).all() or np.any(timings <= 0):
        raise ValueError("Each arm/view must contain 72 positive finite GPU timestamps")
    batch_medians = [float(np.median(timings[i:i + 24])) for i in range(0, 72, 24)]
    median = float(np.median(timings))
    spread = (max(batch_medians) - min(batch_medians)) / float(np.median(batch_medians))
    quality = mode["quality"]
    values = {key: float(quality[key]) for key in ("psnr_db", "ssim", "flip")}
    values["silhouette_xor_fraction"] = float(mode["silhouette_xor_fraction"])
    if not all(math.isfinite(value) for value in values.values()):
        raise ValueError("Non-finite quality measurement")
    return {
        "gpu_p50_ms": median,
        "gpu_p95_ms": float(np.percentile(timings, 95)),
        "batch_p50_ms": batch_medians,
        "batch_median_spread_fraction": spread,
        "quality": values,
    }


def is_win(candidate, control):
    delta = {key: candidate["quality"][key] - control["quality"][key]
             for key in MARGINS}
    passed = (
        delta["psnr_db"] >= MARGINS["psnr_db"]
        and delta["ssim"] >= MARGINS["ssim"]
        and delta["flip"] <= MARGINS["flip"]
        and delta["silhouette_xor_fraction"] <= MARGINS["silhouette_xor_fraction"]
    )
    return delta, passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path,
                        default=ROOT / "out/equal-gpu-prospective-20261213/result.json")
    parser.add_argument("--preflight", type=Path,
                        default=ROOT / "out/equal-gpu-prospective-20261213/preflight.json")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "out/equal-gpu-prospective-20261213/score.json")
    args = parser.parse_args()

    protocol_hash = sha256(PROTOCOL)
    preflight = json.loads(args.preflight.read_text(encoding="utf-8"))
    receipt = json.loads(args.input.read_text(encoding="utf-8"))
    if preflight["time_screen_candidate_assets"] != EXPECTED_ASSETS:
        raise ValueError("The pre-score asset eligibility list differs from the frozen list")
    if receipt["candidate_eligibility"]["selected_assets"] != EXPECTED_ASSETS:
        raise ValueError("The capture asset list differs from the frozen list")
    if receipt["screen_kind"] != "equal_gpu_time":
        raise ValueError("Expected the equal-GPU-time capture")
    adapter = receipt["adapter"]
    if (adapter.get("device") != "Intel(R) Iris(R) Xe Graphics"
            or adapter.get("backend_type") != "D3D12"):
        raise ValueError("Capture is not from the pinned Iris Xe/D3D12 adapter")
    if receipt["frames_per_batch"] != 24 or receipt["batches"] != 3:
        raise ValueError("Capture batch shape differs from the frozen protocol")
    if tuple(receipt["scenes"]) != EXPECTED_SCENES:
        raise ValueError("Layout set differs from the frozen protocol")

    pair_rows = []
    per_view = []
    for scene in EXPECTED_SCENES:
        scene_data = receipt["scenes"][scene]
        if len(scene_data["views"]) != 3:
            raise ValueError(f"Expected three views for {scene}")
        if not set(scene_data["asset_order"]).issubset(EXPECTED_ASSETS):
            raise ValueError(f"Unexpected asset in layout {scene}")
        for view_index, view in enumerate(scene_data["views"]):
            summaries = {name: summarize(mode) for name, mode in view["modes"].items()}
            candidate = summaries[PRIMARY]
            matched = []
            for source_name in SOURCE_MODES:
                control = summaries[source_name]
                ratio = candidate["gpu_p50_ms"] / control["gpu_p50_ms"]
                if 1 / TIME_TOLERANCE <= ratio <= TIME_TOLERANCE:
                    delta, win = is_win(candidate, control)
                    row = {
                        "scene": scene,
                        "view_index": view_index,
                        "geometry_mode": PRIMARY,
                        "source_mode": source_name,
                        "gpu_time_ratio_candidate_over_source": ratio,
                        "candidate_gpu_p50_ms": candidate["gpu_p50_ms"],
                        "candidate_gpu_p95_ms": candidate["gpu_p95_ms"],
                        "source_gpu_p50_ms": control["gpu_p50_ms"],
                        "source_gpu_p95_ms": control["gpu_p95_ms"],
                        "delta": delta,
                        "all_metric_win": win,
                    }
                    pair_rows.append(row)
                    matched.append((source_name, control, row))
            if not matched:
                per_view.append({"scene": scene, "view_index": view_index,
                                 "matched": False, "all_metric_win": False,
                                 "candidate_gpu_p50_ms": candidate["gpu_p50_ms"],
                                 "candidate_batch_spread": candidate["batch_median_spread_fraction"]})
                continue
            source_name, source, row = min(
                matched,
                key=lambda item: (item[1]["quality"]["flip"],
                                  -item[1]["quality"]["psnr_db"],
                                  -item[1]["quality"]["ssim"]),
            )
            per_view.append({
                "scene": scene,
                "view_index": view_index,
                "matched": True,
                "best_matched_source_mode": source_name,
                "gpu_time_ratio_candidate_over_source": row["gpu_time_ratio_candidate_over_source"],
                "all_metric_win": row["all_metric_win"],
                "delta": row["delta"],
                "candidate_gpu_p50_ms": candidate["gpu_p50_ms"],
                "source_gpu_p50_ms": source["gpu_p50_ms"],
                "candidate_batch_spread": candidate["batch_median_spread_fraction"],
                "source_batch_spread": source["batch_median_spread_fraction"],
            })

    matched_views = [row for row in per_view if row["matched"]]
    wins = sum(row["all_metric_win"] for row in matched_views)
    layout_results = {}
    for scene in EXPECTED_SCENES:
        rows = [row for row in per_view if row["scene"] == scene]
        matched = [row for row in rows if row["matched"]]
        stable = [row for row in matched
                  if row["candidate_batch_spread"] <= 0.05
                  and row["source_batch_spread"] <= 0.05]
        layout_results[scene] = {
            "matched_views": len(matched),
            "wins": sum(row["all_metric_win"] for row in matched),
            "majority_pass": len(matched) >= 2 and sum(row["all_metric_win"] for row in matched) >= 2,
            "stable_matched_views": len(stable),
            "timing_stable_majority": len(stable) >= 2,
        }
    layouts_pass = sum(row["majority_pass"] for row in layout_results.values())
    layouts_stable = sum(row["timing_stable_majority"] for row in layout_results.values())
    pass_rate = wins / len(matched_views) if matched_views else 0.0
    decision = "advance_to_one_frozen_budget_allocator_prototype" if (
        matched_views and pass_rate >= 0.75 and layouts_pass >= 3 and layouts_stable >= 3
    ) else "close_cluster2_msaa4_equal_gpu_time_configuration"

    output = {
        "status": "prospective_desktop_development_screen_scored",
        "decision": decision,
        "protocol_sha256": protocol_hash,
        "preflight_sha256": sha256(args.preflight),
        "capture_sha256": sha256(args.input),
        "capture_runner_sha256": sha256(RUNNER),
        "adapter": adapter,
        "quality_margins": MARGINS,
        "time_match_ratio": [1 / TIME_TOLERANCE, TIME_TOLERANCE],
        "matched_pair_count_all_source_modes": len(pair_rows),
        "matched_view_count_best_source_control": len(matched_views),
        "all_metric_wins_best_source_control": wins,
        "pass_rate_best_source_control": pass_rate,
        "layouts_passing_quality_majority": layouts_pass,
        "layouts_passing_timing_stability_majority": layouts_stable,
        "layout_results": layout_results,
        "best_control_per_view": per_view,
        "all_matched_source_pairs": pair_rows,
        "limits": [
            "Reused development assets and overlapping synthetic layouts, not independent asset samples.",
            "Whole-layout flat-grayscale captures do not support per-asset image-quality attribution.",
            "GPU pass times exclude CPU selection, submission, presentation, power, and complete frame cost.",
            "The preflight permits boundary-edge count preservation rather than exact boundary-edge identity; no crack-free guarantee is established.",
            "This is a geometry/AA baseline screen, not a novel algorithm or a mobile result.",
            "LPIPS, temporal metrics, and human preference were not measured.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps({
        "status": output["status"],
        "decision": decision,
        "matched_pairs": len(pair_rows),
        "matched_views": len(matched_views),
        "wins": wins,
        "layouts_passing_quality": layouts_pass,
        "layouts_passing_timing_stability": layouts_stable,
    }, separators=(",", ":")))


if __name__ == "__main__":
    main()

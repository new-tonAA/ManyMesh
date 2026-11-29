"""Analyze a frozen post-hoc equal-GPU-time geometry/reconstruction screen."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/EQUAL_GPU_BUDGET_GEOMETRY_VS_AA_20261127_PROTOCOL.md"
EXPECTED_PROTOCOL_SHA256 = "dce22c76fb82b7c7ef5e41dee0d501be403b163689add88da9a695df3eb7f310"
EXPECTED_RECEIPT_SHA256 = "db50bc1dfc445521befd6ab8f856a1f2ef697afd89d7921c72ee2f116f14a07b"
SOURCE_MODES = (
    "source-native", "source-msaa4", "source-smaa", "source-linear", "source-cubic",
)
GEOMETRY_MODES = {
    "exact": ("exact-match-qem-msaa4", "exact-cluster2-msaa4"),
    "near": ("near-match-qem-msaa4", "near-cluster2-msaa4",
             "near-smooth-cluster-msaa4"),
    "edge": ("edge-match-qem-msaa4", "edge-cluster2-msaa4"),
}
TIME_TOLERANCE = 1.05
PASS_MARGINS = {"psnr_db": -0.10, "ssim": -0.001, "flip": -0.0001}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def summarize_mode(mode):
    timings = np.asarray(mode["gpu_ms"], dtype=np.float64)
    if timings.shape != (72,) or not np.isfinite(timings).all() or np.any(timings <= 0):
        raise ValueError("Expected exactly 72 positive finite GPU timestamps per arm/view")
    quality = mode["quality"]
    if set(("psnr_db", "ssim", "flip")) - quality.keys():
        raise ValueError("Missing required image-quality metric")
    values = {key: float(quality[key]) for key in ("psnr_db", "ssim", "flip")}
    if not all(math.isfinite(value) for value in values.values()):
        raise ValueError("Non-finite quality measurement")
    return {
        "gpu_p50_ms": float(np.median(timings)),
        "gpu_p95_ms": float(np.percentile(timings, 95)),
        "quality": values,
    }


def make_pair(scene, view_index, cohort, eligible_assets, geometry_name,
              source_name, geometry, source):
    ratio = geometry["gpu_p50_ms"] / source["gpu_p50_ms"]
    if not 1.0 / TIME_TOLERANCE <= ratio <= TIME_TOLERANCE:
        return None
    deltas = {metric: geometry["quality"][metric] - source["quality"][metric]
              for metric in ("psnr_db", "ssim", "flip")}
    return {
        "scene": scene,
        "view_index": view_index,
        "eligibility_cohort": cohort,
        "eligible_asset_count": len(eligible_assets),
        "eligible_assets": eligible_assets,
        "geometry_mode": geometry_name,
        "source_mode": source_name,
        "geometry_gpu_p50_ms": geometry["gpu_p50_ms"],
        "source_gpu_p50_ms": source["gpu_p50_ms"],
        "geometry_gpu_p95_ms": geometry["gpu_p95_ms"],
        "source_gpu_p95_ms": source["gpu_p95_ms"],
        "gpu_time_ratio_geometry_over_source": ratio,
        "delta_psnr_db": deltas["psnr_db"],
        "delta_ssim": deltas["ssim"],
        "delta_flip": deltas["flip"],
        "all_metric_win": (
            deltas["psnr_db"] >= PASS_MARGINS["psnr_db"]
            and deltas["ssim"] >= PASS_MARGINS["ssim"]
            and deltas["flip"] <= PASS_MARGINS["flip"]
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "out/mixed-scene/face-budgets-720p.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    if sha256(PROTOCOL) != EXPECTED_PROTOCOL_SHA256:
        raise ValueError("Frozen protocol hash changed")
    receipt_sha = sha256(args.input)
    if receipt_sha != EXPECTED_RECEIPT_SHA256:
        raise ValueError(f"Input receipt SHA mismatch: {receipt_sha}")
    receipt = json.loads(args.input.read_text(encoding="utf-8"))
    if receipt.get("frames_per_batch") != 24 or receipt.get("batches") != 3:
        raise ValueError("Input batch structure differs from the frozen protocol")
    if receipt["adapter"].get("device") != "Intel(R) Iris(R) Xe Graphics" or \
            receipt["adapter"].get("backend_type") != "D3D12":
        raise ValueError("Input is not the pinned Iris Xe/D3D12 hardware capture")

    pairs = []
    all_summary = []
    expected_scenes = ("display-wall", "layered-aisles", "mixed-scale")
    if set(receipt["scenes"]) != set(expected_scenes):
        raise ValueError("Scene set differs from the frozen three-scene cohort")
    for scene, scene_data in receipt["scenes"].items():
        if len(scene_data["views"]) != 3:
            raise ValueError(f"Expected three frozen views for {scene}")
        cohorts = scene_data["cohort_assets"]
        for cohort, candidate_modes in GEOMETRY_MODES.items():
            eligible_assets = sorted(cohorts[cohort])
            if not eligible_assets:
                continue
            for view_index, view in enumerate(scene_data["views"]):
                source_stats = {name: summarize_mode(view["modes"][name])
                                for name in SOURCE_MODES}
                geometry_stats = {name: summarize_mode(view["modes"][name])
                                  for name in candidate_modes}
                for geometry_name, geometry in geometry_stats.items():
                    for source_name, source in source_stats.items():
                        pair = make_pair(scene, view_index, cohort, eligible_assets,
                                         geometry_name, source_name, geometry, source)
                        if pair is not None:
                            pairs.append(pair)

                # Keep the entire eligible equal-time pair set above. For the
                # decision rule, use the best source-only control per view for
                # each candidate mode, selected by lower FLIP, then higher
                # PSNR, then higher SSIM among time-matched controls.
                for geometry_name, geometry in geometry_stats.items():
                    matched = []
                    for source_name, source in source_stats.items():
                        pair = make_pair(scene, view_index, cohort, eligible_assets,
                                         geometry_name, source_name, geometry, source)
                        if pair is not None:
                            matched.append((source_name, source, pair))
                    if matched:
                        source_name, _, best_pair = min(
                            matched, key=lambda row: (
                                row[1]["quality"]["flip"],
                                -row[1]["quality"]["psnr_db"],
                                -row[1]["quality"]["ssim"],
                            ))
                        all_summary.append({
                            "scene": scene,
                            "view_index": view_index,
                            "eligibility_cohort": cohort,
                            "eligible_asset_count": len(eligible_assets),
                            "geometry_mode": geometry_name,
                            "best_matched_source_mode": source_name,
                            "gpu_time_ratio_geometry_over_source": best_pair[
                                "gpu_time_ratio_geometry_over_source"],
                            "delta_psnr_db": best_pair["delta_psnr_db"],
                            "delta_ssim": best_pair["delta_ssim"],
                            "delta_flip": best_pair["delta_flip"],
                            "all_metric_win": best_pair["all_metric_win"],
                        })

    decisions = []
    for cohort, modes in GEOMETRY_MODES.items():
        for geometry_name in modes:
            rows = [row for row in all_summary if row["eligibility_cohort"] == cohort
                    and row["geometry_mode"] == geometry_name]
            per_scene = {}
            for scene in expected_scenes:
                scene_rows = [row for row in rows if row["scene"] == scene]
                if scene_rows:
                    per_scene[scene] = {
                        "matched_views": len(scene_rows),
                        "all_metric_wins": sum(row["all_metric_win"] for row in scene_rows),
                        "median_delta_flip": float(np.median(
                            [row["delta_flip"] for row in scene_rows])),
                    }
            advancing_scenes = sum(
                data["matched_views"] >= 2 and data["all_metric_wins"] >= 2
                for data in per_scene.values()
            )
            inconsistent_flip_regression = any(
                data["matched_views"] >= 2 and data["median_delta_flip"] > 0.0001
                for data in per_scene.values()
            )
            decisions.append({
                "eligibility_cohort": cohort,
                "geometry_mode": geometry_name,
                "matched_scene_view_count": len(rows),
                "per_scene": per_scene,
                "scenes_meeting_two_of_three_view_win_rule": advancing_scenes,
                "inconsistent_flip_regression": inconsistent_flip_regression,
                "advance_to_fresh_prospective_capture": (
                    advancing_scenes >= 2 and not inconsistent_flip_regression
                ),
            })

    decision = "prospective_desktop_follow_up" if any(
        row["advance_to_fresh_prospective_capture"] for row in decisions
    ) else "close_tested_equal_gpu_time_desktop_configuration"
    output = {
        "status": "posthoc_equal_gpu_time_screen_scored",
        "decision": decision,
        "protocol_sha256": sha256(PROTOCOL),
        "input_receipt_sha256": receipt_sha,
        "analysis_script_sha256": sha256(Path(__file__)),
        "hardware": receipt["adapter"],
        "frames_per_batch": receipt["frames_per_batch"],
        "batches": receipt["batches"],
        "views_are_not_independent_assets": True,
        "pair_count_within_five_percent_gpu_p50": len(pairs),
        "all_metric_wins_vs_every_matched_source_arm": sum(p["all_metric_win"] for p in pairs),
        "all_metric_wins_vs_best_matched_source_arm": sum(p["all_metric_win"] for p in all_summary),
        "pairs": pairs,
        "best_source_decision_rows": all_summary,
        "configuration_decisions": decisions,
        "limitations": [
            "post-hoc reanalysis of an existing development capture",
            "three overlapping scene layouts, not independent asset samples",
            "flat grayscale offscreen D3D12 GPU timing only",
            "CPU costs, presentation, mobile hardware, and user preference not measured",
            "historical capture and source driver version pinned by receipt, not rerun",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps({"status": output["status"], "decision": decision,
                      "eligible_equal_time_pairs": len(pairs),
                      "wins_vs_best_source": output["all_metric_wins_vs_best_matched_source_arm"]},
                     separators=(",", ":")))


if __name__ == "__main__":
    main()

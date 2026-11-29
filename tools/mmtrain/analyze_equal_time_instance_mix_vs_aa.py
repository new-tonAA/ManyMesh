"""Analyze the frozen per-instance LOD mix versus source-AA capture."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/EQUAL_GPU_TIME_INSTANCE_MIX_VS_AA_PROSPECTIVE_20261128.md"
EXPECTED_PROTOCOL_SHA256 = "53bfeacec3b1aab131d78d6c2ccda09a03c4a8ef2b3621a5a096a67107663002"
EXPECTED_CAPTURE_SHA256 = "4a1ba34dce4a3a54cb9a730e64770f00c2feda3bdb4d7a397057e65cd2a4aba1"
EXPECTED_COMPACT_RECEIPT_SHA256 = "5dba9ac7f5ec918c2dd0fd94db79a7982d1a984c22e49bb99e3666eedc7a4fbb"
SOURCE_MODES = ("source-native", "source-msaa4", "source-smaa",
                "source-linear", "source-cubic")
CANDIDATES = ("mix10-msaa4", "mix20-msaa4", "mix30-msaa4")
SCENES = ("display-wall", "layered-aisles", "mixed-scale")
TIME_TOLERANCE = 1.05
PASS_MARGINS = {"psnr_db": -0.10, "ssim": -0.001, "flip": -0.0001}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def summarize(mode):
    times = np.asarray(mode["gpu_ms"], dtype=np.float64)
    if times.shape != (72,) or not np.isfinite(times).all() or np.any(times <= 0):
        raise ValueError("Each scene/view/mode needs 72 positive timestamp samples")
    quality = {key: float(mode["quality"][key])
               for key in ("psnr_db", "ssim", "flip")}
    if not all(math.isfinite(value) for value in quality.values()):
        raise ValueError("Non-finite image metric")
    return {"p50_ms": float(np.median(times)),
            "p95_ms": float(np.percentile(times, 95)),
            "quality": quality}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT /
                        "tools/mmtrain/equal_gpu_time_instance_mix_capture_20261128.json")
    parser.add_argument("--output", type=Path, default=ROOT /
                        "tools/mmtrain/equal_gpu_time_instance_mix_analysis_20261128.json")
    args = parser.parse_args()

    protocol_hash = sha256(PROTOCOL)
    if protocol_hash != EXPECTED_PROTOCOL_SHA256:
        raise ValueError(f"Frozen protocol hash changed: {protocol_hash}")
    receipt = json.loads(args.input.read_text(encoding="utf-8"))
    if "source_raw_capture_sha256" in receipt:
        if receipt["source_raw_capture_sha256"] != EXPECTED_CAPTURE_SHA256:
            raise ValueError("Compact receipt points to an unexpected raw capture")
        capture_hash = receipt["source_raw_capture_sha256"]
        input_hash = sha256(args.input)
        if input_hash != EXPECTED_COMPACT_RECEIPT_SHA256:
            raise ValueError(f"Compact capture receipt changed: {input_hash}")
    else:
        capture_hash = sha256(args.input)
        input_hash = capture_hash
        if capture_hash != EXPECTED_CAPTURE_SHA256:
            raise ValueError(f"Capture hash changed: {capture_hash}")
    if receipt["adapter"].get("device") != "Intel(R) Iris(R) Xe Graphics" or \
            receipt["adapter"].get("backend_type") != "D3D12":
        raise ValueError("Capture is not from the pinned local Iris Xe/D3D12 adapter")
    if tuple(receipt["scenes"]) != SCENES:
        raise ValueError("Scene set differs from the frozen protocol")
    if receipt["frames_per_batch"] != 24 or receipt["batches"] != 3:
        raise ValueError("Expected three batches of 24 frames")
    cohort = set(receipt["candidate_eligibility"]["instance_mix_candidates"])
    if len(cohort) != 9 or cohort != set(receipt["candidate_eligibility"]["selected_assets"]):
        raise ValueError("Frozen 9-asset cohort changed")

    pairs = {candidate: [] for candidate in CANDIDATES}
    best_rows = {candidate: [] for candidate in CANDIDATES}
    per_scene = {candidate: {} for candidate in CANDIDATES}
    candidate_time = {candidate: [] for candidate in CANDIDATES}
    for scene in SCENES:
        scene_data = receipt["scenes"][scene]
        if len(scene_data["views"]) != 3 or len(scene_data["asset_order"]) < 5:
            raise ValueError(f"Frozen scene contract failed for {scene}")
        if set(scene_data["asset_order"]) - cohort:
            raise ValueError(f"Unexpected asset in {scene}")
        scene_mix = {}
        for candidate in CANDIDATES:
            entry = scene_data["lod_mix_selection"][candidate[:-6]]
            scene_mix[candidate] = entry
            if not (entry["actual_face_reduction"] >= entry["target_face_reduction"]):
                raise ValueError(f"Budget selection missed its target in {scene}/{candidate}")

        for view_index, view in enumerate(scene_data["views"]):
            sources = {name: summarize(view["modes"][name]) for name in SOURCE_MODES}
            for candidate in CANDIDATES:
                geometry = summarize(view["modes"][candidate])
                candidate_time[candidate].append(geometry["p50_ms"])
                eligible = []
                for source_name, source in sources.items():
                    ratio = geometry["p50_ms"] / source["p50_ms"]
                    if 1.0 / TIME_TOLERANCE <= ratio <= TIME_TOLERANCE:
                        delta = {metric: geometry["quality"][metric] - source["quality"][metric]
                                 for metric in ("psnr_db", "ssim", "flip")}
                        passed = (delta["psnr_db"] >= PASS_MARGINS["psnr_db"]
                                  and delta["ssim"] >= PASS_MARGINS["ssim"]
                                  and delta["flip"] <= PASS_MARGINS["flip"])
                        row = {"scene": scene, "view_index": view_index,
                               "candidate": candidate, "source_mode": source_name,
                               "candidate_p50_ms": geometry["p50_ms"],
                               "source_p50_ms": source["p50_ms"],
                               "candidate_p95_ms": geometry["p95_ms"],
                               "source_p95_ms": source["p95_ms"],
                               "time_ratio": ratio,
                               "delta_psnr_db": delta["psnr_db"],
                               "delta_ssim": delta["ssim"],
                               "delta_flip": delta["flip"],
                               "all_metric_pass": passed}
                        eligible.append((source_name, source, row))
                        pairs[candidate].append(row)
                if eligible:
                    source_name, source, chosen = min(
                        eligible, key=lambda item: (item[1]["quality"]["flip"],
                                                    -item[1]["quality"]["psnr_db"],
                                                    -item[1]["quality"]["ssim"]))
                    best_rows[candidate].append(chosen)

        for candidate in CANDIDATES:
            rows = [row for row in best_rows[candidate] if row["scene"] == scene]
            per_scene[candidate][scene] = {
                "matched_views": len(rows),
                "all_metric_passes": sum(row["all_metric_pass"] for row in rows),
                "median_delta_flip": (float(np.median([row["delta_flip"] for row in rows]))
                                      if rows else None),
            }

    candidate_decisions = []
    for candidate in CANDIDATES:
        by_scene = per_scene[candidate]
        advancing_scenes = sum(
            row["matched_views"] >= 2 and row["all_metric_passes"] >= 2
            for row in by_scene.values())
        flip_regression = any(
            row["matched_views"] >= 2 and row["median_delta_flip"] > 0.0001
            for row in by_scene.values())
        matched_count = len(best_rows[candidate])
        if matched_count == 0:
            disposition = "budget_mismatch_no_quality_decision"
        elif advancing_scenes >= 2 and not flip_regression:
            disposition = "advance_to_asset_heldout_screen"
        else:
            disposition = "close_this_budget_variant"
        candidate_decisions.append({
            "candidate": candidate,
            "within_budget_pairs": len(pairs[candidate]),
            "best_source_rows": matched_count,
            "all_metric_passes_vs_best_matched_source": sum(
                row["all_metric_pass"] for row in best_rows[candidate]),
            "scenes_meeting_two_of_three_view_rule": advancing_scenes,
            "inconsistent_flip_regression": flip_regression,
            "disposition": disposition,
            "per_scene": by_scene,
            "budget_selections": {
                scene: receipt["scenes"][scene]["lod_mix_selection"][candidate[:-6]]
                for scene in SCENES},
        })

    output = {
        "status": "prospective_instance_mix_capture_analyzed",
        "protocol_sha256": protocol_hash,
        "capture_sha256": capture_hash,
        "analysis_input_sha256": input_hash,
        "capture_script_sha256": receipt["scripts"][
            "tools\\mmtrain\\bench_equal_budget_reconstructed_inputs.py"],
        "hardware": receipt["adapter"],
        "candidate_assets": sorted(cohort),
        "time_tolerance": TIME_TOLERANCE,
        "pass_margins": PASS_MARGINS,
        "candidates": candidate_decisions,
        "all_matched_pairs": pairs,
        "best_matched_source_rows": best_rows,
        "limitations": [
            "Reused development assets and overlapping scenes; views are not independent samples.",
            "Offscreen GPU pass timing excludes CPU-side selection, loading, submission, and presentation.",
            "Results are local Iris Xe/D3D12 evidence, not mobile-device or complete-frame-time evidence.",
            "Per-instance LOD mixing is a conventional control and the result is not a novelty claim.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps({"status": output["status"],
                      "capture_sha256": capture_hash,
                      "analysis_input_sha256": input_hash,
                      "candidates": [{"name": row["candidate"],
                                      "pairs": row["within_budget_pairs"],
                                      "passes": row["all_metric_passes_vs_best_matched_source"],
                                      "disposition": row["disposition"]}
                                     for row in candidate_decisions]},
                     separators=(",", ":")))


if __name__ == "__main__":
    main()

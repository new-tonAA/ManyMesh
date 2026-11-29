"""Descriptive, post-hoc direct comparison of mix10 with source 4x MSAA."""

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "tools/mmtrain/equal_gpu_time_instance_mix_capture_20261128.json"
EXPECTED_INPUT_SHA256 = "5dba9ac7f5ec918c2dd0fd94db79a7982d1a984c22e49bb99e3666eedc7a4fbb"
TIME_TOLERANCE = 1.05
PASS_MARGINS = {"psnr_db": -0.10, "ssim": -0.001, "flip": -0.0001}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def median(values):
    ordered = sorted(float(value) for value in values)
    middle = len(ordered) // 2
    return (ordered[middle] if len(ordered) % 2 else
            (ordered[middle - 1] + ordered[middle]) / 2)


def main():
    input_hash = sha256(INPUT)
    if input_hash != EXPECTED_INPUT_SHA256:
        raise ValueError(f"Compact input changed: {input_hash}")
    receipt = json.loads(INPUT.read_text(encoding="utf-8"))
    rows = []
    for scene_name, scene in receipt["scenes"].items():
        if len(scene["views"]) != 3:
            raise ValueError(f"Unexpected view count for {scene_name}")
        for view_index, view in enumerate(scene["views"]):
            mix = view["modes"]["mix10-msaa4"]
            source = view["modes"]["source-msaa4"]
            mix_p50 = median(mix["gpu_ms"])
            source_p50 = median(source["gpu_ms"])
            ratio = mix_p50 / source_p50
            delta = {key: float(mix["quality"][key] - source["quality"][key])
                     for key in ("psnr_db", "ssim", "flip")}
            psnr_ssim_pass = (delta["psnr_db"] >= PASS_MARGINS["psnr_db"] and
                              delta["ssim"] >= PASS_MARGINS["ssim"])
            rows.append({
                "scene": scene_name,
                "view_index": view_index,
                "mix_p50_ms": mix_p50,
                "source_msaa4_p50_ms": source_p50,
                "mix_over_source_time_ratio": ratio,
                "mix_gpu_time_saving_fraction": 1.0 - ratio,
                "within_frozen_5pct_time_band":
                    1.0 / TIME_TOLERANCE <= ratio <= TIME_TOLERANCE,
                "delta_psnr_db": delta["psnr_db"],
                "delta_ssim": delta["ssim"],
                "delta_flip": delta["flip"],
                "passes_frozen_all_metric_margins":
                    psnr_ssim_pass and delta["flip"] <= PASS_MARGINS["flip"],
                "psnr_ssim_pass_but_flip_improvement_margin_missed":
                    psnr_ssim_pass and delta["flip"] > PASS_MARGINS["flip"],
            })
    eligible = [row for row in rows if row["within_frozen_5pct_time_band"]]
    output = {
        "status": "posthoc_descriptive_comparator_diagnostic",
        "primary_protocol_decision_unchanged": True,
        "input_sha256": input_hash,
        "hardware": receipt["adapter"],
        "candidate": "mix10-msaa4",
        "comparator": "source-msaa4",
        "time_tolerance": TIME_TOLERANCE,
        "frozen_pass_margins": PASS_MARGINS,
        "matched_views": len(eligible),
        "matched_views_passing_all_frozen_margins": sum(
            row["passes_frozen_all_metric_margins"] for row in eligible),
        "matched_views_passing_psnr_ssim_but_missing_flip_improvement_margin": sum(
            row["psnr_ssim_pass_but_flip_improvement_margin_missed"]
            for row in eligible),
        "all_view_median_time_ratio_descriptive_only": median(
            row["mix_over_source_time_ratio"] for row in rows),
        "all_views": rows,
        "limitations": [
            "Post-hoc comparator-specific diagnostic; not a new confirmatory test.",
            "Only views within the frozen time band can inform equal-time quality.",
            "Nine views reuse the same assets and overlapping layouts; they are not independent samples.",
            "The screen uses a flat grayscale shader and offscreen GPU-pass timing.",
        ],
    }
    output_path = ROOT / "tools/mmtrain/equal_gpu_time_instance_mix_msaa_diagnostic_20261128.json"
    output_path.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps({"matched_views": output["matched_views"],
                      "matched_all_metric_passes": output[
                          "matched_views_passing_all_frozen_margins"],
                      "matched_psnr_ssim_only": output[
                          "matched_views_passing_psnr_ssim_but_missing_flip_improvement_margin"],
                      "output": str(output_path.relative_to(ROOT))},
                     separators=(",", ":")))


if __name__ == "__main__":
    main()

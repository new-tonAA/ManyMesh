"""Post-hoc time-eligibility audit of the frozen 10% mix capture."""

import hashlib
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / "tools/mmtrain/equal_gpu_time_instance_mix_capture_20261128.json"
OUTPUT = ROOT / "tools/mmtrain/equal_gpu_time_mix_vs_simplifiers_diagnostic_20261128.json"
EXPECTED_COMPACT_SHA256 = (
    "5dba9ac7f5ec918c2dd0fd94db79a7982d1a984c22e49bb99e3666eedc7a4fbb"
)
EXPECTED_RAW_SHA256 = (
    "4a1ba34dce4a3a54cb9a730e64770f00c2feda3bdb4d7a397057e65cd2a4aba1"
)
TIME_TOLERANCE = 1.05
SCENES = ("display-wall", "layered-aisles", "mixed-scale")
VIEWS_PER_SCENE = 3
METRICS = ("psnr_db", "ssim", "flip")
CONTROLS = ("qem-msaa4", "meshopt-msaa4")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mode_summary(mode):
    samples = np.asarray(mode["gpu_ms"], dtype=np.float64)
    if samples.shape != (72,) or not np.isfinite(samples).all() or np.any(samples <= 0):
        raise ValueError("Expected 72 positive GPU timestamp samples per mode")
    quality = {metric: float(mode["quality"][metric]) for metric in METRICS}
    return {"p50_ms": float(np.median(samples)), "quality": quality}


def main():
    capture_sha = sha256(CAPTURE)
    if capture_sha != EXPECTED_COMPACT_SHA256:
        raise ValueError(f"Unexpected compact capture hash: {capture_sha}")
    capture = json.loads(CAPTURE.read_text(encoding="utf-8"))
    if capture.get("source_raw_capture_sha256") != EXPECTED_RAW_SHA256:
        raise ValueError("Compact receipt does not identify the frozen raw capture")
    if capture["adapter"].get("device") != "Intel(R) Iris(R) Xe Graphics" or \
            capture["adapter"].get("backend_type") != "D3D12":
        raise ValueError("Capture is not from the pinned Iris Xe/D3D12 adapter")
    if tuple(capture["scenes"]) != SCENES:
        raise ValueError("Scene set differs from the frozen capture")

    rows = []
    summaries = {control: {"time_ratios": [], "matched_rows": []}
                 for control in CONTROLS}
    for scene in SCENES:
        views = capture["scenes"][scene]["views"]
        if len(views) != VIEWS_PER_SCENE:
            raise ValueError(f"Unexpected view count for {scene}")
        for view_index, view in enumerate(views):
            mix = mode_summary(view["modes"]["mix10-msaa4"])
            for control in CONTROLS:
                baseline = mode_summary(view["modes"][control])
                ratio = mix["p50_ms"] / baseline["p50_ms"]
                matched = 1.0 / TIME_TOLERANCE <= ratio <= TIME_TOLERANCE
                row = {
                    "scene": scene,
                    "view_index": view_index,
                    "candidate": "mix10-msaa4",
                    "control": control,
                    "candidate_p50_ms": mix["p50_ms"],
                    "control_p50_ms": baseline["p50_ms"],
                    "candidate_over_control_time": ratio,
                    "within_frozen_5pct_band": matched,
                }
                if matched:
                    row["candidate_minus_control_quality"] = {
                        metric: mix["quality"][metric] - baseline["quality"][metric]
                        for metric in METRICS
                    }
                    summaries[control]["matched_rows"].append(row)
                rows.append(row)
                summaries[control]["time_ratios"].append(ratio)

    for control, summary in summaries.items():
        ratios = np.asarray(summary.pop("time_ratios"), dtype=np.float64)
        matched_rows = summary["matched_rows"]
        summary["views"] = int(len(rows) / len(CONTROLS))
        summary["within_frozen_5pct_band"] = len(matched_rows)
        summary["median_candidate_over_control_time"] = float(np.median(ratios))
        summary["min_candidate_over_control_time"] = float(np.min(ratios))
        summary["max_candidate_over_control_time"] = float(np.max(ratios))
        summary["decision"] = (
            "descriptive_quality_pairs_available" if matched_rows
            else "budget_mismatch_quality_unavailable"
        )

    output = {
        "status": "posthoc_time_eligibility_audit",
        "capture_sha256": EXPECTED_RAW_SHA256,
        "compact_receipt_sha256": capture_sha,
        "candidate": "10% whole-instance LOD mix with 4x MSAA",
        "controls": list(CONTROLS),
        "time_tolerance": TIME_TOLERANCE,
        "hardware": capture["adapter"],
        "summaries": summaries,
        "per_view": rows,
        "limitations": [
            "Post-hoc analysis of an existing development capture; not an independent experiment.",
            "Nine scene views reuse assets and overlap; they are not independent samples.",
            "Timing is offscreen GPU-pass time and excludes CPU selection, loading, submission, and presentation.",
            "Quality is intentionally not ranked where the frozen time-matching rule fails.",
            "This does not test mobile performance, perceptual preference, or novelty.",
        ],
    }
    OUTPUT.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                      encoding="utf-8", newline="\n")
    print(json.dumps({
        "status": output["status"],
        "capture_sha256": EXPECTED_RAW_SHA256,
        "summaries": {
            name: {key: value for key, value in summary.items()
                  if key != "matched_rows"}
            for name, summary in summaries.items()
        },
        "output": str(OUTPUT.relative_to(ROOT)),
    }, separators=(",", ":")))


if __name__ == "__main__":
    main()

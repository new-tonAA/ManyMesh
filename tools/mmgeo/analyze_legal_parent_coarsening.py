#!/usr/bin/env python3
"""Apply the frozen quality/cost gate to legal parent-coarsening captures."""

import argparse
import hashlib
import json
from pathlib import Path


QUALITY_FLOOR = {
    "mean_psnr_db_delta_min": -0.10,
    "worst_psnr_db_delta_min": -0.10,
    "mean_ssim_delta_min": -0.001,
    "worst_ssim_delta_min": -0.001,
    "mean_ldr_flip_delta_max": 0.0001,
    "worst_ldr_flip_delta_max": 0.0001,
    "mean_silhouette_delta_max": 0.0001,
    "worst_silhouette_delta_max": 0.0001,
}
COST_RATIO_MAX = 0.95


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def delta(candidate, baseline):
    return {
        "mean_psnr_db": candidate["mean_psnr_db"] - baseline["mean_psnr_db"],
        "worst_psnr_db": candidate["worst_psnr_db"] - baseline["worst_psnr_db"],
        "mean_ssim": candidate["mean_ssim"] - baseline["mean_ssim"],
        "worst_ssim": candidate["worst_ssim"] - baseline["worst_ssim"],
        "mean_ldr_flip": candidate["mean_ldr_flip"] - baseline["mean_ldr_flip"],
        "worst_ldr_flip": candidate["worst_ldr_flip"] - baseline["worst_ldr_flip"],
        "mean_silhouette": (candidate["mean_silhouette_xor_fraction"] -
                            baseline["mean_silhouette_xor_fraction"]),
        "worst_silhouette": (candidate["worst_silhouette_xor_fraction"] -
                             baseline["worst_silhouette_xor_fraction"]),
    }


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--hardware", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    hardware = json.loads(args.hardware.read_text(encoding="utf-8"))
    summaries = {row["label"]: row for row in hardware["summaries"]}
    baseline = summaries.get("meshopt")
    if baseline is None:
        raise ValueError("hardware receipt lacks meshopt baseline")
    rows = []
    for candidate in manifest["candidates"]:
        label = candidate["label"]
        hardware_label = label if label in summaries else f"p{candidate['parent']:04d}"
        if hardware_label not in summaries:
            raise ValueError(f"hardware receipt lacks {label} ({hardware_label})")
        observed = summaries[hardware_label]
        d = delta(observed, baseline)
        quality_pass = (
            d["mean_psnr_db"] >= QUALITY_FLOOR["mean_psnr_db_delta_min"]
            and d["worst_psnr_db"] >= QUALITY_FLOOR["worst_psnr_db_delta_min"]
            and d["mean_ssim"] >= QUALITY_FLOOR["mean_ssim_delta_min"]
            and d["worst_ssim"] >= QUALITY_FLOOR["worst_ssim_delta_min"]
            and d["mean_ldr_flip"] <= QUALITY_FLOOR["mean_ldr_flip_delta_max"]
            and d["worst_ldr_flip"] <= QUALITY_FLOOR["worst_ldr_flip_delta_max"]
            and d["mean_silhouette"] <= QUALITY_FLOOR["mean_silhouette_delta_max"]
            and d["worst_silhouette"] <= QUALITY_FLOOR["worst_silhouette_delta_max"])
        cost_ratio = observed["p50_gpu_ms"] / baseline["p50_gpu_ms"]
        cost_pass = cost_ratio <= COST_RATIO_MAX
        rows.append({
            "label": label,
            "hardware_label": hardware_label,
            "parent": candidate["parent"],
            "triangles": candidate["triangles"],
            "triangle_delta": candidate["triangle_delta"],
            "cost_ratio": cost_ratio,
            "quality_delta": d,
            "quality_pass": quality_pass,
            "cost_pass": cost_pass,
            "pass": quality_pass and cost_pass,
        })
    report = {
        "status": "legal_parent_coarsening_quality_cost_screen",
        "hardware": hardware["adapter"],
        "baseline": "meshopt",
        "quality_floor": QUALITY_FLOOR,
        "cost_ratio_max": COST_RATIO_MAX,
        "rows": rows,
        "passing_candidates": [row["label"] for row in rows if row["pass"]],
        "decision": "close_one_step_parent_coarsening" if not any(row["pass"] for row in rows)
                    else "requires_followup",
        "inputs": {
            "manifest": {"path": str(args.manifest), "sha256": sha256(args.manifest)},
            "hardware": {"path": str(args.hardware), "sha256": sha256(args.hardware)},
            "script": {"path": str(Path(__file__)), "sha256": sha256(Path(__file__))},
        },
        "limitations": [
            "one reused pirate development asset and three fixed views",
            "one-step local parent replacements; combinations are not tested",
            "Iris Xe/D3D12 offscreen GPU pass, not complete frame time or phone evidence",
            "this closes only the tested local mechanism, not every possible hierarchy policy",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "decision": report["decision"],
                      "passing_candidates": report["passing_candidates"]}, indent=2))


if __name__ == "__main__":
    main()

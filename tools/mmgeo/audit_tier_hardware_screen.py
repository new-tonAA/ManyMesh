#!/usr/bin/env python3
"""Audit paired DAG-tier captures against same-face meshoptimizer controls."""

import argparse
import hashlib
import json
from pathlib import Path


QUALITY_KEYS = (
    ("mean_psnr_db", "higher"),
    ("mean_ssim", "higher"),
    ("mean_ldr_flip", "lower"),
    ("mean_silhouette_xor_fraction", "lower"),
)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--candidate-prefix", default="maximum")
    parser.add_argument("--control-prefix", default="meshopt")
    parser.add_argument("--budgets", nargs="+", default=["035", "045", "055", "065"])
    parser.add_argument("--cost-margin", type=float, default=0.05)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
    summaries = {row["label"]: row for row in receipt["summaries"]}
    rows = []
    for budget in args.budgets:
        candidate_label = f"{args.candidate_prefix}{budget}"
        control_label = f"{args.control_prefix}{budget}"
        if candidate_label not in summaries or control_label not in summaries:
            raise ValueError(f"missing paired rows for {budget}: {candidate_label}, {control_label}")
        candidate = summaries[candidate_label]
        control = summaries[control_label]
        if candidate["faces"] != control["faces"]:
            raise ValueError(f"face mismatch at {budget}: {candidate['faces']} vs {control['faces']}")
        checks = {}
        for key, direction in QUALITY_KEYS:
            checks[key] = (candidate[key] >= control[key] if direction == "higher"
                           else candidate[key] <= control[key])
        quality_pass = all(checks.values())
        speed_percent = (1.0 - candidate["p50_gpu_ms"] / control["p50_gpu_ms"]) * 100.0
        cost_pass = candidate["p50_gpu_ms"] <= control["p50_gpu_ms"] * (1.0 - args.cost_margin)
        rows.append({
            "budget": budget,
            "candidate": candidate_label,
            "control": control_label,
            "faces": candidate["faces"],
            "candidate_p50_gpu_ms": candidate["p50_gpu_ms"],
            "control_p50_gpu_ms": control["p50_gpu_ms"],
            "speed_vs_control_percent": speed_percent,
            "quality": {
                "mean_psnr_delta_db": candidate["mean_psnr_db"] - control["mean_psnr_db"],
                "mean_ssim_delta": candidate["mean_ssim"] - control["mean_ssim"],
                "mean_ldr_flip_delta": candidate["mean_ldr_flip"] - control["mean_ldr_flip"],
                "mean_silhouette_xor_delta": (
                    candidate["mean_silhouette_xor_fraction"]
                    - control["mean_silhouette_xor_fraction"]),
                "checks": checks,
                "pass": quality_pass,
            },
            "cost_pass": cost_pass,
            "pass": quality_pass and cost_pass,
        })
    result = {
        "status": "paired_tier_hardware_gate_audited",
        "candidate_prefix": args.candidate_prefix,
        "control_prefix": args.control_prefix,
        "cost_margin": args.cost_margin,
        "rows": rows,
        "counts": {
            "pairs": len(rows),
            "quality_pass": sum(row["quality"]["pass"] for row in rows),
            "cost_pass": sum(row["cost_pass"] for row in rows),
            "gate_pass": sum(row["pass"] for row in rows),
        },
        "inputs": {
            "receipt": {"path": str(args.receipt), "sha256": sha256(args.receipt)},
            "script": {"path": str(Path(__file__)), "sha256": sha256(Path(__file__))},
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "counts": result["counts"],
                      "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()

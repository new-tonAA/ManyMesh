"""Render the human-readable report from the frozen machine result."""

import argparse
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.result.read_text(encoding="utf-8"))
    aggregates = data["aggregates_by_metric"]
    gate = data["gate"]
    lines = [
        "# Contour-priority QEM: 18-asset validation result",
        "",
        "Completed 2026-11-28. **The fixed `lambda=1` configuration fails its",
        "pre-registered LDR-FLIP gate and is closed.** This is development-only",
        "validation, not independent confirmation or a contribution claim.",
        "",
        "## Protocol and decision",
        "",
        "The frozen method marks vertices touching apparent-contour edges in 64",
        "Fibonacci-sphere directions and multiplies the current QEM queue cost by",
        "`1 + max(endpoint importance)`. The control is the same `ProgressiveQEM`",
        "with no multiplier. Both target the same per-asset face budget. Three",
        "assets already used in the earlier contour preflight were excluded.",
        "The 18 models represent 13 source-family groups; views were aggregated",
        "within each asset before family-group bootstrap.",
        "",
        "All 18 assets passed exact face-count, topology, and directed-boundary",
        "eligibility. Each was rendered in 24 paired CPU views (12 orthographic",
        "directions at scales 1.0 and 0.55), using flat shading and 4x coverage",
        "sampling. The primary metric is LDR-FLIP at 67 pixels/degree.",
        "",
        "Frozen advancement required mean FLIP delta `<= -0.0001` and its 95%",
        "family-bootstrap interval entirely below zero, with PSNR no worse than",
        "`-0.10 dB`, SSIM no worse than `-0.001`, and silhouette XOR no worse",
        "than `+0.0001`.",
        "",
        "## Aggregate result",
        "",
        "Deltas are contour-priority minus plain QEM. Negative FLIP/XOR and",
        "positive PSNR/SSIM favor contour priority.",
        "",
        "| Metric | Mean paired delta | 95% source-family bootstrap CI | Gate |",
        "|---|---:|---:|---|",
    ]
    for key, label in (("flip", "LDR-FLIP"), ("psnr_db", "PSNR (dB)"),
                       ("ssim", "SSIM"),
                       ("silhouette_xor_fraction", "Silhouette XOR fraction")):
        value = aggregates[key]
        lines.append(f"| {label} | {value['mean']:+.8f} | "
                     f"[{value['percentile_95_ci'][0]:+.8f}, "
                     f"{value['percentile_95_ci'][1]:+.8f}] | {value['groups']} groups |")
    lines += [
        "",
        f"**Decision: {data['disposition']}.** The mean FLIP change is "
        f"`{aggregates['flip']['mean']:+.8f}`; its 95% interval crosses zero "
        f"and it does not meet the minimum improvement margin. PSNR, SSIM, and "
        f"silhouette XOR meet their non-regression limits, but cannot override "
        f"the failed primary gate.",
        "",
        "## Per-model deltas",
        "",
        "| Asset | Family | Faces | Δ FLIP | Δ PSNR (dB) | Δ SSIM | Δ silhouette XOR |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in data["per_asset"]:
        delta = row["summary"]["delta_contour_minus_qem"]
        lines.append(
            f"| {row['asset']} | {row['uncertainty_group'].removeprefix('collection:')} "
            f"| {row['target_faces']:,} | {delta['flip']:+.7f} "
            f"| {delta['psnr_db']:+.4f} | {delta['ssim']:+.7f} "
            f"| {delta['silhouette_xor_fraction']:+.7f} |"
        )
    execution = data["execution"]
    lines += [
        "",
        "## Reproduction and limits",
        "",
        f"The 18 source meshes and face targets are pinned in the [manifest]"
        f"(contour_priority_qem_polyhaven_18_validation_20261128.json). The "
        f"frozen [protocol](CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_PROTOCOL_20261128.md) "
        f"sets the method, views, metrics, and thresholds. The [machine-readable "
        f"result]({args.result.name}) contains every per-view metric and receipt "
        f"hash. All raw per-asset receipts remain under the local ignored `out/` "
        f"directory. Two completed serial receipts were reused; the parallel "
        f"continuation processed the remaining 16 assets in "
        f"{execution['wall_seconds']:.1f} s with {execution['workers']} workers. "
        f"This is not an 18-asset full-run or single-asset latency measurement.",
        "",
        "This screen uses assets already examined in the earlier 21-model",
        "baseline study. It is not an untouched asset test. It compares only",
        "against plain QEM, uses a CPU flat-shaded proxy, and measures no",
        "hardware MSAA/SMAA, upscaler, GPU time, mobile device, temporal",
        "behavior, or human preference. The heuristic remains established",
        "silhouette-aware simplification prior art; the result does not support",
        "a SIGGRAPH novelty claim. Do not tune this lambda or score the reserved",
        "confirmation set.",
        "",
        "### Provenance hashes",
        "",
        f"- Frozen manifest: `{data['manifest_sha256']}`",
        f"- Runner: `{data['runner_sha256']}`",
        f"- Contour implementation: `{data['contour_method_sha256']}`",
        f"- QEM implementation: `{data['qem_implementation_sha256']}`",
        f"- Summarizer: `{data['summarizer_sha256']}`",
        f"- Parallel execution wrapper: `{execution['parallel_wrapper_sha256']}`",
        f"- Execution receipt: `{data['execution_receipt_sha256']}`",
        f"- Report writer: `{digest(Path(__file__))}`",
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

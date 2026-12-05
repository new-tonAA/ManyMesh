#!/usr/bin/env python3
"""Derive a source-retention policy from a calibration sensitivity receipt."""

import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--calibration-assets", nargs="+", required=True)
    parser.add_argument("--heldout-assets", nargs="+", required=True)
    parser.add_argument("--margin", type=float, default=0.10)
    parser.add_argument("--absolute-threshold", type=float,
                        help="use a predeclared absolute FLIP threshold instead of calibration max")
    parser.add_argument("--scale-exponent", type=float,
                        help="derive a per-asset coarse-scale cap from screen-area scaling")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.margin < 0:
        parser.error("margin must be non-negative")
    if args.absolute_threshold is not None and args.absolute_threshold < 0:
        parser.error("absolute threshold must be non-negative")
    if args.scale_exponent is not None and args.scale_exponent <= 0:
        parser.error("scale exponent must be positive")
    payload = json.loads(args.receipt.read_text(encoding="utf-8"))
    rows = payload["rows"]
    calibration = set(args.calibration_assets)
    heldout = set(args.heldout_assets)
    if calibration & heldout:
        parser.error("calibration and held-out assets must be disjoint")
    if not calibration <= set(rows) or not heldout <= set(rows):
        parser.error("all requested assets must appear in the receipt")
    calibration_values = {asset: float(rows[asset]["mean_ldr_flip"])
                          for asset in sorted(calibration)}
    floor = max(calibration_values.values())
    threshold = (args.absolute_threshold if args.absolute_threshold is not None
                 else floor * (1.0 + args.margin))
    heldout_values = {asset: float(rows[asset]["mean_ldr_flip"])
                      for asset in sorted(heldout)}
    retained_source = sorted(asset for asset, value in heldout_values.items()
                             if value > threshold)
    all_values = {asset: float(row["mean_ldr_flip"]) for asset, row in rows.items()}
    retained_source_all = sorted(asset for asset, value in all_values.items()
                                 if value > threshold)
    scale_caps = None
    reference_scale = float(payload["scale"])
    if args.scale_exponent is not None:
        scale_caps = {}
        for asset, value in sorted(all_values.items()):
            if value <= threshold:
                cap = reference_scale
            else:
                cap = reference_scale * (threshold / value) ** (1.0 / args.scale_exponent)
            scale_caps[asset] = min(reference_scale, cap)
    result = {
        "status": "sensitivity_policy_derived",
        "receipt": {"path": str(args.receipt), "sha256": sha(args.receipt)},
        "calibration_assets": sorted(calibration),
        "heldout_assets": sorted(heldout),
        "calibration_mean_ldr_flip": calibration_values,
        "calibration_max_mean_ldr_flip": floor,
        "margin": args.margin,
        "absolute_threshold": args.absolute_threshold,
        "threshold": threshold,
        "reference_scale": reference_scale,
        "scale_exponent": args.scale_exponent,
        "heldout_mean_ldr_flip": heldout_values,
        "retained_source_assets": retained_source,
        "retained_source_assets_all": retained_source_all,
        "coarse_eligible_assets": sorted(heldout - set(retained_source)),
        "rule": "retain source when isolated mean LDR-FLIP exceeds the declared threshold",
    }
    if scale_caps is not None:
        result["coarse_scale_max_by_asset"] = scale_caps
        result["scale_rule"] = (
            "coarse when authored scale <= reference scale * "
            "min(1, (threshold / isolated mean LDR-FLIP) ** (1 / scale exponent))"
        )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

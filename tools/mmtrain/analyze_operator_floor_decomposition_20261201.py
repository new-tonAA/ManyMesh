#!/usr/bin/env python3
"""Derive detectability statistics from the operator-floor decomposition receipt.

Reads tools/mmtrain/operator_floor_decomposition_20261201.json and writes a
derived summary. This is a post-hoc analysis of the frozen capture; it does not
add data and does not change the frozen H1/H2 decision recorded in the receipt.
"""

import argparse
import json
from pathlib import Path

import numpy as np


PAIRS = (
    ("manymesh", "qem"),
    ("manymesh", "meshoptimizer"),
    ("qem", "meshoptimizer"),
)
# Paired two-sided test, alpha 0.05, power 0.80: n ~= (2.802 * sd / delta)^2.
N_FACTOR = (2.802 ** 2)


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def bootstrap(values, seed=20261201, samples=20000, groups=None):
    values = np.asarray(values, dtype=np.float64)
    rng = np.random.default_rng(seed)
    if groups is None:
        draws = rng.integers(0, len(values), size=(samples, len(values)))
        means = values[draws].mean(axis=1)
    else:
        by_group = {}
        for group, value in zip(groups, values):
            by_group.setdefault(group, []).append(value)
        group_means = np.asarray([np.mean(v) for v in by_group.values()])
        draws = rng.integers(0, len(group_means), size=(samples, len(group_means)))
        means = group_means[draws].mean(axis=1)
    return {
        "mean": float(values.mean()),
        "ci95_percentile": [float(np.quantile(means, 0.025)),
                            float(np.quantile(means, 0.975))],
        "n": int(len(values)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
    if receipt.get("status") != "complete":
        raise ValueError("Receipt is not complete")
    assets = receipt["assets"]
    geometries = ("manymesh", "qem", "meshoptimizer")

    # 1. Algebra residual: the decomposition must be exact, not approximate.
    worst = 0.0
    for item in assets:
        for row in item["per_view"]:
            for geometry in geometries:
                dec = row[f"decomposition_{geometry}"]
                residual = abs(dec["mse_total"]
                               - (dec["mse_floor"] + dec["mse_lod"] + dec["cross"]))
                worst = max(worst, residual / max(dec["mse_total"], 1e-30))

    # 2. Per-view detectability of cross-method differences.
    detectability = []
    for a, b in PAIRS:
        per_asset = []
        for item in assets:
            rows = item["per_view"]
            native = np.asarray([r[f"native_{a}"]["psnr_db"] - r[f"native_{b}"]["psnr_db"]
                                 for r in rows])
            standard = np.asarray([r[f"standard_{a}"]["psnr_db"] - r[f"standard_{b}"]["psnr_db"]
                                   for r in rows])
            consistent = np.asarray([
                r[f"consistent_{a}"]["psnr_db"] - r[f"consistent_{b}"]["psnr_db"]
                for r in rows])
            entry = {"asset": item["asset"], "group": item["group"]}
            for name, delta in (("native", native), ("standard", standard),
                                ("consistent", consistent)):
                mean = float(np.mean(delta))
                sd = float(np.std(delta, ddof=1)) if delta.size > 1 else float("nan")
                snr = abs(mean) / sd if sd > 0 else float("inf")
                entry[name] = {
                    "mean_db": mean,
                    "sd_db": sd,
                    "per_view_snr": snr,
                    "views_for_80pct_power": (N_FACTOR / (snr ** 2) if snr > 0
                                              else float("inf")),
                    "sign_agreement": float(np.mean(np.sign(delta) == np.sign(mean))
                                            if mean != 0 else float("nan")),
                }
            per_asset.append(entry)
        summary = {}
        for name in ("native", "standard", "consistent"):
            snrs = [e[name]["per_view_snr"] for e in per_asset]
            views = [e[name]["views_for_80pct_power"] for e in per_asset]
            finite = [v for v in views if np.isfinite(v)]
            summary[name] = {
                "median_per_view_snr": float(np.median(snrs)),
                "median_views_for_80pct_power": float(np.median(finite)) if finite else None,
                "mean_abs_delta_db": float(np.mean([abs(e[name]["mean_db"])
                                                    for e in per_asset])),
                "mean_sign_agreement": float(np.mean([e[name]["sign_agreement"]
                                                      for e in per_asset])),
            }
        detectability.append({"pair": f"{a}_minus_{b}", "summary": summary,
                              "per_asset": per_asset})

    # 3. Floor share of the standard total, per asset and geometry.
    floor_share = []
    for item in assets:
        row = {"asset": item["asset"], "group": item["group"]}
        for geometry in geometries:
            rows = item["per_view"]
            floor = np.mean([r[f"decomposition_{geometry}"]["mse_floor"] for r in rows])
            lod = np.mean([r[f"decomposition_{geometry}"]["mse_lod"] for r in rows])
            total = np.mean([r[f"decomposition_{geometry}"]["mse_total"] for r in rows])
            row[geometry] = {
                "floor_share_of_total": float(floor / total),
                "lod_share_of_total": float(lod / total),
                "ratio_floor_over_lod": float(floor / lod) if lod > 0 else None,
            }
        floor_share.append(row)

    derived = {
        "schema": 1,
        "source_receipt": str(args.receipt),
        "source_status": receipt["status"],
        "note": ("Post-hoc analysis of the frozen capture. Does not alter the frozen "
                 "H1/H2 decision recorded in the receipt."),
        "algebra": {
            "max_relative_residual": float(worst),
            "exact": bool(worst < 1e-12),
        },
        "detectability": detectability,
        "floor_share": floor_share,
        "frozen_decision": receipt.get("decision"),
        "h1": receipt.get("h1_floor_dominance"),
        "h2": receipt.get("h2_signal_preservation"),
    }
    write_json(args.out, derived)
    for item in detectability:
        print(item["pair"], json.dumps(item["summary"], indent=None))
    print("max relative algebra residual", worst)


if __name__ == "__main__":
    main()

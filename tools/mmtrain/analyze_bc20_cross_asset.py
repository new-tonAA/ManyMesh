#!/usr/bin/env python3
"""Aggregate the frozen BC-20 lower-budget hardware receipts."""

import argparse
import hashlib
import json
from pathlib import Path


ASSETS = (
    "rock_09", "moon_rock_03", "food_pears_asian_01", "lemon",
    "drain_cleaner", "antique_ceramic_vase_01", "bull_head",
    "concrete_cat_statue",
)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def deltas(candidate, baseline):
    return {
        "meanPsnrDb": candidate["mean_psnr_db"] - baseline["mean_psnr_db"],
        "worstPsnrDb": candidate["worst_psnr_db"] - baseline["worst_psnr_db"],
        "meanSsim": candidate["mean_ssim"] - baseline["mean_ssim"],
        "worstSsim": candidate["worst_ssim"] - baseline["worst_ssim"],
        "meanLdrFlip": candidate["mean_ldr_flip"] - baseline["mean_ldr_flip"],
        "worstLdrFlip": candidate["worst_ldr_flip"] - baseline["worst_ldr_flip"],
        "meanSilhouetteXor": (candidate["mean_silhouette_xor_fraction"] -
                              baseline["mean_silhouette_xor_fraction"]),
        "worstSilhouetteXor": (candidate["worst_silhouette_xor_fraction"] -
                               baseline["worst_silhouette_xor_fraction"]),
        "gpuPercent": 100.0 * (candidate["p50_gpu_ms"] / baseline["p50_gpu_ms"] - 1.0),
    }


def passes(delta, quality_margin, speed_margin):
    return (delta["meanPsnrDb"] >= -quality_margin["psnrDb"] and
            delta["worstPsnrDb"] >= -quality_margin["psnrDb"] and
            delta["meanSsim"] >= -quality_margin["ssim"] and
            delta["worstSsim"] >= -quality_margin["ssim"] and
            delta["meanLdrFlip"] <= quality_margin["ldrFlip"] and
            delta["worstLdrFlip"] <= quality_margin["ldrFlip"] and
            delta["meanSilhouetteXor"] <= quality_margin["silhouetteXor"] and
            delta["worstSilhouetteXor"] <= quality_margin["silhouetteXor"] and
            delta["gpuPercent"] <= -speed_margin)


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-root", type=Path,
                        default=root / "out")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--asset", action="append", dest="assets", default=None)
    parser.add_argument("--speed-margin", type=float, default=5.0,
                        help="required GPU p50 reduction in percent")
    args = parser.parse_args()
    assets = tuple(args.assets or ASSETS)
    quality_margin = {"psnrDb": 0.10, "ssim": 0.001,
                      "ldrFlip": 0.0001, "silhouetteXor": 0.0001}
    rows = []
    inputs = []
    adapters = set()
    for asset in assets:
        receipt = args.out_root / f"probe-v13-budget-{asset}-20261204-s2" / "multiview_hardware.json"
        if not receipt.is_file():
            raise FileNotFoundError(receipt)
        payload = json.loads(receipt.read_text(encoding="utf-8"))
        summaries = {row["label"]: row for row in payload["summaries"]}
        if set(("source", "stock", "global_locked", "whole_mesh")) - set(summaries):
            raise ValueError(f"missing arm in {receipt}")
        adapters.add((payload["adapter"]["device"], payload["adapter"]["backend_type"],
                      payload["adapter"]["vendor"]))
        inputs.append({"path": str(receipt), "sha256": sha256(receipt)})
        baseline = summaries["stock"]
        for arm in ("global_locked", "whole_mesh"):
            delta = deltas(summaries[arm], baseline)
            rows.append({"asset": asset, "arm": arm,
                         "stockFaces": baseline["faces"],
                         "candidateFaces": summaries[arm]["faces"],
                         "delta": delta,
                         "passesFrozenGate": passes(delta, quality_margin, args.speed_margin)})
    if len(adapters) != 1:
        raise ValueError(f"hardware adapters differ: {sorted(adapters)}")
    aggregate = {}
    for arm in ("global_locked", "whole_mesh"):
        selected = [row for row in rows if row["arm"] == arm]
        aggregate[arm] = {
            key: sum(row["delta"][key] for row in selected) / len(selected)
            for key in selected[0]["delta"]
        } | {"gatePasses": sum(row["passesFrozenGate"] for row in selected),
             "assets": len(selected)}
    locked_passes = aggregate["global_locked"]["gatePasses"]
    result = {
        "status": "complete",
        "protocol": "BC-20 lower-budget boundary-locked v1.3 cross-asset screen",
        "qualityMargins": quality_margin,
        "speedMarginPercent": args.speed_margin,
        "adapter": next(iter(adapters)),
        "rows": rows,
        "aggregateEqualAssetMean": aggregate,
        "inputs": inputs,
        "scriptSha256": sha256(Path(__file__)),
        "decision": ("closed: locked candidate passes fewer than two assets"
                      if locked_passes < 2 else
                      "not_closed: locked candidate passes at least two assets"),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"assets": len(assets), "aggregate": aggregate,
                      "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()

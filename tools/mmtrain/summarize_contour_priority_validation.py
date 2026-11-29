"""Aggregate paired contour-priority validation receipts by source family."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


METRICS = {
    "flip": "lower",
    "psnr_db": "higher",
    "ssim": "higher",
    "silhouette_xor_fraction": "lower",
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def summarize_asset(receipt):
    views = receipt["views"]
    if len(views) != 24:
        raise ValueError(f"{receipt['asset']}: expected 24 paired views")
    result = {}
    for arm in ("qem", "contour_priority"):
        rows = [view[arm] for view in views]
        mse = float(np.mean([row["mse"] for row in rows]))
        result[arm] = {
            "mse": mse,
            "psnr_db": float(-10 * np.log10(mse)) if mse > 0 else None,
            "flip": float(np.mean([row["flip"] for row in rows])),
            "ssim": float(np.mean([row["ssim"] for row in rows])),
            "silhouette_xor_fraction": float(np.mean(
                [row["silhouette_xor_fraction"] for row in rows])),
        }
    result["delta_contour_minus_qem"] = {
        key: result["contour_priority"][key] - result["qem"][key]
        for key in METRICS
    }
    return result


def bootstrap_group_means(group_values, seed=20261128, count=10000):
    values = np.asarray(group_values, dtype=np.float64)
    mean = float(values.mean())
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(values), size=(count, len(values)))
    estimates = values[draws].mean(axis=1)
    return {
        "mean": mean,
        "percentile_95_ci": [float(x) for x in np.quantile(estimates, (.025, .975))],
        "groups": int(len(values)),
        "bootstrap_draws": count,
        "seed": seed,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    manifest_sha = digest(args.manifest)
    per_asset = []
    excluded = []
    receipt_hashes = {}
    source_implementations = set()
    for asset in manifest["assets"]:
        path = args.run_dir / f"{asset['asset']}.json"
        if not path.is_file():
            raise FileNotFoundError(path)
        receipt = json.loads(path.read_text(encoding="utf-8"))
        if (receipt.get("manifest_sha256") != manifest_sha
                or receipt.get("source_sha256") != asset["source_sha256"]):
            raise ValueError(f"{asset['asset']}: receipt does not match frozen inputs")
        source_implementations.add((receipt["runner_sha256"],
                                    receipt["contour_method_sha256"],
                                    receipt["qem_implementation_sha256"]))
        receipt_hashes[asset["asset"]] = digest(path)
        if not receipt.get("eligible"):
            excluded.append({
                "asset": asset["asset"],
                "reason": receipt.get("exclusion_reason", "failed eligibility"),
                "arms": receipt["arms"],
                "receipt_sha256": digest(path),
            })
            continue
        per_asset.append({
            "asset": asset["asset"],
            "class": asset["class"],
            "uncertainty_group": asset["uncertainty_group"],
            "source_faces": asset["source_faces"],
            "target_faces": asset["target_faces"],
            "receipt_sha256": digest(path),
            "summary": summarize_asset(receipt),
            "per_view": receipt["views"],
        })

    groups = {}
    for row in per_asset:
        groups.setdefault(row["uncertainty_group"], []).append(row)
    group_means = {}
    for metric in METRICS:
        group_means[metric] = {
            group: float(np.mean([row["summary"]["delta_contour_minus_qem"][metric]
                                  for row in assets]))
            for group, assets in groups.items()
        }
    aggregate = {
        metric: bootstrap_group_means(list(values.values()))
        for metric, values in group_means.items()
    }
    eligible_count = len(per_asset)
    execution_path = args.run_dir / "execution.json"
    execution = json.loads(execution_path.read_text(encoding="utf-8"))
    if (execution.get("status") != "complete"
            or execution.get("manifest_sha256") != manifest_sha
            or set(execution.get("completed_assets", [])) !=
            {asset["asset"] for asset in manifest["assets"]}):
        raise ValueError("Parallel execution receipt is incomplete or mismatched")
    if len(source_implementations) != 1:
        raise ValueError("Asset receipts contain inconsistent implementation hashes")
    gate = {
        "minimum_eligible_assets": 12,
        "eligible_assets": eligible_count,
        "flip_mean_at_most_minus_0_0001": (
            aggregate["flip"]["mean"] <= -0.0001 if eligible_count >= 12 else None),
        "flip_ci_upper_below_zero": (
            aggregate["flip"]["percentile_95_ci"][1] < 0 if eligible_count >= 12 else None),
        "psnr_mean_at_least_minus_0_10_db": (
            aggregate["psnr_db"]["mean"] >= -0.10 if eligible_count >= 12 else None),
        "ssim_mean_at_least_minus_0_001": (
            aggregate["ssim"]["mean"] >= -0.001 if eligible_count >= 12 else None),
        "silhouette_xor_mean_at_most_plus_0_0001": (
            aggregate["silhouette_xor_fraction"]["mean"] <= 0.0001
            if eligible_count >= 12 else None),
    }
    gate_passed = (all(value is True for value in gate.values()
                       if isinstance(value, bool)))
    if eligible_count < 12:
        disposition = "inconclusive: fewer than 12 eligible assets"
    elif gate_passed:
        disposition = "pass: proceed only to a new stronger-control development comparison"
    else:
        disposition = "fail: close this fixed lambda=1 configuration"

    output = {
        "schema": 1,
        "status": "complete",
        "manifest_sha256": manifest_sha,
        "runner_sha256": next(iter(source_implementations))[0],
        "contour_method_sha256": next(iter(source_implementations))[1],
        "qem_implementation_sha256": next(iter(source_implementations))[2],
        "summarizer_sha256": digest(Path(__file__)),
        "execution_receipt_sha256": digest(execution_path),
        "execution": {
            "parallel_wrapper_sha256": execution["parallel_wrapper_sha256"],
            "workers": execution["workers"],
            "wall_seconds": execution["wall_seconds"],
            "completed_asset_count": len(execution["completed_assets"]),
            "reused_asset_receipts": execution["preexisting_asset_receipts"],
            "history": execution["execution_history"],
        },
        "asset_receipt_sha256": receipt_hashes,
        "eligible_asset_count": eligible_count,
        "requested_asset_count": len(manifest["assets"]),
        "uncertainty_group_count": len(groups),
        "excluded": excluded,
        "aggregates_by_metric": aggregate,
        "family_group_mean_deltas": group_means,
        "gate": gate,
        "disposition": disposition,
        "per_asset": per_asset,
        "scope_limits": [
            "development validation only; assets were used in an earlier baseline screen",
            "not independent confirmation or a novelty result",
            "CPU flat-shaded rasterizer; no hardware MSAA, SMAA, upscaler, or GPU timing",
            "primary comparator is the same current ProgressiveQEM implementation",
            "no mobile-device or human-preference evidence",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps({"eligible_assets": eligible_count,
                      "uncertainty_groups": len(groups),
                      "aggregates": aggregate,
                      "gate": gate,
                      "disposition": disposition}, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Independently audit hashes, coverage, and PSNR for the Iris Xe FSR replay."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


ASSETS = 21
VIEWS = 12
DISTANCES = (3.3, 5.2)
GEOMETRIES = ("manymesh", "qem", "meshoptimizer")
EXPECTED_DEVICE = "D3D12 (Intel(R) Iris(R) Xe Graphics)"


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def read_rgb(path):
    with Image.open(path) as image:
        if image.size != (640, 360):
            raise ValueError(f"unexpected image dimensions {image.size}: {path}")
        return np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0


def bootstrap(values, seed=20261128, samples=20000):
    by_group = {}
    for row in values:
        by_group.setdefault(row["group"], []).append(row["value"])
    means = np.asarray([np.mean(rows) for rows in by_group.values()], dtype=np.float64)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(means), size=(samples, len(means)))
    resampled = means[draws].mean(axis=1)
    return {
        "group_count": int(len(means)),
        "mean": float(means.mean()),
        "ci95_percentile": [float(np.quantile(resampled, 0.025)),
                             float(np.quantile(resampled, 0.975))],
    }


def close(a, b, tolerance=1e-12):
    return abs(float(a) - float(b)) <= tolerance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--runner", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite audit: {args.output}")

    receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if receipt.get("status") != "complete":
        raise ValueError("scoring receipt is not complete")
    if receipt.get("renderer_api") != "opengl" or receipt.get("feature_level") != 1:
        raise ValueError("receipt is not the frozen OpenGL feature-level-1 capture")
    if receipt.get("expected_device_substring") != EXPECTED_DEVICE:
        raise ValueError("receipt expected-device guard differs from protocol")
    if receipt.get("manifest_sha256") != digest(args.manifest):
        raise ValueError("manifest hash mismatch")
    if receipt.get("runner_sha256") != digest(args.runner):
        raise ValueError("runner hash mismatch")
    if receipt.get("bench_sha256") != (
            "40a980f43c4853da7efa25d0278dbf0dabfd2ecc51711f4edbac7e1734ad0bd2"):
        raise ValueError("benchmark executable hash differs from frozen protocol")
    if receipt.get("protocol", {}).get("output") != [640, 360]:
        raise ValueError("unexpected output resolution")

    expected_assets = set(manifest["assets"])
    actual_assets = {asset["asset"] for asset in receipt["assets"]}
    if len(actual_assets) != ASSETS or actual_assets != expected_assets:
        raise ValueError("asset set differs from the frozen cohort")
    if len(receipt.get("comparisons", [])) != 8:
        raise ValueError("expected all eight metric/control comparisons")

    audit_assets = []
    image_count = 0
    run_count = 0
    score_rows = {}
    psnr_by_asset = {}
    for asset in receipt["assets"]:
        runs = asset["runs"]
        if len(runs) != 14:
            raise ValueError(f"wrong run count for {asset['asset']}")
        run_by_key = {}
        for run in runs:
            run_count += 1
            if run.get("status") != "complete":
                raise ValueError(f"incomplete run: {asset['asset']}/{run.get('arm')}")
            lines = run.get("device_lines", [])
            if not any(EXPECTED_DEVICE in line for line in lines):
                raise ValueError(f"wrong or missing device: {asset['asset']}/{run['arm']}")
            if "Feature level: 1" not in lines:
                raise ValueError(f"wrong feature level: {asset['asset']}/{run['arm']}")
            if len(run.get("images", [])) != VIEWS:
                raise ValueError(f"wrong view count: {asset['asset']}/{run['arm']}")
            key = (float(run["distance"]), run["arm"])
            if key in run_by_key:
                raise ValueError(f"duplicate run: {asset['asset']}/{key}")
            run_by_key[key] = run
            for image in run["images"]:
                image_count += 1
                path = Path(image["path"])
                if digest(path) != image["sha256"]:
                    raise ValueError(f"PNG hash mismatch: {path}")

        asset_scores = {}
        for distance in DISTANCES:
            cameras = {run_by_key[(distance, arm)]["camera_sha256"]
                       for arm in ("reference_msaa4", "manymesh_msaa4", "qem_msaa4",
                                   "meshoptimizer_msaa4", "manymesh_fsr1", "qem_fsr1",
                                   "meshoptimizer_fsr1")}
            if len(cameras) != 1:
                raise ValueError(f"camera mismatch: {asset['asset']}/{distance}")
            ref = run_by_key[(distance, "reference_msaa4")]["images"]
            for geometry in GEOMETRIES:
                full = run_by_key[(distance, f"{geometry}_msaa4")]["images"]
                fsr = run_by_key[(distance, f"{geometry}_fsr1")]["images"]
                full_mse = []
                fsr_mse = []
                for view in range(VIEWS):
                    if full[view]["sha256"] == fsr[view]["sha256"]:
                        raise ValueError(
                            f"FSR image equals full-resolution image: "
                            f"{asset['asset']}/{distance}/{geometry}/{view}")
                    ref_rgb = read_rgb(ref[view]["path"])
                    for mode, candidate, values in (
                            ("fullres_msaa4", full[view], full_mse),
                            ("halfres_fsr1", fsr[view], fsr_mse)):
                        diff = ref_rgb - read_rgb(candidate["path"])
                        mse = float(np.mean(diff * diff))
                        values.append(mse)
                        key = (asset["asset"], distance, view, geometry, mode)
                        score_rows[key] = mse

        for geometry in GEOMETRIES:
            for mode, arm in (("fullres_msaa4", f"{geometry}_msaa4"),
                              ("halfres_fsr1", f"{geometry}_fsr1")):
                values = []
                for distance in DISTANCES:
                    run = run_by_key[(distance, arm)]
                    ref = run_by_key[(distance, "reference_msaa4")]["images"]
                    for view, candidate in enumerate(run["images"]):
                        ref_rgb = read_rgb(ref[view]["path"])
                        diff = ref_rgb - read_rgb(candidate["path"])
                        values.append(float(np.mean(diff * diff)))
                pooled_mse = float(np.mean(values))
                psnr = 120.0 if pooled_mse == 0 else float(10.0 * np.log10(1.0 / pooled_mse))
                expected = asset["metrics_by_asset_arm"][f"{geometry}_{mode}"]["psnr_db"]
                if not close(psnr, expected):
                    raise ValueError(f"PSNR mismatch: {asset['asset']}/{geometry}/{mode}")
                asset_scores[f"{geometry}_{mode}_psnr_db"] = psnr

        rows = asset["per_view_metrics"]
        if len(rows) != 144:
            raise ValueError(f"wrong metric row count for {asset['asset']}")
        for row in rows:
            key = (asset["asset"], float(row["distance"]), int(row["view"]),
                   row["geometry"], row["mode"])
            mse = score_rows[key]
            if not close(mse, row["mse"]):
                raise ValueError(f"per-view MSE mismatch: {key}")
            psnr = 120.0 if mse == 0 else float(10.0 * np.log10(1.0 / mse))
            if not close(psnr, row["psnr_db"]):
                raise ValueError(f"per-view PSNR mismatch: {key}")
        psnr_by_asset[asset["asset"]] = asset_scores
        audit_assets.append({"asset": asset["asset"], "group": asset["group"],
                             "runs": len(runs), "images": 14 * VIEWS,
                             "metric_rows": len(rows), "status": "pass"})

    recomputed = []
    for control in ("qem", "meshoptimizer"):
        for metric in ("psnr_db", "ldr_flip"):
            full_values, fsr_values, interaction_values = [], [], []
            for asset in receipt["assets"]:
                scores = asset["metrics_by_asset_arm"]
                full = scores[f"manymesh_fullres_msaa4"][metric] - scores[f"{control}_fullres_msaa4"][metric]
                fsr = scores[f"manymesh_halfres_fsr1"][metric] - scores[f"{control}_halfres_fsr1"][metric]
                interaction = fsr - full
                full_values.append({"group": asset["group"], "value": full})
                fsr_values.append({"group": asset["group"], "value": fsr})
                interaction_values.append({"group": asset["group"], "value": interaction})
            source_comparison = next(
                row for row in receipt["comparisons"]
                if row["comparison"] == f"manymesh_minus_{control}" and row["metric"] == metric)
            actual = bootstrap(interaction_values)
            recorded = source_comparison["operator_interaction_fsr_minus_fullres"]
            for field in ("mean",):
                if not close(actual[field], recorded[field]):
                    raise ValueError(f"interaction bootstrap mismatch: {control}/{metric}/{field}")
            for actual_value, recorded_value in zip(actual["ci95_percentile"],
                                                   recorded["ci95_percentile"]):
                if not close(actual_value, recorded_value):
                    raise ValueError(f"interaction CI mismatch: {control}/{metric}")
            recomputed.append({
                "control": control,
                "metric": metric,
                "fullres_msaa4": bootstrap(full_values),
                "halfres_fsr1": bootstrap(fsr_values),
                "operator_interaction": actual,
            })

    output = {
        "status": "pass_independent_hash_and_psnr_audit",
        "receipt_sha256": digest(args.receipt),
        "manifest_sha256": digest(args.manifest),
        "protocol_sha256": digest(args.protocol),
        "runner_sha256": digest(args.runner),
        "asset_count": len(audit_assets),
        "renderer_run_count": run_count,
        "image_count": image_count,
        "psnr_rows_recomputed": len(score_rows),
        "assets": audit_assets,
        "psnr_interactions": recomputed,
        "note": "PSNR/MSE and provenance were independently recomputed; SSIM and LDR-FLIP values were checked from the scoring receipt, not recomputed by this verifier.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8", newline="\n")
    print(f"pass: {len(audit_assets)} assets, {run_count} renderer runs, "
          f"{image_count} image hashes, {len(score_rows)} per-view PSNR pairs")


if __name__ == "__main__":
    main()

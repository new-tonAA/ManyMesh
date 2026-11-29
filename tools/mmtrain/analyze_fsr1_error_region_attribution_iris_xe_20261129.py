#!/usr/bin/env python3
"""Partition FSR1 image error into shared coverage and coverage-mismatch regions."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform

import numpy as np
from PIL import Image


ASSET_COUNT = 21
GROUP_COUNT = 16
DISTANCES = (3.3, 5.2)
GEOMETRIES = ("manymesh", "qem", "meshoptimizer")
MODES = ("msaa4", "fsr1")
REGIONS = ("shared_foreground", "reference_only", "candidate_only", "shared_background")
WIDTH, HEIGHT = 640, 360
THRESHOLD = 8.0 / 255.0
BOOTSTRAP_SEED = 20261129
BOOTSTRAP_SAMPLES = 20_000


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def srgb_to_linear(value):
    return np.where(value <= 0.04045, value / 12.92,
                    ((value + 0.055) / 1.055) ** 2.4)


def load_image(path):
    with Image.open(path) as image:
        image.load()
        if image.size != (WIDTH, HEIGHT):
            raise ValueError(f"Expected {WIDTH}x{HEIGHT}, got {image.size}: {path}")
        return np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0


def region_stats(reference_srgb, candidate_srgb):
    ref_coverage = np.max(reference_srgb, axis=2) > THRESHOLD
    candidate_coverage = np.max(candidate_srgb, axis=2) > THRESHOLD
    masks = {
        "shared_foreground": ref_coverage & candidate_coverage,
        "reference_only": ref_coverage & ~candidate_coverage,
        "candidate_only": ~ref_coverage & candidate_coverage,
        "shared_background": ~ref_coverage & ~candidate_coverage,
    }
    if sum(int(mask.sum()) for mask in masks.values()) != WIDTH * HEIGHT:
        raise AssertionError("Coverage regions do not partition the image")

    weights = np.asarray((0.2126, 0.7152, 0.0722), dtype=np.float64)
    ref_y = srgb_to_linear(reference_srgb) @ weights
    candidate_y = srgb_to_linear(candidate_srgb) @ weights
    squared_error = np.square(candidate_y - ref_y)
    return {
        region: {
            "pixel_count": int(mask.sum()),
            "squared_error": float(squared_error[mask].sum(dtype=np.float64)),
        }
        for region, mask in masks.items()
    }


def group_bootstrap(asset_rows, value_fn):
    by_group = {}
    for row in asset_rows:
        value = value_fn(row)
        if value is not None:
            by_group.setdefault(row["group"], []).append(float(value))
    groups = sorted(by_group)
    values = np.asarray([np.mean(by_group[group]) for group in groups], dtype=np.float64)
    if len(values) != GROUP_COUNT:
        raise ValueError(f"Expected {GROUP_COUNT} source groups, got {len(values)}")
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    draws = rng.integers(0, len(values), size=(BOOTSTRAP_SAMPLES, len(values)))
    means = values[draws].mean(axis=1)
    return {
        "source_group_count": len(groups),
        "equal_source_group_mean": float(values.mean()),
        "ci95_percentile": [float(x) for x in np.quantile(means, (0.025, 0.975))],
        "bootstrap_seed": BOOTSTRAP_SEED,
        "bootstrap_samples": BOOTSTRAP_SAMPLES,
    }


def validate_inputs(args):
    raw_root = args.raw_root.resolve()
    receipt_path = args.receipt.resolve()
    audit_path = args.audit.resolve()
    receipt_bytes = receipt_path.read_bytes()
    receipt = json.loads(receipt_bytes)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    receipt_sha = hashlib.sha256(receipt_bytes).hexdigest()
    if receipt.get("status") != "complete":
        raise ValueError("Source score receipt is not complete")
    if audit.get("status") != "pass_independent_hash_and_psnr_audit":
        raise ValueError("Independent source audit did not pass")
    if audit.get("receipt_sha256") != receipt_sha:
        raise ValueError("Independent audit is not bound to this score receipt")
    if len(receipt.get("assets", [])) != ASSET_COUNT:
        raise ValueError("Unexpected source asset count")
    groups = {asset["group"] for asset in receipt["assets"]}
    if len(groups) != GROUP_COUNT:
        raise ValueError("Unexpected source-family group count")
    if audit.get("asset_count") != ASSET_COUNT or audit.get("renderer_run_count") != 294 \
            or audit.get("image_count") != 3528:
        raise ValueError("Independent audit counts do not match the frozen cohort")

    arms = {"reference_msaa4"} | {
        f"{geometry}_{mode}" for geometry in GEOMETRIES for mode in MODES
    }
    paths_seen = set()
    asset_inputs = []
    for asset in receipt["assets"]:
        indexed = {}
        camera_hashes = {}
        if len(asset.get("runs", [])) != len(DISTANCES) * len(arms):
            raise ValueError(f"Wrong renderer run count for {asset['asset']}")
        for run in asset["runs"]:
            if run.get("status") != "complete" or run["arm"] not in arms:
                raise ValueError(f"Invalid renderer run for {asset['asset']}")
            key = (float(run["distance"]), run["arm"])
            if key in indexed:
                raise ValueError(f"Duplicate run {asset['asset']} / {key}")
            if len(run.get("images", [])) != 12:
                raise ValueError(f"Wrong image count for {asset['asset']} / {key}")
            image_paths = []
            for view_index, image_row in enumerate(run["images"]):
                image_path = Path(image_row["path"]).resolve()
                if not image_path.is_relative_to(raw_root):
                    raise ValueError(f"Image escapes raw capture root: {image_path}")
                if image_path in paths_seen:
                    raise ValueError(f"Duplicate image path in receipt: {image_path}")
                paths_seen.add(image_path)
                if image_path.name != f"frame_v{view_index:02d}.png":
                    raise ValueError(f"Unexpected or misordered view path: {image_path}")
                if digest(image_path) != image_row["sha256"]:
                    raise ValueError(f"Image hash mismatch: {image_path}")
                image_paths.append(image_path)
            indexed[key] = image_paths
            camera_hashes.setdefault(key[0], set()).add(run["camera_sha256"])
        for distance in DISTANCES:
            if camera_hashes.get(distance) is None or len(camera_hashes[distance]) != 1:
                raise ValueError(f"Camera mismatch for {asset['asset']} at {distance}")
            if {arm for d, arm in indexed if d == distance} != arms:
                raise ValueError(f"Missing comparison arm for {asset['asset']} at {distance}")
        asset_inputs.append((asset, indexed))
    if len(paths_seen) != audit["image_count"]:
        raise ValueError(f"Expected {audit['image_count']} unique PNGs, got {len(paths_seen)}")
    return raw_root, receipt_path, audit_path, receipt, audit, asset_inputs


def summarize_asset(asset, indexed):
    totals = {
        f"{geometry}_{mode}": {
            region: {"pixels": 0, "squared_error": 0.0} for region in REGIONS
        }
        for geometry in GEOMETRIES for mode in MODES
    }
    views = []
    for distance in DISTANCES:
        refs = indexed[(distance, "reference_msaa4")]
        for geometry in GEOMETRIES:
            for mode in MODES:
                arm = f"{geometry}_{mode}"
                candidates = indexed[(distance, arm)]
                for view_index, (reference_path, candidate_path) in enumerate(zip(refs, candidates)):
                    row = region_stats(load_image(reference_path), load_image(candidate_path))
                    totals[arm]["total_squared_error"] = totals[arm].get(
                        "total_squared_error", 0.0) + sum(item["squared_error"] for item in row.values())
                    for region in REGIONS:
                        totals[arm][region]["pixels"] += row[region]["pixel_count"]
                        totals[arm][region]["squared_error"] += row[region]["squared_error"]
                    views.append({"distance": distance, "view": view_index,
                                  "geometry": geometry, "mode": mode,
                                  "regions": row})

    summary = {}
    for arm, arm_totals in totals.items():
        total_error = arm_totals["total_squared_error"]
        total_pixels = 24 * WIDTH * HEIGHT
        summary[arm] = {"total_squared_error": total_error, "regions": {}}
        for region in REGIONS:
            item = arm_totals[region]
            summary[arm]["regions"][region] = {
                "pixel_fraction": item["pixels"] / total_pixels,
                "error_share": item["squared_error"] / total_error if total_error else None,
                "mean_squared_error_per_region_pixel": (
                    item["squared_error"] / item["pixels"] if item["pixels"] else None),
                "pixel_count": item["pixels"],
                "squared_error": item["squared_error"],
            }
        shares = [summary[arm]["regions"][region]["error_share"] for region in REGIONS]
        if total_error and not np.isclose(sum(shares), 1.0, atol=1e-12, rtol=0):
            raise AssertionError(f"Region error shares do not sum to one for {asset['asset']} / {arm}")

    for geometry in GEOMETRIES:
        for region in REGIONS:
            summary[f"{geometry}_fsr1_minus_msaa4_{region}_error_share"] = (
                summary[f"{geometry}_fsr1"]["regions"][region]["error_share"] -
                summary[f"{geometry}_msaa4"]["regions"][region]["error_share"]
            )
    return {
        "asset": asset["asset"], "group": asset["group"],
        "source_faces": asset["source_faces"], "candidate_faces": asset["candidate_faces"],
        "summary": summary, "views": views,
    }


def aggregate_results(assets):
    aggregate = {}
    for geometry in GEOMETRIES:
        for mode in MODES:
            arm = f"{geometry}_{mode}"
            for region in REGIONS:
                for field in ("pixel_fraction", "error_share", "mean_squared_error_per_region_pixel"):
                    key = f"{arm}_{region}_{field}"
                    aggregate[key] = group_bootstrap(
                        assets, lambda row, a=arm, r=region, f=field:
                            row["summary"][a]["regions"][r][f])
        for region in REGIONS:
            key = f"{geometry}_fsr1_minus_msaa4_{region}_error_share"
            aggregate[key] = group_bootstrap(
                assets, lambda row, k=key: row["summary"][k])
    return aggregate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-root", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out_path = args.out.resolve()
    if out_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing result: {out_path}")

    raw_root, receipt_path, audit_path, receipt, audit, asset_inputs = validate_inputs(args)
    assets = []
    for index, (asset, indexed) in enumerate(asset_inputs, 1):
        result = summarize_asset(asset, indexed)
        assets.append(result)
        print(f"{index}/{ASSET_COUNT} {asset['asset']} complete", flush=True)

    result = {
        "schema": 1,
        "status": "complete_posthoc_region_diagnostic",
        "scope": "post-hoc region attribution on reused 21-model Iris Xe development cohort",
        "protocol": "FILAMENT_FSR1_ERROR_REGION_ATTRIBUTION_IRIS_XE_PROTOCOL_20261129",
        "input_receipt_sha256": digest(receipt_path),
        "input_audit_sha256": digest(audit_path),
        "input_manifest_sha256": receipt["manifest_sha256"],
        "analysis_script_sha256": digest(Path(__file__)),
        "protocol_sha256": digest(Path(__file__).with_name(
            "FILAMENT_FSR1_ERROR_REGION_ATTRIBUTION_IRIS_XE_PROTOCOL_20261129.md")),
        "raw_root": str(raw_root),
        "renderer": {"device": receipt["expected_device_substring"],
                     "api": receipt["renderer_api"], "feature_level": receipt["feature_level"],
                     "bench_sha256": receipt["bench_sha256"]},
        "environment": {"python": platform.python_version(), "numpy": np.__version__,
                        "pillow": importlib.metadata.version("Pillow")},
        "counts": {"assets": len(assets), "source_groups": GROUP_COUNT,
                   "renderer_runs": audit["renderer_run_count"],
                   "unique_hash_checked_images": audit["image_count"],
                   "per_asset_view_distance_pairs": 24,
                   "per_asset_candidate_images": 24 * len(GEOMETRIES) * len(MODES)},
        "definitions": {"reference": "full source at 640x360 with 4x MSAA",
                        "modes": {"msaa4": "full-resolution 4x MSAA",
                                  "fsr1": "320x180 4x MSAA plus FSR1 EASU+RCAS"},
                        "luminance": "Rec.709 linear luminance after sRGB decode",
                        "coverage_threshold": "max(sRGB RGB) > 8/255",
                        "regions": list(REGIONS),
                        "bootstrap_unit": "source-family group after averaging assets",
                        "bootstrap_seed": BOOTSTRAP_SEED,
                        "bootstrap_samples": BOOTSTRAP_SAMPLES},
        "limitations": [
            "Post-hoc analysis of the already-used development cohort; no independent confirmation.",
            "Shared foreground/background labels are screen-space mask classes, not causal attribution.",
            "Linear luminance SSE is not FLIP, LPIPS, human preference, or a temporal metric.",
            "No geometry optimization, equal-time, mobile, power, or performance result is measured.",
        ],
        "assets": assets,
        "aggregate": aggregate_results(assets),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n",
                        encoding="utf-8", newline="\n")
    print(f"Wrote {out_path}: {len(assets)} assets, {GROUP_COUNT} groups, "
          f"{audit['image_count']} unique input hashes verified")


if __name__ == "__main__":
    main()

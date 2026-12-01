#!/usr/bin/env python3
"""Relate FSR1 color residuals to view-depth and shading-normal differences."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.stats import spearmanr


ASSET_COUNT = 21
GROUP_COUNT = 16
DISTANCES = (3.3, 5.2)
OPERATORS = ("fullres_msaa4", "halfres_fsr1")
GEOMETRIES = ("reference", "manymesh", "qem", "meshoptimizer")
CANDIDATES = GEOMETRIES[1:]
WIDTH, HEIGHT = 640, 360
COVERAGE_THRESHOLD = 8.0 / 255.0
MIN_SHARED_PIXELS = 100
BOOTSTRAP_SEED = 20261129
BOOTSTRAP_SAMPLES = 20_000
EXPECTED_DEVICE = "D3D12 (Intel(R) Iris(R) Xe Graphics)"
EXPECTED_RUNS = ASSET_COUNT * 2 * len(GEOMETRIES) * len(OPERATORS)
EXPECTED_IMAGES = EXPECTED_RUNS * 12


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_srgb(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        image.load()
        if image.size != (WIDTH, HEIGHT):
            raise ValueError(f"Unexpected image size {image.size}: {path}")
        return np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0


def srgb_to_linear(value: np.ndarray) -> np.ndarray:
    return np.where(value <= 0.04045, value / 12.92,
                    np.power((value + 0.055) / 1.055, 2.4))


def decode_depth_and_normal(image_srgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    linear = srgb_to_linear(image_srgb)
    depth = linear[..., 0] * 8.0
    octahedral = linear[..., 1:3] * 2.0 - 1.0
    x = octahedral[..., 0]
    y = octahedral[..., 1]
    z = 1.0 - np.abs(x) - np.abs(y)
    folded = z < 0.0
    old_x = x.copy()
    old_y = y.copy()
    x[folded] = (1.0 - np.abs(old_y[folded])) * np.where(old_x[folded] >= 0.0, 1.0, -1.0)
    y[folded] = (1.0 - np.abs(old_x[folded])) * np.where(old_y[folded] >= 0.0, 1.0, -1.0)
    normal = np.stack((x, y, z), axis=-1)
    norm = np.linalg.norm(normal, axis=-1, keepdims=True)
    if np.any(norm <= 1e-12):
        raise ValueError("Decoded a zero-length shading normal")
    return depth, normal / norm


def color_residual(reference_srgb: np.ndarray,
                   candidate_srgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    ref_mask = np.max(reference_srgb, axis=-1) > COVERAGE_THRESHOLD
    candidate_mask = np.max(candidate_srgb, axis=-1) > COVERAGE_THRESHOLD
    shared = ref_mask & candidate_mask
    weights = np.asarray((0.2126, 0.7152, 0.0722), dtype=np.float64)
    ref_luma = srgb_to_linear(reference_srgb) @ weights
    candidate_luma = srgb_to_linear(candidate_srgb) @ weights
    return shared, np.square(candidate_luma - ref_luma)


def correlation(x: np.ndarray, y: np.ndarray) -> float | None:
    if x.size < MIN_SHARED_PIXELS or np.ptp(x) <= 1e-12 or np.ptp(y) <= 1e-15:
        return None
    value = float(spearmanr(x, y).statistic)
    return value if np.isfinite(value) else None


def source_run_index(asset: dict) -> dict[tuple[float, str], dict]:
    indexed = {}
    for run in asset["runs"]:
        key = (float(run["distance"]), run["arm"])
        if run.get("status") != "complete" or key in indexed:
            raise ValueError(f"Invalid or duplicate source run for {asset['asset']}: {key}")
        if len(run.get("images", [])) != 12:
            raise ValueError(f"Wrong source image count for {asset['asset']} / {key}")
        indexed[key] = run
    return indexed


def capture_run_index(receipt: dict, raw_root: Path,
                      source_assets: dict[str, dict]) -> dict:
    if receipt.get("status") != "complete" or receipt.get("scope") != "full-cohort":
        raise ValueError("Geometry-buffer capture is not a completed full-cohort run")
    if len(receipt.get("runs", [])) != EXPECTED_RUNS:
        raise ValueError(f"Expected {EXPECTED_RUNS} diagnostic runs")
    if receipt.get("actual_images") != EXPECTED_IMAGES:
        raise ValueError(f"Expected {EXPECTED_IMAGES} diagnostic images")
    if receipt.get("expected_device") != EXPECTED_DEVICE:
        raise ValueError("Capture receipt does not pin the local Iris Xe device")
    if len(source_assets) != ASSET_COUNT:
        raise ValueError("Source cohort does not contain 21 assets")

    indexed = {}
    paths_seen = set()
    source_indices = {slug: source_run_index(asset) for slug, asset in source_assets.items()}
    expected_material_sha = receipt["materials"]["depth_shading_normal"]["compiled_sha256"]
    geometry_hash_keys = {
        "reference": "reference_msaa4",
        "manymesh": "manymesh_msaa4",
        "qem": "qem_msaa4",
        "meshoptimizer": "meshoptimizer_msaa4",
    }

    for run in receipt["runs"]:
        slug = run["asset"]
        if slug not in source_assets:
            raise ValueError(f"Unknown captured asset: {slug}")
        if run["geometry"] not in GEOMETRIES or run["operator"] not in OPERATORS:
            raise ValueError(f"Unexpected capture arm: {run}")
        if run.get("diagnostic") != "depth_shading_normal":
            raise ValueError("Unexpected diagnostic buffer name")
        if run.get("device") != EXPECTED_DEVICE:
            raise ValueError(f"Wrong renderer device: {run.get('device')}")
        if run.get("material_sha256") != expected_material_sha:
            raise ValueError("Diagnostic material hash mismatch")
        distance = float(run["distance"])
        if distance not in DISTANCES:
            raise ValueError(f"Unexpected distance: {distance}")
        key = (slug, distance, run["operator"], run["geometry"])
        if key in indexed:
            raise ValueError(f"Duplicate diagnostic run: {key}")

        source_asset = source_assets[slug]
        if run["group"] != source_asset["group"]:
            raise ValueError(f"Source-group mismatch for {slug}")
        expected_geometry = source_asset["geometry_inputs"][geometry_hash_keys[run["geometry"]]]
        if run.get("input_geometry_sha256") != expected_geometry["sha256"]:
            raise ValueError(f"Geometry hash mismatch for {slug} / {run['geometry']}")
        ref_source = source_indices[slug][(distance, "reference_msaa4")]
        if run.get("camera_sha256") != ref_source["camera_sha256"]:
            raise ValueError(f"Camera hash mismatch for {slug} / {distance}")

        command = run.get("command", [])
        if "--linear-output" not in command or "--material" not in command:
            raise ValueError("Diagnostic command did not enable linear output and custom material")
        has_fsr = "--fsr-upscale" in command
        if has_fsr != (run["operator"] == "halfres_fsr1"):
            raise ValueError(f"FSR flag mismatch for {key}")
        if len(run.get("images", [])) != 12:
            raise ValueError(f"Wrong diagnostic image count for {key}")

        image_paths = []
        for view, image_row in enumerate(run["images"]):
            path = Path(image_row["path"]).resolve()
            if not path.is_relative_to(raw_root):
                raise ValueError(f"Diagnostic image escapes capture root: {path}")
            if path in paths_seen:
                raise ValueError(f"Duplicate diagnostic image: {path}")
            paths_seen.add(path)
            if path.name != f"frame_v{view:02d}.png":
                raise ValueError(f"Unexpected diagnostic view ordering: {path}")
            if digest(path) != image_row["sha256"]:
                raise ValueError(f"Diagnostic image hash mismatch: {path}")
            image_paths.append(path)
        indexed[key] = {"paths": image_paths, "run": run}

    if len(indexed) != EXPECTED_RUNS or len(paths_seen) != EXPECTED_IMAGES:
        raise ValueError("Diagnostic capture is incomplete")
    return {"runs": indexed, "source_runs": source_indices, "paths": paths_seen}


def evaluate_view(ref_color_path: Path, candidate_color_path: Path,
                  ref_buffer_path: Path, candidate_buffer_path: Path) -> dict:
    ref_color = load_srgb(ref_color_path)
    candidate_color = load_srgb(candidate_color_path)
    shared, error = color_residual(ref_color, candidate_color)
    shared_count = int(shared.sum())
    ref_depth, ref_normal = decode_depth_and_normal(load_srgb(ref_buffer_path))
    candidate_depth, candidate_normal = decode_depth_and_normal(load_srgb(candidate_buffer_path))
    if shared_count < MIN_SHARED_PIXELS:
        return {
            "shared_foreground_pixels": shared_count,
            "excluded_reason": "fewer_than_100_shared_foreground_pixels",
            "rho_depth_vs_color_error": None,
            "rho_normal_vs_color_error": None,
            "rho_depth_minus_normal": None,
            "mean_absolute_depth_error_world": None,
            "mean_normal_angle_degrees": None,
        }

    depth_error = np.abs(candidate_depth - ref_depth)[shared]
    dot = np.sum(candidate_normal * ref_normal, axis=-1)
    normal_error = np.degrees(np.arccos(np.clip(dot, -1.0, 1.0)))[shared]
    squared_luma_error = error[shared]
    rho_depth = correlation(depth_error, squared_luma_error)
    rho_normal = correlation(normal_error, squared_luma_error)
    rho_difference = (rho_depth - rho_normal
                      if rho_depth is not None and rho_normal is not None else None)
    return {
        "shared_foreground_pixels": shared_count,
        "excluded_reason": None,
        "rho_depth_vs_color_error": rho_depth,
        "rho_normal_vs_color_error": rho_normal,
        "rho_depth_minus_normal": rho_difference,
        "mean_absolute_depth_error_world": float(depth_error.mean()),
        "mean_normal_angle_degrees": float(normal_error.mean()),
        "mean_squared_linear_luma_residual": float(squared_luma_error.mean()),
    }


def group_bootstrap(asset_rows: list[dict], field: str) -> dict:
    grouped = {}
    for row in asset_rows:
        value = row.get(field)
        if value is not None:
            grouped.setdefault(row["group"], []).append(float(value))
    group_names = sorted(grouped)
    group_values = np.asarray([np.mean(grouped[name]) for name in group_names], dtype=np.float64)
    if group_values.size == 0:
        return {"source_group_count": 0, "equal_source_group_mean": None,
                "ci95_percentile": None}
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    draws = rng.integers(0, group_values.size,
                         size=(BOOTSTRAP_SAMPLES, group_values.size))
    means = group_values[draws].mean(axis=1)
    return {
        "source_group_count": int(group_values.size),
        "equal_source_group_mean": float(group_values.mean()),
        "ci95_percentile": [float(x) for x in np.quantile(means, (0.025, 0.975))],
        "bootstrap_seed": BOOTSTRAP_SEED,
        "bootstrap_samples": BOOTSTRAP_SAMPLES,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-receipt", type=Path, required=True)
    parser.add_argument("--capture-root", type=Path, required=True)
    parser.add_argument("--source-receipt", type=Path, required=True)
    parser.add_argument("--source-audit", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    out_path = args.out.resolve()
    if out_path.exists():
        raise FileExistsError(f"Refusing to overwrite result: {out_path}")
    capture_receipt_path = args.capture_receipt.resolve()
    source_receipt_path = args.source_receipt.resolve()
    source_audit_path = args.source_audit.resolve()
    raw_root = args.capture_root.resolve()
    capture_receipt = json.loads(capture_receipt_path.read_text(encoding="utf-8"))
    source_receipt = json.loads(source_receipt_path.read_text(encoding="utf-8"))
    source_audit = json.loads(source_audit_path.read_text(encoding="utf-8"))
    source_receipt_sha = digest(source_receipt_path)
    if source_receipt.get("status") != "complete":
        raise ValueError("Original Iris Xe score receipt is incomplete")
    if (source_audit.get("status") != "pass_independent_hash_and_psnr_audit"
            or source_audit.get("receipt_sha256") != source_receipt_sha
            or source_audit.get("image_count") != 3528):
        raise ValueError("Original Iris Xe image audit is not bound and passing")

    source_assets = {row["asset"]: row for row in source_receipt["assets"]}
    capture_index = capture_run_index(capture_receipt, raw_root, source_assets)
    source_indices = capture_index["source_runs"]

    # Recheck all original color images that feed the per-view residuals.
    color_images = {}
    color_paths_seen = set()
    for slug, source_asset in source_assets.items():
        rows = source_indices[slug]
        for distance in DISTANCES:
            for geometry in CANDIDATES:
                for operator in OPERATORS:
                    mode = "msaa4" if operator == "fullres_msaa4" else "fsr1"
                    arm = f"{geometry}_{mode}"
                    for key_arm in ("reference_msaa4", arm):
                        run = rows[(distance, key_arm)]
                        paths = []
                        for view, image_row in enumerate(run["images"]):
                            path = Path(image_row["path"]).resolve()
                            if path in color_paths_seen:
                                # Shared references are expected across geometry arms.
                                if digest(path) != image_row["sha256"]:
                                    raise ValueError(f"Color image hash mismatch: {path}")
                            else:
                                color_paths_seen.add(path)
                                if digest(path) != image_row["sha256"]:
                                    raise ValueError(f"Color image hash mismatch: {path}")
                            if path.name != f"frame_v{view:02d}.png":
                                raise ValueError(f"Unexpected color view order: {path}")
                            paths.append(path)
                        color_images[(slug, distance, key_arm)] = paths

    per_asset = []
    per_view = []
    for asset_index, (slug, source_asset) in enumerate(source_assets.items(), 1):
        for geometry in CANDIDATES:
            for operator in OPERATORS:
                view_rows = []
                for distance in DISTANCES:
                    mode_key = (slug, distance, operator)
                    ref_capture = capture_index["runs"][(slug, distance, operator, "reference")]
                    candidate_capture = capture_index["runs"][(slug, distance, operator, geometry)]
                    color_mode = "msaa4" if operator == "fullres_msaa4" else "fsr1"
                    ref_color_paths = color_images[(slug, distance, "reference_msaa4")]
                    candidate_color_paths = color_images[(slug, distance, f"{geometry}_{color_mode}")]
                    for view in range(12):
                        metrics = evaluate_view(
                            ref_color_paths[view], candidate_color_paths[view],
                            ref_capture["paths"][view], candidate_capture["paths"][view],
                        )
                        row = {
                            "asset": slug,
                            "group": source_asset["group"],
                            "distance": distance,
                            "view": view,
                            "geometry": geometry,
                            "operator": operator,
                            **metrics,
                        }
                        view_rows.append(row)
                        per_view.append(row)

                valid_rows = [row for row in view_rows
                              if row["rho_depth_vs_color_error"] is not None
                              and row["rho_normal_vs_color_error"] is not None]
                per_asset.append({
                    "asset": slug,
                    "group": source_asset["group"],
                    "geometry": geometry,
                    "operator": operator,
                    "views_total": len(view_rows),
                    "views_correlated": len(valid_rows),
                    "views_below_shared_pixel_floor": sum(
                        row["excluded_reason"] is not None for row in view_rows),
                    "mean_rho_depth": (float(np.mean([r["rho_depth_vs_color_error"]
                                                     for r in valid_rows])
                                              if valid_rows else np.nan)
                                       if valid_rows else None),
                    "mean_rho_normal": (float(np.mean([r["rho_normal_vs_color_error"]
                                                      for r in valid_rows])
                                               if valid_rows else np.nan)
                                        if valid_rows else None),
                    "mean_rho_depth_minus_normal": (
                        float(np.mean([r["rho_depth_minus_normal"] for r in valid_rows]))
                        if valid_rows else None),
                    "mean_absolute_depth_error_world": (
                        float(np.mean([r["mean_absolute_depth_error_world"]
                                       for r in valid_rows])) if valid_rows else None),
                    "mean_normal_angle_degrees": (
                        float(np.mean([r["mean_normal_angle_degrees"]
                                       for r in valid_rows])) if valid_rows else None),
                })
        print(f"{asset_index}/{ASSET_COUNT} {slug} complete", flush=True)

    aggregate = {}
    for geometry in CANDIDATES:
        aggregate[geometry] = {}
        for operator in OPERATORS:
            rows = [row for row in per_asset
                    if row["geometry"] == geometry and row["operator"] == operator]
            aggregate[geometry][operator] = {
                "rho_depth": group_bootstrap(rows, "mean_rho_depth"),
                "rho_shading_normal": group_bootstrap(rows, "mean_rho_normal"),
                "rho_depth_minus_normal": group_bootstrap(rows, "mean_rho_depth_minus_normal"),
                "mean_absolute_depth_error_world": group_bootstrap(
                    rows, "mean_absolute_depth_error_world"),
                "mean_normal_angle_degrees": group_bootstrap(rows, "mean_normal_angle_degrees"),
            }

    result = {
        "schema": 1,
        "status": "complete_posthoc_geometry_buffer_attribution",
        "scope": "reused 21-model desktop Iris Xe cohort; descriptive correlation only",
        "capture_receipt": str(capture_receipt_path),
        "capture_receipt_sha256": digest(capture_receipt_path),
        "source_receipt": str(source_receipt_path),
        "source_receipt_sha256": source_receipt_sha,
        "source_audit": str(source_audit_path),
        "source_audit_sha256": digest(source_audit_path),
        "analysis_script_sha256": digest(Path(__file__).resolve()),
        "device": EXPECTED_DEVICE,
        "cohort_assets": ASSET_COUNT,
        "source_groups": GROUP_COUNT,
        "capture_run_count": len(capture_receipt["runs"]),
        "capture_image_count": len(capture_index["paths"]),
        "unique_original_color_images_rehashed": len(color_paths_seen),
        "operator_definitions": {
            "fullres_msaa4": "640x360 output, 4x MSAA",
            "halfres_fsr1": "320x180 input, 4x MSAA, Filament FSR1 EASU+RCAS to 640x360",
        },
        "coverage": {
            "threshold_srgb_max_channel": COVERAGE_THRESHOLD,
            "analysis_region": "reference and candidate both covered",
            "minimum_pixels_per_view": MIN_SHARED_PIXELS,
        },
        "encoding": {
            "depth_channel": "linear sRGB decode of R multiplied by 8 normalized world units",
            "normal_channels": "linear sRGB decode of G/B, remap to [-1,1], inverse octahedral fold, normalize",
        },
        "correlation": "per-view Spearman correlation of depth/normal error with squared linear Rec.709 luminance residual; views averaged per asset, assets averaged per source group",
        "group_bootstrap": {
            "unit": "source-family group",
            "samples": BOOTSTRAP_SAMPLES,
            "seed": BOOTSTRAP_SEED,
        },
        "aggregate": aggregate,
        "per_asset": per_asset,
        "per_view": per_view,
        "software": {
            "python": platform.python_version(),
            "numpy": importlib.metadata.version("numpy"),
            "scipy": importlib.metadata.version("scipy"),
            "pillow": importlib.metadata.version("Pillow"),
        },
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}", flush=True)


if __name__ == "__main__":
    main()

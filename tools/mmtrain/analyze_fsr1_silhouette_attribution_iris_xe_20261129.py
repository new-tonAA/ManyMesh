#!/usr/bin/env python3
"""Post-hoc silhouette-error attribution for the frozen Iris Xe FSR1 cohort."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform

import numpy as np
from PIL import Image


EXPECTED_ASSETS = 21
EXPECTED_GROUPS = 16
EXPECTED_DISTANCES = (3.3, 5.2)
GEOMETRIES = ("manymesh", "qem", "meshoptimizer")
MODES = ("msaa4", "fsr1")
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


def load_rgb(path):
    with Image.open(path) as image:
        image.load()
        if image.size != (WIDTH, HEIGHT):
            raise ValueError(f"Expected {WIDTH}x{HEIGHT} image, got {image.size}: {path}")
        return np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0


def image_stats(reference_srgb, candidate_srgb):
    ref_linear = srgb_to_linear(reference_srgb)
    got_linear = srgb_to_linear(candidate_srgb)
    weights = np.asarray((0.2126, 0.7152, 0.0722), dtype=np.float64)
    ref_y = ref_linear @ weights
    got_y = got_linear @ weights
    squared_error = np.square(got_y - ref_y)
    ref_mask = np.max(reference_srgb, axis=2) > THRESHOLD
    got_mask = np.max(candidate_srgb, axis=2) > THRESHOLD
    xor = ref_mask ^ got_mask
    total = float(squared_error.sum(dtype=np.float64))
    inside = float(squared_error[xor].sum(dtype=np.float64))
    outside = total - inside
    return {
        "total_squared_linear_luminance_error": total,
        "xor_squared_error": inside,
        "non_xor_squared_error": outside,
        "xor_pixel_count": int(xor.sum()),
        "xor_pixel_fraction": float(xor.mean()),
        "xor_error_share": inside / total if total > 0 else None,
    }


def bootstrap_group_mean(asset_rows, field):
    by_group = {}
    for row in asset_rows:
        value = row[field]
        if value is None:
            continue
        by_group.setdefault(row["group"], []).append(float(value))
    groups = sorted(by_group)
    values = np.asarray([np.mean(by_group[group]) for group in groups], dtype=np.float64)
    if len(values) != EXPECTED_GROUPS:
        raise ValueError(f"Expected {EXPECTED_GROUPS} usable groups for {field}, got {len(values)}")
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    indices = rng.integers(0, len(values), size=(BOOTSTRAP_SAMPLES, len(values)))
    draws = values[indices].mean(axis=1)
    return {
        "source_group_count": len(groups),
        "equal_source_group_mean": float(values.mean()),
        "ci95_percentile": [float(x) for x in np.quantile(draws, (0.025, 0.975))],
        "bootstrap_seed": BOOTSTRAP_SEED,
        "bootstrap_samples": BOOTSTRAP_SAMPLES,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-root", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    raw_root = args.raw_root.resolve()
    receipt_path = args.receipt.resolve()
    audit_path = args.audit.resolve()
    out_path = args.out.resolve()
    if out_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing result: {out_path}")

    receipt_bytes = receipt_path.read_bytes()
    receipt = json.loads(receipt_bytes)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    receipt_sha = hashlib.sha256(receipt_bytes).hexdigest()
    if receipt.get("status") != "complete":
        raise ValueError("Source score receipt is not complete")
    if audit.get("status") != "pass_independent_hash_and_psnr_audit":
        raise ValueError("Independent source audit did not pass")
    if audit.get("receipt_sha256") != receipt_sha:
        raise ValueError("Independent audit does not bind to the current score receipt")
    if len(receipt.get("assets", [])) != EXPECTED_ASSETS:
        raise ValueError("Unexpected asset count")
    group_names = {row["group"] for row in receipt["assets"]}
    if len(group_names) != EXPECTED_GROUPS:
        raise ValueError("Unexpected source-family group count")
    if audit.get("asset_count") != EXPECTED_ASSETS or audit.get("image_count") != 3528:
        raise ValueError("Independent audit counts do not match the frozen cohort")

    expected_root = raw_root
    all_runs = 0
    all_images = 0
    assets = []
    for asset in receipt["assets"]:
        runs = {}
        camera_by_distance = {}
        for run in asset["runs"]:
            if run.get("status") != "complete":
                raise ValueError(f"Incomplete render: {asset['asset']} / {run}")
            key = (float(run["distance"]), run["arm"])
            if key in runs:
                raise ValueError(f"Duplicate render arm for {asset['asset']}: {key}")
            if run["arm"] not in ("reference_msaa4",) + tuple(
                    f"{geometry}_{mode}" for geometry in GEOMETRIES for mode in MODES):
                raise ValueError(f"Unexpected arm {run['arm']}")
            image_rows = run.get("images", [])
            if len(image_rows) != 12:
                raise ValueError(f"Expected 12 images in render {asset['asset']} / {key}")
            validated_paths = []
            for image_row in image_rows:
                image_path = Path(image_row["path"]).resolve()
                if not image_path.is_relative_to(expected_root):
                    raise ValueError(f"Image escapes raw root: {image_path}")
                if digest(image_path) != image_row["sha256"]:
                    raise ValueError(f"Image hash mismatch: {image_path}")
                validated_paths.append(image_path)
            camera_by_distance.setdefault(key[0], set()).add(run["camera_sha256"])
            runs[key] = validated_paths
            all_runs += 1
            all_images += len(validated_paths)

        for distance in EXPECTED_DISTANCES:
            required = {"reference_msaa4"} | {
                f"{geometry}_{mode}" for geometry in GEOMETRIES for mode in MODES
            }
            missing = required - {arm for d, arm in runs if d == distance}
            if missing:
                raise ValueError(f"Missing arms for {asset['asset']} {distance}: {sorted(missing)}")
            hashes = camera_by_distance.get(distance, set())
            if len(hashes) != 1:
                raise ValueError(f"Camera mismatch for {asset['asset']} at {distance}: {hashes}")

        per_arm = {
            f"{geometry}_{mode}": {"total": 0.0, "inside": 0.0, "outside": 0.0,
                                    "xor_pixels": 0, "pixels": 0}
            for geometry in GEOMETRIES for mode in MODES
        }
        view_rows = []
        for distance in EXPECTED_DISTANCES:
            reference_paths = runs[(distance, "reference_msaa4")]
            for geometry in GEOMETRIES:
                for mode in MODES:
                    arm = f"{geometry}_{mode}"
                    for view_index, reference_path in enumerate(reference_paths):
                        reference = load_rgb(reference_path)
                        candidate_path = runs[(distance, arm)][view_index]
                        candidate = load_rgb(candidate_path)
                        stats = image_stats(reference, candidate)
                        item = per_arm[arm]
                        item["total"] += stats["total_squared_linear_luminance_error"]
                        item["inside"] += stats["xor_squared_error"]
                        item["outside"] += stats["non_xor_squared_error"]
                        item["xor_pixels"] += stats["xor_pixel_count"]
                        item["pixels"] += WIDTH * HEIGHT
                        view_rows.append({"distance": distance, "view": view_index,
                                          "geometry": geometry, "mode": mode, **stats})

        summary = {}
        for arm, item in per_arm.items():
            summary[arm] = {
                "total_squared_linear_luminance_error": item["total"],
                "xor_squared_error": item["inside"],
                "non_xor_squared_error": item["outside"],
                "xor_pixel_fraction": item["xor_pixels"] / item["pixels"],
                "xor_error_share": item["inside"] / item["total"] if item["total"] else None,
            }
        for geometry in GEOMETRIES:
            summary[f"{geometry}_fsr1_minus_msaa4_xor_error_share"] = (
                summary[f"{geometry}_fsr1"]["xor_error_share"] -
                summary[f"{geometry}_msaa4"]["xor_error_share"]
            )
        assets.append({"asset": asset["asset"], "group": asset["group"],
                       "source_faces": asset["source_faces"],
                       "candidate_faces": asset["candidate_faces"],
                       "summary": summary, "views": view_rows})

    if all_runs != audit.get("renderer_run_count") or all_images != audit.get("image_count"):
        raise ValueError(f"Audited input count mismatch: runs={all_runs}, images={all_images}")

    aggregate = {}
    for geometry in GEOMETRIES:
        for mode in MODES:
            for field in ("xor_pixel_fraction", "xor_error_share"):
                key = f"{geometry}_{mode}_{field}"
                aggregate[key] = bootstrap_group_mean(
                    [{"group": row["group"], "value": row["summary"][f"{geometry}_{mode}"][field]}
                     for row in assets], "value")
        key = f"{geometry}_fsr1_minus_msaa4_xor_error_share"
        aggregate[key] = bootstrap_group_mean(
            [{"group": row["group"], "value": row["summary"][key]} for row in assets], "value")

    result = {
        "schema": 1,
        "status": "complete_posthoc_diagnostic",
        "scope": "post-hoc spatial attribution on reused 21-model Iris Xe development cohort",
        "protocol": "FILAMENT_FSR1_SILHOUETTE_ATTRIBUTION_IRIS_XE_PROTOCOL_20261129",
        "input_receipt_sha256": receipt_sha,
        "input_audit_sha256": digest(audit_path),
        "input_manifest_sha256": receipt["manifest_sha256"],
        "analysis_script_sha256": digest(Path(__file__)),
        "protocol_sha256": digest(Path(__file__).with_name(
            "FILAMENT_FSR1_SILHOUETTE_ATTRIBUTION_IRIS_XE_PROTOCOL_20261129.md")),
        "raw_root": str(raw_root),
        "input_renderer": {
            "device": receipt["expected_device_substring"],
            "renderer_api": receipt["renderer_api"],
            "feature_level": receipt["feature_level"],
            "bench_sha256": receipt["bench_sha256"],
        },
        "analysis_environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pillow": importlib.metadata.version("Pillow"),
        },
        "counts": {"assets": len(assets), "source_groups": len(group_names),
                   "renderer_runs_hash_checked": all_runs,
                   "images_hash_checked": all_images, "views_per_asset": 24},
        "definition": {
            "reference": "full source, 640x360, 4x MSAA",
            "candidate_modes": {"msaa4": "full-resolution 4x MSAA",
                                "fsr1": "320x180 4x MSAA plus Filament FSR1 EASU+RCAS"},
            "luminance": "Rec.709 linear luminance after decoding sRGB PNG values",
            "coverage": "max(sRGB RGB) > 8/255",
            "xor_error_share": "sum squared luminance error at XOR pixels / total squared luminance error; pool 24 view-distance pairs within each asset",
            "uncertainty_unit": "source-family group after averaging assets within each group",
            "bootstrap_seed": BOOTSTRAP_SEED,
            "bootstrap_samples": BOOTSTRAP_SAMPLES,
        },
        "limitations": [
            "Post-hoc reuse of the already-scored development cohort; not confirmation data.",
            "XOR attribution is a diagnostic definition, not a perceptual metric or human preference.",
            "No optimization, equal-time, mobile, temporal, or power result is measured.",
            "The current screen's FSR candidate geometry is fixed; this does not test whether a new method can exploit any residual error.",
        ],
        "assets": assets,
        "aggregate": aggregate,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n",
                        encoding="utf-8", newline="\n")
    print(f"Wrote {out_path}: {all_images} hashes verified, {len(assets)} assets, "
          f"{len(group_names)} source groups")


if __name__ == "__main__":
    main()

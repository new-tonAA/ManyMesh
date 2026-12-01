#!/usr/bin/env python3
"""Capture and score the operator-floor decomposition on the reused cohort.

Frozen by tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_PROTOCOL_20261201.md.
Renders the full-detail source, its half-resolution FSR1 version, and six
equal-face / operator arms in one session with one pinned binary, then reports
the exact MSE decomposition MSE_total = MSE_floor + MSE_lod + cross.
"""

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
from pathlib import Path
import subprocess
import time

import numpy as np
from PIL import Image
from flip_evaluator import evaluate as flip_evaluate
from skimage.metrics import structural_similarity


EXPECTED_BENCH_SHA256 = "23276d04682183694f5e26a3e8edf8ad4aa757ca82f2e8901d64b35e620fbc14"
EXPECTED_BENCH_SOURCE_SHA256 = "19bcb6d99ecc9de3ef5e03853e784aa4a4def587a760bbc79c229488f5a8414f"
EXPECTED_DEVICE = "D3D12 (Intel(R) Iris(R) Xe Graphics)"

ARMS = (
    "reference_full",
    "reference_fsr1",
    "manymesh_msaa4", "qem_msaa4", "meshoptimizer_msaa4",
    "manymesh_fsr1", "qem_fsr1", "meshoptimizer_fsr1",
)
ARM_FILES = {
    "reference_full": "reference.obj",
    "reference_fsr1": "reference.obj",
    "manymesh_msaa4": "manymesh.obj",
    "qem_msaa4": "qem_preserve_border.obj",
    "meshoptimizer_msaa4": "meshoptimizer_lock_border.obj",
    "manymesh_fsr1": "manymesh.obj",
    "qem_fsr1": "qem_preserve_border.obj",
    "meshoptimizer_fsr1": "meshoptimizer_lock_border.obj",
}
GEOMETRIES = ("manymesh", "qem", "meshoptimizer")
DISTANCES = (3.3, 5.2)
VIEWS = 12
WIDTH, HEIGHT = 640, 360


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def read_obj(path):
    positions = []
    face_count = 0
    with Path(path).open("r", encoding="utf-8", errors="strict") as stream:
        for line in stream:
            if line.startswith("v "):
                fields = line.split()
                positions.append((float(fields[1]), float(fields[2]), float(fields[3])))
            elif line.startswith("f "):
                face_count += 1
    if not positions or not face_count:
        raise ValueError(f"OBJ has no vertices or faces: {path}")
    points = np.asarray(positions, dtype=np.float64)
    low, high = points.min(axis=0), points.max(axis=0)
    center = 0.5 * (low + high)
    radius = 0.5 * np.linalg.norm(high - low)
    if not np.isfinite(radius) or radius <= 0:
        raise ValueError(f"Invalid source radius in {path}")
    return center, radius, face_count


def camera_for(center, radius, distance_scale):
    direction = np.asarray((0.8, 0.55, 1.8), dtype=np.float64)
    direction /= np.linalg.norm(direction)
    target = center
    eye = center + direction * (radius * distance_scale)
    fmt = lambda values: ",".join(f"{value:.9g}" for value in values)
    return fmt(eye), fmt(target)


def image_array(path):
    with Image.open(path) as image:
        if image.size != (WIDTH, HEIGHT):
            raise ValueError(f"Wrong output dimensions {image.size}: {path}")
        if image.mode not in ("RGB", "RGBA"):
            raise ValueError(f"Unexpected image mode {image.mode}: {path}")
        image.verify()
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0


def psnr(mse):
    return 120.0 if mse == 0.0 else float(10.0 * np.log10(1.0 / mse))


def pair_metrics(reference_path, candidate_path, with_flip=True):
    ref = image_array(reference_path)
    got = image_array(candidate_path)
    diff = ref - got
    mse = float(np.mean(diff * diff))
    _, ssim_map = structural_similarity(
        ref, got, channel_axis=2, data_range=1.0, full=True)
    ref_mask = np.max(ref, axis=2) > (8.0 / 255.0)
    got_mask = np.max(got, axis=2) > (8.0 / 255.0)
    record = {
        "mse": mse,
        "psnr_db": psnr(mse),
        "ssim": float(ssim_map.mean()),
        "silhouette_xor_fraction": float(np.mean(ref_mask != got_mask)),
    }
    if with_flip:
        _, flip_mean, _ = flip_evaluate(
            str(reference_path), str(candidate_path), "LDR", inputsRGB=True,
            applyMagma=False, computeMeanError=True, parameters={"ppd": 67.0})
        record["ldr_flip"] = float(flip_mean)
    else:
        record["ldr_flip"] = None
    return record


def decomposition(reference_full, reference_fsr1, candidate_fsr1):
    total = image_array(reference_full)
    floor_image = image_array(reference_fsr1)
    candidate = image_array(candidate_fsr1)
    e_floor = floor_image - total
    e_lod = candidate - floor_image
    mse_floor = float(np.mean(e_floor * e_floor))
    mse_lod = float(np.mean(e_lod * e_lod))
    cross = float(2.0 * np.mean(e_floor * e_lod))
    mse_total = float(np.mean((e_floor + e_lod) * (e_floor + e_lod)))
    return {
        "mse_total": mse_total,
        "mse_floor": mse_floor,
        "mse_lod": mse_lod,
        "cross": cross,
        "cross_over_floor_plus_lod": cross / (mse_floor + mse_lod),
        "psnr_total": psnr(mse_total),
        "psnr_floor": psnr(mse_floor),
        "psnr_lod": psnr(mse_lod),
    }


def group_bootstrap(rows, field, seed=20261201, samples=20000, floor=None):
    by_group = {}
    for row in rows:
        by_group.setdefault(row["group"], []).append(row[field])
    values = np.asarray([np.mean(group) for group in by_group.values()], dtype=np.float64)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(values), size=(samples, len(values)))
    means = values[draws].mean(axis=1)
    return {
        "group_count": int(len(values)),
        "mean": float(values.mean()),
        "ci95_percentile": [float(np.quantile(means, 0.025)),
                            float(np.quantile(means, 0.975))],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--bench", type=Path, required=True)
    parser.add_argument("--bench-source", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--bound-receipt", type=Path, required=True,
                        help="Prior FSR1 score receipt used for the reproduction check")
    parser.add_argument("--api", choices=("vulkan", "opengl"), default="opengl")
    parser.add_argument("--feature-level", type=int)
    parser.add_argument("--working-directory", type=Path, default=Path("/root/ManyMesh-current"))
    parser.add_argument("--assets-path", type=Path)
    parser.add_argument("--expected-device", default=EXPECTED_DEVICE)
    parser.add_argument("--limit-assets", type=int, default=None,
                        help="Smoke-only truncation; recorded in the receipt and must be unset "
                             "for a protocol run")
    args = parser.parse_args()

    data_root = args.data_root.resolve()
    manifest_path = args.manifest.resolve()
    bench = args.bench.resolve()
    source_path = args.bench_source.resolve()
    raw_root = args.raw_dir.resolve()
    receipt_path = args.receipt.resolve()
    bound_path = args.bound_receipt.resolve()
    working_directory = args.working_directory.resolve()
    assets_path = args.assets_path.resolve() if args.assets_path else None
    if raw_root.exists() and any(raw_root.iterdir()):
        raise FileExistsError(f"Refusing to overwrite nonempty raw directory: {raw_root}")
    if receipt_path.exists():
        raise FileExistsError(f"Refusing to overwrite receipt: {receipt_path}")
    if not bench.is_file() or not manifest_path.is_file():
        raise FileNotFoundError("Missing renderer binary or frozen cohort manifest")
    if digest(bench) != EXPECTED_BENCH_SHA256:
        raise ValueError("Benchmark executable hash differs from the frozen protocol")
    if digest(source_path) != EXPECTED_BENCH_SOURCE_SHA256:
        raise ValueError("Benchmark source hash differs from the frozen protocol")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "frozen before image scoring" or manifest.get("quality_scored"):
        raise ValueError("Expected the frozen, already-used development cohort")
    bound = json.loads(bound_path.read_text(encoding="utf-8"))
    bound_views = {}
    for asset in bound["assets"]:
        for row in asset["per_view_metrics"]:
            bound_views[(row["asset"], float(row["distance"]), int(row["view"]),
                         row["geometry"], row["mode"])] = row

    receipt = {
        "schema": 1,
        "status": "running",
        "protocol": "tools/mmtrain/OPERATOR_FLOOR_DECOMPOSITION_PROTOCOL_20261201.md",
        "cohort_role": "reused development; not independent confirmation",
        "manifest": str(manifest_path),
        "manifest_sha256": digest(manifest_path),
        "runner_sha256": digest(Path(__file__)),
        "bench": str(bench),
        "bench_sha256": digest(bench),
        "bench_source": str(source_path),
        "bench_source_sha256": digest(source_path),
        "bound_receipt": str(bound_path),
        "bound_receipt_sha256": digest(bound_path),
        "renderer_api": args.api,
        "feature_level": args.feature_level,
        "working_directory": str(working_directory),
        "assets_path": str(assets_path) if assets_path else None,
        "expected_device_substring": args.expected_device,
        "environment": {key: os.environ.get(key) for key in
                        ("GALLIUM_DRIVER", "LD_PRELOAD")},
        "source_revision": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parents[2],
            check=True, text=True, stdout=subprocess.PIPE).stdout.strip(),
        "python": platform.python_version(),
        "packages": {name: importlib.metadata.version(name) for name in
                     ("numpy", "Pillow", "scikit-image", "flip-evaluator")},
        "protocol_definition": {
            "output": [WIDTH, HEIGHT], "views_per_distance": VIEWS,
            "distance_scales_of_source_half_diagonal": list(DISTANCES),
            "msaa_samples": 4, "fsr_scale": 0.5,
            "arms": list(ARMS),
            "limit_assets": args.limit_assets,
            "metric_reference": "full-source output-resolution 4x-MSAA render",
            "operator_consistent_reference": "full-source half-resolution 4x-MSAA + FSR1 render",
            "decomposition": "MSE_total = MSE_floor + MSE_lod + 2*mean(e_floor*e_lod)",
            "bootstrap_seed": 20261201,
        },
        "assets": [],
    }
    write_json(receipt_path, receipt)
    asset_raw = {}

    for asset_index, (slug, asset) in enumerate(manifest["assets"].items(), 1):
        if args.limit_assets is not None and asset_index > args.limit_assets:
            break
        geom_dir = (data_root / asset["geometry_dir"]).resolve()
        expected_hashes = asset["frozen_exports"]["obj_exports_sha256"]
        for filename, expected in expected_hashes.items():
            path = geom_dir / filename
            if digest(path) != expected:
                raise ValueError(f"Frozen export hash mismatch: {slug}/{filename}")

        files = {arm: geom_dir / name for arm, name in ARM_FILES.items()}
        center, radius, source_faces = read_obj(files["reference_full"])
        if source_faces != asset["source_faces"]:
            raise ValueError(f"Source face count mismatch: {slug}")
        for arm in ARMS:
            _, _, faces = read_obj(files[arm])
            expected_faces = (asset["source_faces"] if "reference" in arm
                              else asset["control_faces"])
            if faces != expected_faces:
                raise ValueError(f"Face count mismatch: {slug}/{arm}: {faces} != {expected_faces}")

        item = {
            "asset": slug,
            "class": asset["class"],
            "group": asset.get("uncertainty_group", slug),
            "source_sha256": asset["source_sha256"],
            "source_faces": source_faces,
            "candidate_faces": asset["control_faces"],
            "geometry_inputs": {arm: {"path": str(path), "sha256": digest(path)}
                                for arm, path in files.items()},
            "runs": [],
        }
        model_dir = raw_root / slug
        arm_paths = {}

        for distance in DISTANCES:
            eye, target = camera_for(center, radius, distance)
            distance_dir = model_dir / f"distance_{distance:.1f}r"
            for arm in ARMS:
                arm_dir = distance_dir / arm
                arm_dir.mkdir(parents=True, exist_ok=True)
                image_base = arm_dir / "frame.png"
                camera_file = arm_dir / "cameras.txt"
                command = [str(bench), "--headless", f"--api={args.api}",
                           "--window-size", f"{WIDTH}x{HEIGHT}",
                           "--fixed-timestep", "0.0166667", "--out", str(image_base),
                           "--eye", eye, "--target", target,
                           "--warmup", "0", "--measure", "1", "--views", str(VIEWS),
                           "--camera-out", str(camera_file), "--no-shadows", "--msaa", "4"]
                if args.feature_level is not None:
                    command.extend(("--feature-level", str(args.feature_level)))
                if assets_path is not None:
                    command.extend(("--assets-path", str(assets_path)))
                if arm.endswith("fsr1"):
                    command.append("--fsr-upscale")
                command.append(str(files[arm]))
                started = time.perf_counter()
                result = subprocess.run(command, cwd=working_directory, text=True,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        timeout=1800)
                elapsed = time.perf_counter() - started
                log_path = arm_dir / "run.log"
                log_path.write_text(result.stdout, encoding="utf-8", newline="\n")
                if result.returncode != 0:
                    item["runs"].append({"distance": distance, "arm": arm,
                                         "status": "failed", "command": command,
                                         "elapsed_seconds": elapsed,
                                         "log_sha256": digest(log_path)})
                    receipt["assets"].append(item)
                    write_json(receipt_path, receipt)
                    raise RuntimeError(f"mm_bench failed for {slug}/{distance}/{arm}: "
                                       f"{result.stdout[-3000:]}")
                if args.expected_device and args.expected_device not in result.stdout:
                    raise RuntimeError(
                        f"Expected device {args.expected_device!r} was not reported for "
                        f"{slug}/{distance}/{arm}: {result.stdout[-3000:]}")
                image_paths = [arm_dir / f"frame_v{view:02d}.png" for view in range(VIEWS)]
                if not all(path.is_file() for path in image_paths):
                    raise FileNotFoundError(f"Missing captures for {slug}/{arm}")
                item["runs"].append({
                    "distance": distance, "arm": arm, "status": "complete",
                    "command": command, "elapsed_seconds": elapsed,
                    "camera_sha256": digest(camera_file),
                    "device_lines": [line.strip() for line in result.stdout.splitlines()
                                     if "D3D12 (" in line or "Feature level:" in line],
                    "log_sha256": digest(log_path),
                    "images": [{"path": str(path), "sha256": digest(path)}
                               for path in image_paths],
                })
                arm_paths[(distance, arm)] = image_paths
                print(f"[{asset_index}/{len(manifest['assets'])}] {slug} "
                      f"distance={distance:.1f}r arm={arm} {elapsed:.2f}s", flush=True)

            camera_hashes = {run["camera_sha256"] for run in item["runs"]
                             if run.get("distance") == distance and run.get("status") == "complete"}
            if len(camera_hashes) != 1:
                raise ValueError(f"Camera manifests differ across arms: {slug}/{distance}")

        rows = []
        for distance in DISTANCES:
            reference_full = arm_paths[(distance, "reference_full")]
            reference_fsr1 = arm_paths[(distance, "reference_fsr1")]
            for view in range(VIEWS):
                ref_full = reference_full[view]
                ref_fsr = reference_fsr1[view]
                row = {
                    "asset": slug, "group": item["group"], "distance": distance,
                    "view": view,
                    "floor": pair_metrics(ref_full, ref_fsr, with_flip=True),
                }
                for geometry in GEOMETRIES:
                    row[f"native_{geometry}"] = pair_metrics(
                        ref_full, arm_paths[(distance, f"{geometry}_msaa4")][view])
                    row[f"standard_{geometry}"] = pair_metrics(
                        ref_full, arm_paths[(distance, f"{geometry}_fsr1")][view])
                    row[f"consistent_{geometry}"] = pair_metrics(
                        ref_fsr, arm_paths[(distance, f"{geometry}_fsr1")][view])
                    row[f"decomposition_{geometry}"] = decomposition(
                        ref_full, ref_fsr, arm_paths[(distance, f"{geometry}_fsr1")][view])
                rows.append(row)
            print(f"  scored {slug} distance={distance:.1f}r", flush=True)

        item["per_view"] = rows
        item["metrics"] = {}
        for distance in DISTANCES:
            subset = [row for row in rows if row["distance"] == distance]
            entry = {"floor": {
                key: float(np.mean([row["floor"][key] for row in subset]))
                for key in ("mse", "psnr_db", "ssim", "ldr_flip",
                            "silhouette_xor_fraction")}}
            for geometry in GEOMETRIES:
                for kind in ("native", "standard", "consistent"):
                    entry[f"{kind}_{geometry}"] = {
                        key: float(np.mean([row[f"{kind}_{geometry}"][key] for row in subset]))
                        for key in ("mse", "psnr_db", "ssim", "ldr_flip",
                                    "silhouette_xor_fraction")}
                entry[f"decomposition_{geometry}"] = {
                    key: float(np.mean([row[f"decomposition_{geometry}"][key]
                                        for row in subset]))
                    for key in ("mse_total", "mse_floor", "mse_lod", "cross",
                                "cross_over_floor_plus_lod", "psnr_total",
                                "psnr_floor", "psnr_lod")}
            item["metrics"][f"{distance:.1f}r"] = entry
        item["status"] = "scored"
        item["per_view_sha256"] = hashlib.sha256(
            json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        asset_raw[slug] = item
        receipt["assets"].append(item)
        write_json(receipt_path, receipt)

    assets = list(asset_raw.values())

    # Reproduction check against the bound prior receipt (standard FSR1 arms).
    repro = {"pairs": 0, "max_abs_diff_db": 0.0, "mean_abs_diff_db": 0.0,
             "per_arm": {}}
    diffs = []
    for item in assets:
        for row in item["per_view"]:
            for geometry in GEOMETRIES:
                key = (item["asset"], float(row["distance"]), int(row["view"]),
                       geometry, "halfres_fsr1")
                prior = bound_views.get(key)
                if prior is None:
                    continue
                delta = abs(row[f"standard_{geometry}"]["psnr_db"] - prior["psnr_db"])
                diffs.append(delta)
                repro["per_arm"].setdefault(geometry, []).append(delta)
    if diffs:
        repro["pairs"] = len(diffs)
        repro["max_abs_diff_db"] = float(np.max(diffs))
        repro["mean_abs_diff_db"] = float(np.mean(diffs))
        repro["per_arm_mean_abs_diff_db"] = {
            key: float(np.mean(value)) for key, value in repro["per_arm"].items()}
        repro["status"] = ("pass" if repro["mean_abs_diff_db"] <= 0.25
                           and repro["max_abs_diff_db"] <= 1.0 else "cross_build_mismatch")
    else:
        repro["status"] = "no_overlap"
    receipt["reproduction"] = repro

    # Per-asset aggregation over both distances and all views.
    asset_rows = []
    for item in assets:
        rows = item["per_view"]
        entry = {"asset": item["asset"], "group": item["group"]}
        n = len(rows)
        for geometry in GEOMETRIES:
            dec = {key: float(np.mean([row[f"decomposition_{geometry}"][key]
                                       for row in rows]))
                   for key in ("mse_total", "mse_floor", "mse_lod", "cross",
                               "cross_over_floor_plus_lod")}
            entry[geometry] = dec
            entry[geometry]["ratio_floor_over_lod"] = (
                dec["mse_floor"] / dec["mse_lod"] if dec["mse_lod"] > 0 else float("inf"))
            entry[geometry]["native_psnr_db"] = float(np.mean(
                [row[f"native_{geometry}"]["psnr_db"] for row in rows]))
            entry[geometry]["standard_psnr_db"] = float(np.mean(
                [row[f"standard_{geometry}"]["psnr_db"] for row in rows]))
            entry[geometry]["consistent_psnr_db"] = float(np.mean(
                [row[f"consistent_{geometry}"]["psnr_db"] for row in rows]))
            entry[geometry]["native_ldr_flip"] = float(np.mean(
                [row[f"native_{geometry}"]["ldr_flip"] for row in rows]))
            entry[geometry]["standard_ldr_flip"] = float(np.mean(
                [row[f"standard_{geometry}"]["ldr_flip"] for row in rows]))
            entry[geometry]["consistent_ldr_flip"] = float(np.mean(
                [row[f"consistent_{geometry}"]["ldr_flip"] for row in rows]))
        asset_rows.append(entry)
    receipt["per_asset"] = asset_rows

    # H1: floor dominance.
    ratios = []
    for entry in asset_rows:
        ratios.append(float(np.median([entry[g]["ratio_floor_over_lod"]
                                       for g in GEOMETRIES])))
    ratio_rows = [{"asset": entry["asset"], "group": entry["group"], "value": ratio}
                  for entry, ratio in zip(asset_rows, ratios)]
    h1 = {
        "field": "median over geometries of MSE_floor / MSE_lod, per asset",
        "bootstrap": group_bootstrap(ratio_rows, "value"),
        "min": float(np.min(ratios)),
        "median": float(np.median(ratios)),
        "max": float(np.max(ratios)),
        "assets_over_3": int(sum(1 for value in ratios if value > 3.0)),
        "assets_over_10": int(sum(1 for value in ratios if value > 10.0)),
        "asset_count": len(ratios),
    }
    h1["pass"] = bool(h1["median"] >= 10.0 and h1["assets_over_3"] >= 18)

    # H2: signal preservation, and the compression factor per geometry pair.
    pair_rows = []
    for a, b in (("manymesh", "qem"), ("manymesh", "meshoptimizer"),
                 ("qem", "meshoptimizer")):
        native = []
        standard = []
        consistent = []
        for entry in asset_rows:
            native.append(entry[a]["native_psnr_db"] - entry[b]["native_psnr_db"])
            standard.append(entry[a]["standard_psnr_db"] - entry[b]["standard_psnr_db"])
            consistent.append(entry[a]["consistent_psnr_db"] - entry[b]["consistent_psnr_db"])
        native = np.asarray(native)
        standard = np.asarray(standard)
        consistent = np.asarray(consistent)
        native_abs = float(np.mean(np.abs(native)))
        consistent_abs = float(np.mean(np.abs(consistent)))
        pair_rows.append({
            "pair": f"{a}_minus_{b}",
            "native_mean_db": float(np.mean(native)),
            "standard_mean_db": float(np.mean(standard)),
            "consistent_mean_db": float(np.mean(consistent)),
            "mean_abs_native_db": native_abs,
            "mean_abs_standard_db": float(np.mean(np.abs(standard))),
            "mean_abs_consistent_db": consistent_abs,
            "compression_standard_over_native": (
                float(np.mean(np.abs(standard))) / native_abs if native_abs > 0 else None),
            "preservation_consistent_over_native": (
                consistent_abs / native_abs if native_abs > 0 else None),
            "sign_agreement_consistent_native": float(np.mean(
                np.sign(consistent) == np.sign(native))),
        })
    h2 = {
        "pairs": pair_rows,
        "pass": bool(all(row["preservation_consistent_over_native"] is not None
                         and row["preservation_consistent_over_native"] >= 0.5
                         for row in pair_rows)),
    }

    receipt["decomposition_summary"] = {
        "floor_mean_by_asset": group_bootstrap(
            [{"group": entry["group"],
              "value": float(np.mean([entry[g]["mse_floor"] for g in GEOMETRIES]))}
             for entry in asset_rows], "value"),
        "lod_mean_by_asset": group_bootstrap(
            [{"group": entry["group"],
              "value": float(np.mean([entry[g]["mse_lod"] for g in GEOMETRIES]))}
             for entry in asset_rows], "value"),
        "cross_share": group_bootstrap(
            [{"group": entry["group"],
              "value": float(np.mean([entry[g]["cross_over_floor_plus_lod"]
                                      for g in GEOMETRIES]))}
             for entry in asset_rows], "value"),
    }
    receipt["h1_floor_dominance"] = h1
    receipt["h2_signal_preservation"] = h2
    receipt["status"] = "complete"
    receipt["decision"] = {
        "h1_pass": h1["pass"],
        "h2_pass": h2["pass"],
        "next_gate": ("re-target toward base cut quality; close operator-destroys-signal reading"
                      if h1["pass"] and h2["pass"] else
                      "freeze conditional operator-consistent derivative study (E2)"
                      if h1["pass"] else "close operator-floor mechanism"),
    }
    receipt["device_scope"] = "OpenGL over WSLg D3D12; image quality only"
    write_json(receipt_path, receipt)
    print(f"complete: {len(assets)} assets, H1={h1['pass']}, H2={h2['pass']}", flush=True)


if __name__ == "__main__":
    main()

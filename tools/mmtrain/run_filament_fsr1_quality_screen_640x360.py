#!/usr/bin/env python3
"""Capture and score the frozen Filament FSR1 geometry-ranking preflight."""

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


ARMS = (
    "reference_msaa4",
    "manymesh_msaa4", "qem_msaa4", "meshoptimizer_msaa4",
    "manymesh_fsr1", "qem_fsr1", "meshoptimizer_fsr1",
)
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


def source_manifest():
    """Hash the benchmark and Filament FSR implementation used by this capture."""
    repo_root = Path(__file__).resolve().parents[2]
    relative_paths = [Path("samples/mm_bench.cpp"), Path("filament/src/fsr.cpp")]
    fsr_dir = repo_root / "filament/src/materials/fsr"
    relative_paths.extend(path.relative_to(repo_root) for path in sorted(fsr_dir.rglob("*"))
                          if path.is_file())
    return {
        path.as_posix(): digest(repo_root / path)
        for path in relative_paths
    }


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


def image_rgb(path):
    with Image.open(path) as image:
        if image.size != (WIDTH, HEIGHT):
            raise ValueError(f"Wrong output dimensions {image.size}: {path}")
        image.verify()
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0


def metric_pair(reference_path, candidate_path):
    ref = image_rgb(reference_path)
    got = image_rgb(candidate_path)
    diff = ref - got
    mse = float(np.mean(diff * diff))
    _, ssim_map = structural_similarity(
        ref, got, channel_axis=2, data_range=1.0, full=True)
    _, flip_mean, _ = flip_evaluate(
        str(reference_path), str(candidate_path), "LDR", inputsRGB=True,
        applyMagma=False, computeMeanError=True, parameters={"ppd": 67.0})
    ref_mask = np.max(ref, axis=2) > (8.0 / 255.0)
    got_mask = np.max(got, axis=2) > (8.0 / 255.0)
    return {
        "mse": mse,
        "psnr_db": 120.0 if mse == 0 else float(10.0 * np.log10(1.0 / mse)),
        "ssim": float(ssim_map.mean()),
        "ldr_flip": float(flip_mean),
        "silhouette_xor_fraction": float(np.mean(ref_mask != got_mask)),
    }


def group_bootstrap(asset_rows, field, seed=20261128, samples=20000):
    by_group = {}
    for row in asset_rows:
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


def metric_difference(a, b):
    return {key: float(a[key] - b[key]) for key in a}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--bench", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--api", choices=("vulkan", "opengl"), default="vulkan")
    parser.add_argument("--feature-level", type=int)
    parser.add_argument("--working-directory", type=Path, default=Path("/root/ManyMesh"))
    parser.add_argument("--assets-path", type=Path)
    parser.add_argument("--expected-device", type=str)
    args = parser.parse_args()

    data_root = args.data_root.resolve()
    manifest_path = args.manifest.resolve()
    bench = args.bench.resolve()
    raw_root = args.raw_dir.resolve()
    receipt_path = args.receipt.resolve()
    working_directory = args.working_directory.resolve()
    assets_path = args.assets_path.resolve() if args.assets_path else None
    if raw_root.exists() and any(raw_root.iterdir()):
        raise FileExistsError(f"Refusing to overwrite nonempty raw directory: {raw_root}")
    if receipt_path.exists():
        raise FileExistsError(f"Refusing to overwrite receipt: {receipt_path}")
    if not bench.is_file() or not manifest_path.is_file():
        raise FileNotFoundError("Missing renderer binary or frozen cohort manifest")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "frozen before image scoring" or manifest.get("quality_scored"):
        raise ValueError("Expected the existing frozen, already-used development cohort")
    manifest_sha = digest(manifest_path)
    receipt = {
        "schema": 1,
        "status": "running",
        "cohort_role": "reused development; not independent confirmation",
        "manifest": str(manifest_path),
        "manifest_sha256": manifest_sha,
        "runner_sha256": digest(Path(__file__)),
        "bench": str(bench),
        "bench_sha256": digest(bench),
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
        "source_files_sha256": source_manifest(),
        "python": platform.python_version(),
        "packages": {name: importlib.metadata.version(name) for name in
                     ("numpy", "Pillow", "scikit-image", "flip-evaluator")},
        "protocol": {
            "output": [WIDTH, HEIGHT], "views_per_distance": VIEWS,
            "distance_scales_of_source_half_diagonal": list(DISTANCES),
            "msaa_samples": 4, "fsr_scale": 0.5,
            "arms": list(ARMS), "metrics": ["psnr_db", "ssim", "ldr_flip",
                                             "silhouette_xor_fraction"],
            "silhouette_threshold": 8.0 / 255.0,
            "metric_reference": "full-source output-resolution 4x-MSAA render",
        },
        "assets": [],
    }
    write_json(receipt_path, receipt)
    asset_raw = {}

    for asset_index, (slug, asset) in enumerate(manifest["assets"].items(), 1):
        geom_dir = (data_root / asset["geometry_dir"]).resolve()
        expected_hashes = asset["frozen_exports"]["obj_exports_sha256"]
        files = {
            "reference_msaa4": geom_dir / "reference.obj",
            "manymesh_msaa4": geom_dir / "manymesh.obj",
            "qem_msaa4": geom_dir / "qem_preserve_border.obj",
            "meshoptimizer_msaa4": geom_dir / "meshoptimizer_lock_border.obj",
            "manymesh_fsr1": geom_dir / "manymesh.obj",
            "qem_fsr1": geom_dir / "qem_preserve_border.obj",
            "meshoptimizer_fsr1": geom_dir / "meshoptimizer_lock_border.obj",
        }
        for filename, expected in expected_hashes.items():
            path = geom_dir / filename
            if digest(path) != expected:
                raise ValueError(f"Frozen export hash mismatch: {slug}/{filename}")
        center, radius, source_faces = read_obj(files["reference_msaa4"])
        for arm in ARMS:
            _, _, faces = read_obj(files[arm])
            expected_faces = (asset["source_faces"] if arm == "reference_msaa4"
                              else asset["control_faces"])
            if faces != expected_faces:
                raise ValueError(f"Face count mismatch: {slug}/{arm}: {faces} != {expected_faces}")
        if source_faces != asset["source_faces"]:
            raise ValueError(f"Source face count mismatch: {slug}")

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
        metric_cache = {}

        for distance_index, distance in enumerate(DISTANCES):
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
                camera_sha = digest(camera_file)
                image_paths = [arm_dir / f"frame_v{view:02d}.png" for view in range(VIEWS)]
                if not all(path.is_file() for path in image_paths):
                    raise FileNotFoundError(f"Missing captures for {slug}/{arm}")
                for path in image_paths:
                    image_rgb(path)
                item["runs"].append({
                    "distance": distance, "arm": arm, "status": "complete",
                    "command": command, "elapsed_seconds": elapsed,
                    "camera_sha256": camera_sha,
                    "camera_file": str(camera_file),
                    "device_lines": [line.strip() for line in result.stdout.splitlines()
                                     if "D3D12 (" in line or "Feature level:" in line or
                                     "FEngine feature level:" in line],
                    "log_sha256": digest(log_path),
                    "images": [{"path": str(path), "sha256": digest(path)}
                               for path in image_paths],
                })
                metric_cache[(distance_index, arm)] = image_paths
                print(f"[{asset_index}/{len(manifest['assets'])}] {slug} "
                      f"distance={distance:.1f}r arm={arm} {elapsed:.2f}s", flush=True)

            camera_hashes = {run["camera_sha256"] for run in item["runs"]
                             if run.get("distance") == distance and run.get("status") == "complete"}
            if len(camera_hashes) != 1:
                raise ValueError(f"Camera manifests differ across arms: {slug}/{distance}")
            for geometry in GEOMETRIES:
                full_paths = metric_cache[(distance_index, f"{geometry}_msaa4")]
                fsr_paths = metric_cache[(distance_index, f"{geometry}_fsr1")]
                if all(digest(a) == digest(b) for a, b in zip(full_paths, fsr_paths)):
                    item["status"] = "invalid_reconstruction_arms_identical"
                    item["invalid_reason"] = (
                        f"All {VIEWS} {geometry} FSR1 and full-resolution MSAA captures "
                        "are byte-identical; the reconstruction path was not verified.")
                    receipt["assets"].append(item)
                    receipt["status"] = "invalid_capture_path"
                    receipt["invalid_reason"] = item["invalid_reason"]
                    write_json(receipt_path, receipt)
                    raise ValueError(item["invalid_reason"])

        rows = []
        for distance_index, distance in enumerate(DISTANCES):
            ref_paths = metric_cache[(distance_index, "reference_msaa4")]
            for geometry in GEOMETRIES:
                for mode, arm in (("fullres_msaa4", f"{geometry}_msaa4"),
                                  ("halfres_fsr1", f"{geometry}_fsr1")):
                    candidate_paths = metric_cache[(distance_index, arm)]
                    for view, (reference, candidate) in enumerate(zip(ref_paths, candidate_paths)):
                        rows.append({"asset": slug, "group": item["group"],
                                     "distance": distance, "view": view,
                                     "geometry": geometry, "mode": mode,
                                     **metric_pair(reference, candidate)})
        item["metrics_by_asset_arm"] = {}
        for geometry in GEOMETRIES:
            for mode in ("fullres_msaa4", "halfres_fsr1"):
                subset = [row for row in rows if row["geometry"] == geometry and row["mode"] == mode]
                item["metrics_by_asset_arm"][f"{geometry}_{mode}"] = {
                    "psnr_db": (120.0 if np.mean([row["mse"] for row in subset]) == 0 else
                                float(10.0 * np.log10(1.0 / np.mean(
                                    [row["mse"] for row in subset])))),
                    **{metric: float(np.mean([row[metric] for row in subset]))
                       for metric in ("ssim", "ldr_flip", "silhouette_xor_fraction")},
                }
        item["per_view_metrics"] = rows
        item["status"] = "scored"
        item["metrics_sha256"] = hashlib.sha256(
            json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        asset_raw[slug] = item
        receipt["assets"].append(item)
        write_json(receipt_path, receipt)

    comparisons = []
    metrics = ("psnr_db", "ssim", "ldr_flip", "silhouette_xor_fraction")
    assets = list(asset_raw.values())
    by_asset = {item["asset"]: item for item in assets}
    for control in ("qem", "meshoptimizer"):
        for metric in metrics:
            full = []
            fsr = []
            interaction = []
            for item in assets:
                values = item["metrics_by_asset_arm"]
                full.append({"asset": item["asset"], "group": item["group"],
                             "value": values[f"manymesh_fullres_msaa4"][metric] -
                                      values[f"{control}_fullres_msaa4"][metric]})
                fsr.append({"asset": item["asset"], "group": item["group"],
                            "value": values[f"manymesh_halfres_fsr1"][metric] -
                                     values[f"{control}_halfres_fsr1"][metric]})
                interaction.append({"asset": item["asset"], "group": item["group"],
                                    "value": fsr[-1]["value"] - full[-1]["value"]})
            comparisons.append({
                "comparison": f"manymesh_minus_{control}", "metric": metric,
                "fullres_msaa4": group_bootstrap(full, "value"),
                "halfres_fsr1": group_bootstrap(fsr, "value"),
                "operator_interaction_fsr_minus_fullres": group_bootstrap(interaction, "value"),
                "per_asset": {row["asset"]: row["value"] for row in fsr},
            })
    receipt["comparisons"] = comparisons
    receipt["status"] = "complete"
    receipt["device_scope"] = (
        "Vulkan llvmpipe software rendering; image quality only" if args.api == "vulkan"
        else "OpenGL rendering; image quality only; inspect per-run device lines")
    write_json(receipt_path, receipt)
    print(f"complete: {len(by_asset)} assets, {len(comparisons)} paired comparisons", flush=True)


if __name__ == "__main__":
    main()

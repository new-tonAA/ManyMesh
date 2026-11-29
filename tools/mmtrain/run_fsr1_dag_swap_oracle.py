#!/usr/bin/env python3
"""Render and score the frozen FSR1 equal-triangle DAG-swap oracle screen."""

import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import subprocess
import time
from datetime import datetime, timezone

import numpy as np
from PIL import Image
from flip_evaluator import evaluate as flip_evaluate
from skimage.metrics import structural_similarity


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def output(command, cwd=None):
    return subprocess.run(command, cwd=cwd, check=True, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.strip()


def load_rgb(path, width, height):
    with Image.open(path) as image:
        if image.size != (width, height):
            raise ValueError(f"Expected {width}x{height}, got {image.size}: {path}")
        return np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0


def metric_pair(reference_path, candidate_path, width, height):
    reference = load_rgb(reference_path, width, height)
    candidate = load_rgb(candidate_path, width, height)
    difference = reference - candidate
    mse = float(np.mean(difference * difference))
    _, ssim_map = structural_similarity(
        reference, candidate, channel_axis=2, data_range=1.0, full=True)
    _, flip_mean, _ = flip_evaluate(
        str(reference_path), str(candidate_path), "LDR", inputsRGB=True,
        applyMagma=False, computeMeanError=True, parameters={"ppd": 67.0})
    reference_mask = np.max(reference, axis=2) > (8.0 / 255.0)
    candidate_mask = np.max(candidate, axis=2) > (8.0 / 255.0)
    return {
        "mse": mse,
        "psnr_db": 120.0 if mse == 0 else float(10.0 * math.log10(1.0 / mse)),
        "ssim": float(ssim_map.mean()),
        "ldr_flip": float(flip_mean),
        "silhouette_xor_fraction": float(np.mean(reference_mask != candidate_mask)),
    }


def render(args):
    root = args.capture.resolve()
    geometry = json.loads((root / "geometry.json").read_text(encoding="utf-8"))
    renderer = args.bench.resolve()
    provenance = {
        "protocol": "FILAMENT_FSR1_DAG_SWAP_ORACLE_PROTOCOL_20261129",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "bench_path": str(renderer), "bench_sha256": digest(renderer),
        "source_checkout": "/root/ManyMesh",
        "source_commit": output(["git", "rev-parse", "HEAD"], "/root/ManyMesh"),
        "mm_bench_source_sha256": digest(Path("/root/ManyMesh/samples/mm_bench.cpp")),
        "mmgeo_source_sha256": digest(Path("/root/ManyMesh/tools/mmgeo/src/main.cpp")),
        "api": "vulkan", "width": geometry["width"], "height": geometry["height"],
        "msaa_samples": 4, "candidate_fsr": "Filament FSR1 EASU+RCAS, fixed half resolution",
        "reference": "source mesh, output resolution, 4x MSAA, no FSR",
        "views": [],
    }
    width, height = geometry["width"], geometry["height"]
    device_lines = set()
    for view_index, view in enumerate(geometry["views"]):
        directory = root / view["directory"]
        with (directory / "oracle.csv").open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        if not rows or rows[0]["stem"] != "oracle_reference":
            raise ValueError(f"Bad oracle manifest: {directory / 'oracle.csv'}")
        if len(rows) < 2 or rows[1]["stem"] != "oracle_baseline":
            raise ValueError(f"Missing baseline: {directory / 'oracle.csv'}")
        baseline_faces = int(rows[1]["triangles"])
        if any(int(row["triangles"]) != baseline_faces for row in rows[1:]):
            raise ValueError(f"Unequal candidate triangle budget: {directory / 'oracle.csv'}")

        camera_hash = None
        rendered = []
        for row in rows:
            stem = row["stem"]
            obj = directory / f"{stem}.obj"
            png = directory / f"{stem}.png"
            camera_file = directory / f"{stem}_camera.txt"
            log = directory / f"{stem}.log"
            expected_faces = int(row["triangles"])
            with obj.open(encoding="utf-8", errors="replace") as mesh:
                actual_faces = sum(line.startswith("f ") for line in mesh)
            if actual_faces != expected_faces:
                raise ValueError(f"Face count mismatch for {obj}: {actual_faces} != {expected_faces}")
            command = [
                str(renderer), "--headless", "--api=vulkan", "--window-size",
                f"{width}x{height}", "--fixed-timestep", "0.0166667", "--out", str(png),
                "--eye", view["eye"], "--target", view["target"], "--warmup", "0",
                "--measure", "1", "--camera-out", str(camera_file), "--no-shadows",
                "--msaa", "4",
            ]
            if stem != "oracle_reference":
                command.append("--fsr-upscale")
            command.append(str(obj))
            started = time.perf_counter()
            result = subprocess.run(command, cwd="/root/ManyMesh", text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    timeout=300)
            elapsed_seconds = time.perf_counter() - started
            log.write_text(result.stdout, encoding="utf-8", newline="\n")
            if result.returncode != 0 or not png.is_file():
                raise RuntimeError(f"mm_bench failed for {stem}: {result.stdout[-3000:]}")
            load_rgb(png, width, height)
            current_camera_hash = digest(camera_file)
            if camera_hash is not None and current_camera_hash != camera_hash:
                raise RuntimeError(f"Camera changed within candidate set: {directory}")
            camera_hash = current_camera_hash
            device_lines.update(line.strip() for line in result.stdout.splitlines()
                                if "Vulkan device driver:" in line)
            rendered.append({
                "stem": stem, "triangles": expected_faces,
                "command": command, "log_sha256": digest(log),
                "png_sha256": digest(png), "camera_sha256": current_camera_hash,
                "elapsed_seconds": elapsed_seconds,
            })

        # Verify that the FSR flag changed the same baseline geometry's output.
        activation = None
        if view_index % 8 == 0:
            baseline_obj = directory / "oracle_baseline.obj"
            baseline_fullres = directory / "oracle_baseline_fullres_msaa4.png"
            baseline_camera = directory / "oracle_baseline_fullres_msaa4_camera.txt"
            baseline_log = directory / "oracle_baseline_fullres_msaa4.log"
            command = [
                str(renderer), "--headless", "--api=vulkan", "--window-size",
                f"{width}x{height}", "--fixed-timestep", "0.0166667", "--out",
                str(baseline_fullres), "--eye", view["eye"], "--target", view["target"],
                "--warmup", "0", "--measure", "1", "--camera-out", str(baseline_camera),
                "--no-shadows", "--msaa", "4", str(baseline_obj),
            ]
            started = time.perf_counter()
            result = subprocess.run(command, cwd="/root/ManyMesh", text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    timeout=300)
            elapsed_seconds = time.perf_counter() - started
            baseline_log.write_text(result.stdout, encoding="utf-8", newline="\n")
            if result.returncode != 0 or not baseline_fullres.is_file():
                raise RuntimeError(f"FSR activation control failed: {result.stdout[-3000:]}")
            fsr_baseline = directory / "oracle_baseline.png"
            same = digest(fsr_baseline) == digest(baseline_fullres)
            activation = {
                "fsr_png_sha256": digest(fsr_baseline),
                "fullres_msaa_png_sha256": digest(baseline_fullres),
                "byte_identical": same,
                "control_command": command,
                "control_log_sha256": digest(baseline_log),
                "elapsed_seconds": elapsed_seconds,
            }
            if same:
                raise RuntimeError(f"FSR and full-resolution control are identical: {directory}")

        provenance["views"].append({
            **view, "camera_sha256": camera_hash, "renders": rendered,
            "fsr_activation_control": activation,
        })
        print(f"{view['directory']}: rendered {len(rendered)} candidates", flush=True)

    provenance["completed_at_utc"] = datetime.now(timezone.utc).isoformat()
    provenance["vulkan_device_lines"] = sorted(device_lines)
    provenance["render_process_wall_seconds"] = float(sum(
        item["elapsed_seconds"] for view in provenance["views"] for item in view["renders"]
    ) + sum(view["fsr_activation_control"]["elapsed_seconds"]
            for view in provenance["views"] if view["fsr_activation_control"]))
    (root / "fsr1_capture.json").write_text(
        json.dumps(provenance, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def score(args):
    root = args.capture.resolve()
    geometry = json.loads((root / "geometry.json").read_text(encoding="utf-8"))
    capture = json.loads((root / "fsr1_capture.json").read_text(encoding="utf-8"))
    result = {
        "protocol": capture["protocol"], "capture": capture,
        "metrics_environment": {
            "python": platform.python_version(), "numpy": np.__version__,
            "pillow": importlib.metadata.version("pillow"),
            "scikit_image": importlib.metadata.version("scikit-image"),
            "flip_evaluator": importlib.metadata.version("flip-evaluator"),
        },
        "assets": [], "views": [],
    }
    for view_index, view in enumerate(geometry["views"]):
        directory = root / view["directory"]
        rows = list(csv.DictReader((directory / "oracle.csv").open(
            newline="", encoding="utf-8")))
        reference = directory / "oracle_reference.png"
        scored = []
        for row in rows[1:]:
            image = directory / f"{row['stem']}.png"
            metrics = metric_pair(reference, image, geometry["width"], geometry["height"])
            geometric_score = (float(row["geometric_score"])
                               if row["geometric_score"] else -math.inf)
            scored.append({
                "stem": row["stem"], "triangles": int(row["triangles"]),
                "geometric_score": None if not math.isfinite(geometric_score)
                else geometric_score,
                **metrics,
            })
        if not scored or scored[0]["stem"] != "oracle_baseline":
            raise ValueError(f"Baseline absent from scored rows: {directory}")
        if any(item["triangles"] != scored[0]["triangles"] for item in scored):
            raise ValueError(f"Unequal triangle budget in scored candidates: {directory}")
        baseline = scored[0]
        geometric = max(scored, key=lambda item: (
            -math.inf if item["geometric_score"] is None else item["geometric_score"]))
        oracle = min(scored, key=lambda item: item["mse"])
        delta = {
            key: float(oracle[key] - geometric[key])
            for key in ("psnr_db", "ssim", "ldr_flip", "silhouette_xor_fraction")
        }
        result["views"].append({
            "directory": view["directory"], "asset": view["asset"],
            "view": view_index % 8, "baseline": baseline["stem"],
            "geometric_choice": geometric["stem"], "fsr1_oracle_choice": oracle["stem"],
            "oracle_minus_geometric": delta, "candidates": scored,
        })
        print(f"{view['directory']}: oracle {oracle['stem']} vs {geometric['stem']}; "
              f"PSNR {delta['psnr_db']:+.4f} dB, FLIP {delta['ldr_flip']:+.7f}", flush=True)

    by_asset = {}
    for row in result["views"]:
        by_asset.setdefault(row["asset"], []).append(row["oracle_minus_geometric"])
    metrics = ("psnr_db", "ssim", "ldr_flip", "silhouette_xor_fraction")
    for asset, rows in sorted(by_asset.items()):
        result["assets"].append({
            "asset": asset, "views": len(rows),
            "mean_oracle_minus_geometric": {
                metric: float(np.mean([row[metric] for row in rows])) for metric in metrics
            },
        })
    means = np.asarray([
        asset["mean_oracle_minus_geometric"]["psnr_db"] for asset in result["assets"]
    ], dtype=np.float64)
    if len(means) != 4 or any(asset["views"] != 8 for asset in result["assets"]):
        result["gate"] = "incomplete; no advance"
    else:
        rng = np.random.default_rng(20261129)
        draws = rng.integers(0, len(means), size=(20_000, len(means)))
        ci = np.quantile(means[draws].mean(axis=1), (0.025, 0.975))
        asset_metrics = [asset["mean_oracle_minus_geometric"] for asset in result["assets"]]
        overall = {metric: float(np.mean([item[metric] for item in asset_metrics]))
                   for metric in metrics}
        positive_assets = sum(item["psnr_db"] > 0 for item in asset_metrics)
        largest_regression = min(item["psnr_db"] for item in asset_metrics)
        passed = (
            overall["psnr_db"] >= 0.25 and ci[0] > 0 and positive_assets >= 3
            and largest_regression >= -0.10
            and overall["ldr_flip"] <= 0.0001 and overall["ssim"] >= -0.001
        )
        result["aggregate"] = {
            "equal_asset_mean_oracle_minus_geometric": overall,
            "psnr_asset_bootstrap_ci95": [float(ci[0]), float(ci[1])],
            "bootstrap_seed": 20261129, "bootstrap_samples": 20_000,
            "assets_with_positive_mean_psnr": positive_assets,
            "worst_asset_psnr_delta_db": float(largest_regression),
        }
        result["gate"] = "advance to larger development study" if passed else "close this screen"

    out = args.out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Gate: {result['gate']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    render_parser = subparsers.add_parser("render")
    render_parser.add_argument("--capture", type=Path, required=True)
    render_parser.add_argument("--bench", type=Path, required=True)
    score_parser = subparsers.add_parser("score")
    score_parser.add_argument("--capture", type=Path, required=True)
    score_parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "render":
        render(args)
    else:
        score(args)


if __name__ == "__main__":
    main()

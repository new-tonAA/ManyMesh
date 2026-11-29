#!/usr/bin/env python3
"""Score paired native/TAA/MSAA ManyMesh cut sequences across local OBJ assets."""

import argparse
import hashlib
import json
import platform
from pathlib import Path
import re
import subprocess
from importlib.metadata import version

import numpy as np
from PIL import Image
from flip_evaluator import evaluate as flip_evaluate
from skimage.metrics import structural_similarity


ARMS = ("source_native", "source_taa", "source_msaa4",
        "cut_native", "cut_taa", "cut_msaa4")
MODES = ("native", "taa", "msaa4")
FRAME_COUNT = 32
WIDTH, HEIGHT = 320, 180
SWITCH_PATTERN = re.compile(
        r"dag: cameraCut view=(\d+) changed=1 .*drawnTriangles=(\d+)")
BASE_TRIANGLES_PATTERN = re.compile(r"dag: nodes=.* baseTriangles=(\d+)")
SELECTED_TRIANGLES_PATTERN = re.compile(r"dag: selectedTriangles=(\d+)")
SELECTED_QUALITY_PATTERN = re.compile(
        r"dag: selectedTriangles=(\d+) ratio=([0-9.]+) "
        r"worstScreenError=([0-9.]+)px nonManifold=(\d+) duplicate=(\d+) "
        r"flipped=(\d+) minQuality=([0-9.]+)")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def image_rgb(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0


def switch_events(log_path):
    text = log_path.read_text(encoding="utf-8", errors="replace")
    return [{"frame": int(match.group(1)), "drawn_triangles": int(match.group(2))}
            for match in SWITCH_PATTERN.finditer(text)]


def geometry_counts(log_path):
    text = log_path.read_text(encoding="utf-8", errors="replace")
    base = BASE_TRIANGLES_PATTERN.search(text)
    selected = SELECTED_TRIANGLES_PATTERN.search(text)
    quality = SELECTED_QUALITY_PATTERN.search(text)
    return {
        "source_triangles": int(base.group(1)) if base else None,
        "initial_selected_triangles": int(selected.group(1)) if selected else None,
        "selection_quality": ({
            "triangle_ratio": float(quality.group(2)),
            "worst_screen_error_px": float(quality.group(3)),
            "non_manifold": int(quality.group(4)),
            "duplicate": int(quality.group(5)),
            "flipped": int(quality.group(6)),
            "minimum_triangle_quality": float(quality.group(7)),
        } if quality else None),
    }


def file_list(arm_dir):
    files = []
    for frame in range(FRAME_COUNT):
        path = arm_dir / f"frame_v00_j{frame:02d}.png"
        if not path.is_file():
            raise FileNotFoundError(path)
        with Image.open(path) as image:
            if image.size != (WIDTH, HEIGHT):
                raise ValueError(f"Wrong dimensions in {path}: {image.size}")
            image.verify()
        files.append({"path": path.name, "sha256": sha256(path)})
    return files


def metric_pair(reference_path, candidate_path):
    reference = image_rgb(reference_path)
    candidate = image_rgb(candidate_path)
    if reference.shape != candidate.shape:
        raise ValueError(f"Image size mismatch: {reference_path} vs {candidate_path}")
    difference = reference - candidate
    mse = float(np.mean(difference * difference))
    psnr = float("inf") if mse == 0 else float(10.0 * np.log10(1.0 / mse))
    ssim_map = structural_similarity(
        reference, candidate, channel_axis=2, data_range=1.0, full=True)[1]
    _, flip_mean, _ = flip_evaluate(
        str(reference_path), str(candidate_path), "LDR", inputsRGB=True,
        applyMagma=False, computeMeanError=True, parameters={"ppd": 67.0})
    return {
        "psnr_db": psnr,
        "ssim": float(ssim_map.mean()),
        "ldr_flip": float(flip_mean),
        "mean_abs_rgb": float(np.abs(difference).mean()),
    }


def summarize(rows):
    output = {}
    for field in ("psnr_db", "ssim", "ldr_flip", "mean_abs_rgb"):
        values = np.asarray([row[field] for row in rows], dtype=np.float64)
        output[field] = {
            "mean": float(values.mean()),
            "median": float(np.median(values)),
            "min": float(values.min()),
            "max": float(values.max()),
        }
    return output


def bootstrap_mean_delta(values, seed, samples=20000):
    values = np.asarray(values, dtype=np.float64)
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(values), size=(samples, len(values)))
    means = values[indices].mean(axis=1)
    return {
        "asset_count": int(len(values)),
        "mean_delta": float(values.mean()),
        "ci95_percentile": [float(np.quantile(means, 0.025)),
                             float(np.quantile(means, 0.975))],
    }


def validate_asset(root, name):
    asset_dir = root / name
    cameras = {}
    events = {}
    pngs = {}
    geometry = {}
    log_hashes = {}
    for arm in ARMS:
        arm_dir = asset_dir / arm
        cameras[arm] = sha256(arm_dir / "cameras.txt")
        events[arm] = switch_events(arm_dir / "run.log")
        geometry[arm] = geometry_counts(arm_dir / "run.log")
        log_hashes[arm] = sha256(arm_dir / "run.log")
        pngs[arm] = file_list(arm_dir)
    reasons = []
    if len(set(cameras.values())) != 1:
        reasons.append("camera manifests differ across arms")
    event_frames = {arm: [event["frame"] for event in events[arm]] for arm in ARMS}
    if len({tuple(value) for value in event_frames.values()}) != 1:
        reasons.append("runtime cut-change frames differ across AA arms")
    if any(len(pngs[arm]) != FRAME_COUNT for arm in ARMS):
        reasons.append("one or more arms did not produce 32 frames")
    if reasons:
        return {"eligible": False, "reasons": reasons,
                "camera_manifest_sha256_by_arm": cameras,
                "cut_events_by_arm": events, "geometry_by_arm": geometry,
                "run_log_sha256_by_arm": log_hashes, "png_sha256_by_arm": pngs}

    moving_events = sorted({event["frame"] for event in events["cut_native"]
                            if event["frame"] > 0})
    local_frames = sorted({index for event in moving_events
                           for index in range(max(0, event - 1), min(FRAME_COUNT, event + 2))})
    result = {
        "eligible": True,
        "camera_manifest_sha256": next(iter(cameras.values())),
        "camera_manifest_sha256_by_arm": cameras,
        "cut_events_by_arm": events,
        "geometry_by_arm": geometry,
        "run_log_sha256_by_arm": log_hashes,
        "moving_cut_event_frames": moving_events,
        "transition_local_frames": local_frames,
        "png_sha256_by_arm": pngs,
        "metrics_by_mode": {},
    }
    for mode in MODES:
        ref_dir = asset_dir / f"source_{mode}"
        cut_dir = asset_dir / f"cut_{mode}"
        rows = []
        for frame in range(FRAME_COUNT):
            row = metric_pair(ref_dir / f"frame_v00_j{frame:02d}.png",
                              cut_dir / f"frame_v00_j{frame:02d}.png")
            row["frame"] = frame
            rows.append(row)
        local = [row for row in rows if row["frame"] in local_frames]
        result["metrics_by_mode"][mode] = {
            "all_frames": summarize(rows),
            "transition_local": summarize(local) if local else None,
            "per_frame": rows,
        }
    return result


def summarize_across_assets(assets):
    eligible = {name: value for name, value in assets.items() if value["eligible"]}
    output = {"eligible_asset_count": len(eligible), "asset_names": sorted(eligible),
              "by_mode": {}, "paired_delta_vs_native": {}}
    for mode in MODES:
        output["by_mode"][mode] = {}
        for section in ("all_frames", "transition_local"):
            for metric in ("psnr_db", "ssim", "ldr_flip", "mean_abs_rgb"):
                per_asset = [asset["metrics_by_mode"][mode][section][metric]["mean"]
                             for asset in eligible.values()
                             if asset["metrics_by_mode"][mode][section] is not None]
                output["by_mode"][mode].setdefault(section, {})[metric] = (
                    {"mean_of_asset_means": float(np.mean(per_asset)),
                     "asset_count": len(per_asset)} if per_asset else None)
    comparisons = (("taa_vs_native", "taa", "native"),
                   ("msaa4_vs_native", "msaa4", "native"),
                   ("msaa4_vs_taa", "msaa4", "taa"))
    output["paired_deltas"] = {}
    for label, candidate_mode, reference_mode in comparisons:
        output["paired_deltas"][label] = {}
        for section in ("all_frames", "transition_local"):
            output["paired_deltas"][label][section] = {}
            for metric_index, metric in enumerate(("psnr_db", "ssim", "ldr_flip", "mean_abs_rgb")):
                deltas = []
                for name, asset in eligible.items():
                    a = asset["metrics_by_mode"][candidate_mode][section]
                    b = asset["metrics_by_mode"][reference_mode][section]
                    if a is None or b is None:
                        continue
                    deltas.append(a[metric]["mean"] - b[metric]["mean"])
                output["paired_deltas"][label][section][metric] = (
                    bootstrap_mean_delta(
                        deltas, 20261127 + metric_index +
                        100 * comparisons.index((label, candidate_mode, reference_mode)))
                    if deltas else None)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True,
                        help="root containing one directory per frozen asset")
    parser.add_argument("--assets", required=True,
                        help="comma-separated asset names in the frozen manifest")
    parser.add_argument("--asset-manifest", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--source-file", type=Path, required=True)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    names = [name for name in args.assets.split(",") if name]
    results = {name: validate_asset(args.root.resolve(), name) for name in names}
    first_log = args.root.resolve() / names[0] / ARMS[0] / "run.log"
    log_text = first_log.read_text(encoding="utf-8", errors="replace")
    driver = next((line.strip() for line in log_text.splitlines()
                   if "Vulkan device driver:" in line), "not found")
    cpu_model = "not reported"
    cpu_info = Path("/proc/cpuinfo")
    if cpu_info.is_file():
        for line in cpu_info.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    asset_manifest = json.loads(args.asset_manifest.read_text(encoding="utf-8"))
    receipt = {
        "schema": "manymesh-filament-multi-asset-aa-screen-v1",
        "root": str(args.root.resolve()),
        "provenance": {
            "source_commit": args.source_commit,
            "asset_manifest": str(args.asset_manifest.resolve()),
            "asset_manifest_sha256": sha256(args.asset_manifest),
            "protocol": str(args.protocol.resolve()),
            "protocol_sha256": sha256(args.protocol),
            "source_file": str(args.source_file.resolve()),
            "source_file_sha256": sha256(args.source_file),
            "binary": str(args.binary.resolve()),
            "binary_sha256": sha256(args.binary),
            "scorer": str(Path(__file__).resolve()),
            "scorer_sha256": sha256(Path(__file__).resolve()),
            "assets_source_commit": asset_manifest.get("source_commit"),
            "platform": platform.platform(),
            "cpu_model": cpu_model,
            "renderer": driver,
            "metric_versions": {
                "python": platform.python_version(),
                "numpy": version("numpy"),
                "Pillow": version("Pillow"),
                "scikit-image": version("scikit-image"),
                "flip-evaluator": version("flip-evaluator"),
            },
        },
        "assets": results,
        "aggregate": summarize_across_assets(results),
        "limits": [
            "The assets are repository development fixtures, not an untouched confirmation set.",
            "Per-asset means are the unit for bootstrap; frames and cut events are not independent samples.",
            "Any confidence interval is exploratory with only eight selected assets.",
            "Vulkan llvmpipe is CPU software rendering, so timing is not hardware performance evidence.",
        ],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"eligible assets: {receipt['aggregate']['eligible_asset_count']}/{len(names)}")
    for name, asset in results.items():
        events = asset.get("moving_cut_event_frames", [])
        print(f"{name}: eligible={asset['eligible']}, moving cut events={events}")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()

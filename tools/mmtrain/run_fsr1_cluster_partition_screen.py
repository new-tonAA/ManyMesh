#!/usr/bin/env python3
"""Render and score the frozen Monkey FSR1 cluster-partition screen."""

import argparse
import json
from pathlib import Path
import subprocess
import time

from lod_oracle import cameras
import run_fsr1_dag_swap_oracle as metric_runner

digest = metric_runner.digest
metric_pair = metric_runner.metric_pair


def run_render(renderer, mesh, out_dir, stem, eye, target, *, fsr, width, height):
    out_dir.mkdir(parents=True, exist_ok=True)
    png = out_dir / f"{stem}.png"
    camera = out_dir / f"{stem}_camera.txt"
    log = out_dir / f"{stem}.log"
    command = [
        str(renderer), "--headless", "--api=vulkan", "--window-size",
        f"{width}x{height}", "--fixed-timestep", "0.0166667", "--out",
        str(png), "--eye", eye, "--target", target, "--warmup", "0",
        "--measure", "1", "--camera-out", str(camera), "--no-shadows",
        "--msaa", "4",
    ]
    if fsr:
        command.append("--fsr-upscale")
    command.append(str(mesh))
    started = time.perf_counter()
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=300)
    elapsed = time.perf_counter() - started
    log.write_text(result.stdout, encoding="utf-8", newline="\n")
    if result.returncode or not png.is_file() or not camera.is_file():
        raise RuntimeError(f"Render failed for {stem}: {result.stdout[-3000:]}")
    return {
        "stem": stem, "mesh": str(mesh), "fsr": fsr, "command": command,
        "elapsed_seconds": elapsed, "log_sha256": digest(log),
        "png_sha256": digest(png), "camera_sha256": digest(camera),
        "png": str(png), "camera": str(camera),
        "renderer_lines": [line.strip() for line in result.stdout.splitlines()
                           if "Vulkan device driver:" in line],
    }


def render(args):
    root = args.out.resolve()
    root.mkdir(parents=True, exist_ok=False)
    source = args.source.resolve()
    default_cut = args.default_cut.resolve()
    small_cut = args.small_cut.resolve()
    renderer = args.bench.resolve()
    provenance = {
        "protocol": "FILAMENT_FSR1_CLUSTER_PARTITION_SCREEN_20261129",
        "source": str(source), "source_sha256": digest(source),
        "default_cut": str(default_cut), "default_cut_sha256": digest(default_cut),
        "small_cut": str(small_cut), "small_cut_sha256": digest(small_cut),
        "renderer": str(renderer), "renderer_sha256": digest(renderer),
        "width": args.width, "height": args.height, "api": "vulkan",
        "msaa_samples": 4,
        "reference": "original source, 4x MSAA, no FSR",
        "candidate_operator": "half-resolution 4x MSAA plus Filament FSR1 EASU+RCAS",
        "views": [],
    }
    for view_index, (eye, target) in enumerate(cameras(source, args.views)):
        directory = root / f"view_{view_index:02}"
        reference = run_render(renderer, source, directory, "reference_source",
                               eye, target, fsr=False,
                               width=args.width, height=args.height)
        default = run_render(renderer, default_cut, directory, "default_128",
                             eye, target, fsr=True,
                             width=args.width, height=args.height)
        small = run_render(renderer, small_cut, directory, "small_64",
                           eye, target, fsr=True,
                           width=args.width, height=args.height)
        if len({reference["camera_sha256"], default["camera_sha256"],
                small["camera_sha256"]}) != 1:
            raise RuntimeError(f"Camera mismatch in {directory}")
        activation = None
        if view_index == 0:
            activation = run_render(
                renderer, default_cut, directory, "default_128_fullres_control",
                eye, target, fsr=False, width=args.width, height=args.height)
            if activation["camera_sha256"] != reference["camera_sha256"]:
                raise RuntimeError("FSR activation control camera mismatch")
            if activation["png_sha256"] == default["png_sha256"]:
                raise RuntimeError("FSR and full-resolution control outputs are identical")
        provenance["views"].append({
            "index": view_index, "eye": eye, "target": target,
            "camera_sha256": reference["camera_sha256"],
            "reference": reference, "default_128": default,
            "small_64": small, "fsr_activation_control": activation,
        })
        print(f"view_{view_index:02}: rendered reference and both cuts", flush=True)
    provenance["completed"] = True
    (root / "capture.json").write_text(
        json.dumps(provenance, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def score(args):
    root = args.capture.resolve()
    capture = json.loads((root / "capture.json").read_text(encoding="utf-8"))
    per_view = []
    for view in capture["views"]:
        reference = view["reference"]["png"]
        default_metrics = metric_pair(reference, view["default_128"]["png"],
                                      capture["width"], capture["height"])
        small_metrics = metric_pair(reference, view["small_64"]["png"],
                                    capture["width"], capture["height"])
        per_view.append({
            "view": view["index"], "camera_sha256": view["camera_sha256"],
            "default_128": default_metrics, "small_64": small_metrics,
            "small_minus_default": {
                key: small_metrics[key] - default_metrics[key]
                for key in default_metrics
            },
        })
    keys = ("psnr_db", "ssim", "ldr_flip", "silhouette_xor_fraction")
    deltas = {key: [item["small_minus_default"][key] for item in per_view]
              for key in keys}
    means = {key: sum(values) / len(values) for key, values in deltas.items()}
    gate = (
        means["psnr_db"] >= 0.25
        and means["ldr_flip"] <= -0.0001
        and means["ssim"] >= -0.001
        and min(deltas["psnr_db"]) >= -0.25
    )
    result = {
        "protocol": capture["protocol"],
        "capture_sha256": digest(root / "capture.json"),
        "runner_sha256": digest(Path(__file__).resolve()),
        "metric_runner_sha256": digest(Path(metric_runner.__file__).resolve()),
        "renderer_sha256": capture["renderer_sha256"],
        "source_sha256": capture["source_sha256"],
        "default_cut_sha256": capture["default_cut_sha256"],
        "small_cut_sha256": capture["small_cut_sha256"],
        "metric_direction": {"psnr_db": "higher", "ssim": "higher",
                             "ldr_flip": "lower",
                             "silhouette_xor_fraction": "lower"},
        "small_minus_default_mean": means,
        "small_minus_default_range": {
            key: [min(values), max(values)] for key, values in deltas.items()
        },
        "passes_preregistered_development_gate": gate,
        "decision": ("advance only to a larger development study"
                     if gate else "close this cluster-size-only configuration"),
        "per_view": per_view,
        "limits": [
            "one reused development asset; views are correlated",
            "quality-only comparison; no hardware GPU timing",
            "does not compare against QEM or meshoptimizer",
            "a pass does not establish a novel or deployable method",
        ],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({"mean": means, "range": result["small_minus_default_range"],
                      "passes_gate": gate, "decision": result["decision"]}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("render")
    capture.add_argument("--bench", type=Path, required=True)
    capture.add_argument("--source", type=Path, required=True)
    capture.add_argument("--default-cut", type=Path, required=True)
    capture.add_argument("--small-cut", type=Path, required=True)
    capture.add_argument("--out", type=Path, required=True)
    capture.add_argument("--views", type=int, default=8)
    capture.add_argument("--width", type=int, default=640)
    capture.add_argument("--height", type=int, default=360)
    capture.set_defaults(func=render)
    scoring = commands.add_parser("score")
    scoring.add_argument("--capture", type=Path, required=True)
    scoring.add_argument("--out", type=Path, required=True)
    scoring.set_defaults(func=score)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

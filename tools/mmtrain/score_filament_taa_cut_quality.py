#!/usr/bin/env python3
"""Score matched Filament full-source and ManyMesh cut image sequences."""

import argparse
import hashlib
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image
from flip_evaluator import evaluate as flip_evaluate
from skimage.metrics import structural_similarity


FRAMES = 32
AA_MODES = ("native", "taa", "msaa4")
EXPECTED_SWITCHES = [0, 7, 20, 27]


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_rgb(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0


def cut_changes(log_path):
    pattern = re.compile(r"dag: cameraCut view=(\d+) changed=1")
    return [int(match.group(1)) for match in pattern.finditer(
            log_path.read_text(encoding="utf-8", errors="replace"))]


def summarize(rows):
    fields = ("psnr_db", "ssim", "ldr_flip")
    result = {}
    for field in fields:
        values = np.asarray([row[field] for row in rows], dtype=np.float64)
        result[field] = {
            "mean": float(values.mean()),
            "median": float(np.median(values)),
            "min": float(values.min()),
            "max": float(values.max()),
        }
    return result


def metric_pair(reference_path, candidate_path):
    reference = load_rgb(reference_path)
    candidate = load_rgb(candidate_path)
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
        "reference_sha256": sha256(reference_path),
        "candidate_sha256": sha256(candidate_path),
    }


def run(root):
    root = root.resolve()
    camera_hashes = {}
    switch_frames = {}
    png_hashes = {}
    for arm in [f"{name}_{mode}" for name in ("source", "cut")
                for mode in AA_MODES]:
        arm_dir = root / arm
        camera_path = arm_dir / "cameras.txt"
        camera_hashes[arm] = sha256(camera_path)
        changes = cut_changes(arm_dir / "run.log")
        switch_frames[arm] = changes
        if changes != EXPECTED_SWITCHES:
            raise ValueError(f"Unexpected cut-change frames for {arm}: {changes}")
        frames = []
        for index in range(FRAMES):
            path = arm_dir / f"frame_v00_j{index:02d}.png"
            if not path.is_file():
                raise FileNotFoundError(path)
            with Image.open(path) as image:
                if image.size != (320, 180):
                    raise ValueError(f"Unexpected image size in {path}: {image.size}")
                image.verify()
            frames.append({"path": path.name, "sha256": sha256(path)})
        png_hashes[arm] = frames
    if len(set(camera_hashes.values())) != 1:
        raise ValueError(f"Camera manifest mismatch across arms: {camera_hashes}")

    comparisons = {}
    for mode in AA_MODES:
        rows = []
        for index in range(FRAMES):
            reference = root / f"source_{mode}" / f"frame_v00_j{index:02d}.png"
            candidate = root / f"cut_{mode}" / f"frame_v00_j{index:02d}.png"
            row = metric_pair(reference, candidate)
            row["frame"] = index
            rows.append(row)
        switch_indices = [i for event in EXPECTED_SWITCHES if event > 0
                          for i in range(max(0, event - 1), min(FRAMES, event + 2))]
        switch_indices = sorted(set(switch_indices))
        transition_rows = [row for row in rows if row["frame"] in switch_indices]
        comparisons[mode] = {
            "all_frames": summarize(rows),
            "transition_local_frames": switch_indices,
            "transition_local": summarize(transition_rows),
            "per_frame": rows,
        }

    return {
        "schema": "manymesh-filament-taa-cut-quality-v1",
        "scope": "single development asset and camera path; frames are not independent assets",
        "root": str(root),
        "frame_count": FRAMES,
        "resolution": [320, 180],
        "expected_cut_change_frames_including_initial_selection": EXPECTED_SWITCHES,
        "camera_manifest_sha256": next(iter(camera_hashes.values())),
        "camera_manifest_sha256_by_arm": camera_hashes,
        "cut_change_frames_by_arm": switch_frames,
        "png_sha256_by_arm": png_hashes,
        "comparisons": comparisons,
        "limitations": [
            "No asset-level uncertainty estimate is supported by one asset.",
            "Software llvmpipe timing is excluded from performance claims.",
            "This screen does not test a new method, human preference, or mobile hardware.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True,
                        help="directory containing source_* and cut_* arm folders")
    parser.add_argument("--out", type=Path, required=True,
                        help="machine-readable result JSON path")
    args = parser.parse_args()
    result = run(args.root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for mode, comparison in result["comparisons"].items():
        all_flip = comparison["all_frames"]["ldr_flip"]
        local_flip = comparison["transition_local"]["ldr_flip"]
        all_psnr = comparison["all_frames"]["psnr_db"]
        local_psnr = comparison["transition_local"]["psnr_db"]
        print(f"{mode}: all FLIP mean={all_flip['mean']:.6f}, median PSNR="
              f"{all_psnr['median']:.3f} dB; transition-local FLIP mean="
              f"{local_flip['mean']:.6f}, median PSNR={local_psnr['median']:.3f} dB")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()

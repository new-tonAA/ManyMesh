#!/usr/bin/env python3
"""Encode lossless path-sample videos and score them with pinned CGVQM-5."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ARMS = (
    "source-msaa4", "meshopt-msaa4", "manymesh-msaa4",
    "source-taau075", "meshopt-taau075", "manymesh-taau075",
)
PAIRS = (
    ("meshopt-msaa4", "source-msaa4"),
    ("manymesh-msaa4", "source-msaa4"),
    ("source-taau075", "source-msaa4"),
    ("meshopt-taau075", "source-taau075"),
    ("manymesh-taau075", "source-taau075"),
)


def encode_and_verify(capture_root: Path, video_dir: Path) -> None:
    video_dir.mkdir(parents=True, exist_ok=True)
    for arm in ARMS:
        frames = sorted((capture_root / arm).glob("frame_v00_j*.png"))
        if len(frames) != 48:
            raise ValueError(f"{arm}: expected 48 camera samples, found {len(frames)}")
        target = video_dir / f"{arm}.mkv"
        if target.exists():
            raise FileExistsError(f"refusing to overwrite {target}")
        first = cv2.imread(str(frames[0]), cv2.IMREAD_COLOR)
        height, width = first.shape[:2]
        writer = cv2.VideoWriter(
            str(target), cv2.VideoWriter_fourcc(*"FFV1"), 30.0, (width, height), True)
        if not writer.isOpened():
            raise RuntimeError("OpenCV FFV1 encoder is unavailable")
        for path in frames:
            image = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if image is None or image.shape[:2] != (height, width):
                writer.release()
                raise ValueError(f"invalid frame: {path}")
            writer.write(image)
        writer.release()

        reader = cv2.VideoCapture(str(target), cv2.CAP_FFMPEG)
        if not reader.isOpened():
            raise RuntimeError(f"cannot decode FFV1 video: {target}")
        for index, path in enumerate(frames):
            ok, decoded = reader.read()
            original = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if not ok or not np.array_equal(decoded, original):
                reader.release()
                raise RuntimeError(f"FFV1 round-trip mismatch in {arm}, frame {index}")
        if reader.read()[0]:
            reader.release()
            raise RuntimeError(f"unexpected extra frame in {target}")
        reader.release()
        print(f"verified {arm}: 48 pixel-exact FFV1 frames")


def score(video_dir: Path, output_dir: Path, cgvqm_root: Path,
          torch_home: Path, encode_only: bool) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    if encode_only:
        return
    for distorted, reference in PAIRS:
        receipt = output_dir / f"{distorted}-vs-{reference}.json"
        command = [
            sys.executable, str(ROOT / "tools/mmmetrics/run_cgvqm.py"),
            "--cgvqm-root", str(cgvqm_root),
            "--distorted", str(video_dir / f"{distorted}.mkv"),
            "--reference", str(video_dir / f"{reference}.mkv"),
            "--out", str(receipt), "--model", "CGVQM-5", "--device", "cpu",
            "--patch-pool", "mean", "--patch-scale", "4", "--cpu-threads", "4",
            "--torch-home", str(torch_home),
        ]
        log = receipt.with_suffix(".log")
        with log.open("w", encoding="utf-8") as stream:
            subprocess.run(command, check=True, stdout=stream, stderr=subprocess.STDOUT)
        result = json.loads(receipt.read_text(encoding="utf-8"))
        print(f"{distorted} vs {reference}: CGVQM-5 {result['score']:.5f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-root", type=Path, required=True)
    parser.add_argument("--video-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--cgvqm-root", type=Path, default=ROOT / "out/deps/cgvqm")
    parser.add_argument("--torch-home", type=Path, default=ROOT / "out/deps/torch_home")
    parser.add_argument("--encode-only", action="store_true",
                        help="encode and verify FFV1 without running the slow CGVQM model")
    args = parser.parse_args()
    capture_root = args.capture_root.resolve()
    video_dir = args.video_dir.resolve()
    output_dir = args.output_dir.resolve()
    encode_and_verify(capture_root, video_dir)
    score(video_dir, output_dir, args.cgvqm_root.resolve(),
          args.torch_home.resolve(), args.encode_only)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Encode and pixel-verify the frozen Filament AA screen as FFV1 videos."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess

import cv2
import numpy as np
from PIL import Image


ASSETS = ("camera", "cloth", "material_sphere", "monkey", "rounded_cube",
          "shapes", "sphere", "torus")
ARMS = ("source_native", "source_taa", "source_msaa4",
        "cut_native", "cut_taa", "cut_msaa4")
FRAME_COUNT = 32
WIDTH, HEIGHT = 320, 180


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_video(video, frame_dir):
    capture = cv2.VideoCapture(str(video), cv2.CAP_FFMPEG)
    if not capture.isOpened():
        raise RuntimeError(f"OpenCV FFmpeg could not open {video}")
    metadata = {
        "width": int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "height": int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        "frame_count_reported": int(capture.get(cv2.CAP_PROP_FRAME_COUNT)),
        "fps": float(capture.get(cv2.CAP_PROP_FPS)),
        "backend": capture.getBackendName(),
    }
    decoded = 0
    try:
        for index in range(FRAME_COUNT):
            ok, bgr = capture.read()
            if not ok:
                raise RuntimeError(f"Decode stopped at frame {index}: {video}")
            expected_path = frame_dir / f"frame_v00_j{index:02d}.png"
            expected = np.asarray(Image.open(expected_path).convert("RGB"))
            actual = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            if actual.shape != (HEIGHT, WIDTH, 3) or not np.array_equal(actual, expected):
                raise RuntimeError(f"Decoded pixels differ at {expected_path}")
            decoded += 1
        if capture.read()[0]:
            raise RuntimeError(f"Video has extra frames: {video}")
    finally:
        capture.release()
    if (metadata["width"], metadata["height"], metadata["frame_count_reported"]) != (
            WIDTH, HEIGHT, FRAME_COUNT):
        raise RuntimeError(f"Unexpected video metadata for {video}: {metadata}")
    if metadata["fps"] != 30.0:
        raise RuntimeError(f"Unexpected frame rate for {video}: {metadata['fps']}")
    return {**metadata, "decoded_frames": decoded, "pixel_exact": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, required=True,
                        help="directory containing <asset>/<arm>/frame_v00_jNN.png")
    parser.add_argument("--videos", type=Path, required=True)
    parser.add_argument("--ffmpeg", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.videos.mkdir(parents=True, exist_ok=True)
    records = {}
    for asset in ASSETS:
        records[asset] = {}
        for arm in ARMS:
            frame_dir = args.frames / asset / arm
            video = args.videos / asset / f"{arm}.mkv"
            video.parent.mkdir(parents=True, exist_ok=True)
            command = [
                str(args.ffmpeg), "-y", "-v", "error", "-framerate", "30",
                "-i", str(frame_dir / "frame_v00_j%02d.png"), "-an",
                "-c:v", "ffv1", "-level", "3", "-pix_fmt", "bgr0", str(video),
            ]
            completed = subprocess.run(command, capture_output=True, text=True)
            if completed.returncode:
                raise RuntimeError(
                    f"FFmpeg failed for {asset}/{arm}: {completed.stderr}")
            records[asset][arm] = {
                "video_path": str(video.resolve()),
                "video_sha256": sha256(video),
                **verify_video(video, frame_dir),
            }
            print(f"verified {asset}/{arm}", flush=True)
    receipt = {
        "schema": "manymesh-filament-aa-screen-lossless-video-v1",
        "ffmpeg": str(args.ffmpeg.resolve()),
        "ffmpeg_sha256": sha256(args.ffmpeg),
        "ffmpeg_version": subprocess.run(
            [str(args.ffmpeg), "-version"], check=True, capture_output=True,
            text=True).stdout.splitlines()[0],
        "encoder_script_sha256": sha256(Path(__file__).resolve()),
        "encoder_runtime": {
            "python": platform.python_version(),
            "opencv": cv2.__version__,
            "Pillow": importlib.metadata.version("Pillow"),
        },
        "assets": records,
        "encoding": "FFV1 level 3, bgr0, 30 fps",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Create the fixed direction-group split for the shader-matched DAG pilot."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

SOURCE_SHA = "b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c"
GEOMETRY_SHA = "3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe"
PRIOR_SHA = "95ab6f518c57e1e7a34aa9c72ba0c16f763b0bb9716b2df6c59446ebecd8e200"


def make_basis(direction, scale):
    eye = np.asarray(direction, dtype=np.float64)
    eye /= np.linalg.norm(eye)
    right = np.cross((0.0, 1.0, 0.0), eye)
    if np.linalg.norm(right) < 1e-8:
        right = np.cross((1.0, 0.0, 0.0), eye)
    right /= np.linalg.norm(right)
    up = -np.cross(eye, right)
    basis = np.stack((right, up, -eye), axis=1) * scale
    return basis.astype(np.float32)


def build_manifest():
    count = 12
    golden_angle = np.pi * (3.0 - np.sqrt(5.0))
    phase = 0.2718281828459045
    directions = []
    for index in range(count):
        y = 1.0 - 2.0 * (index + 0.5) / count
        radius = np.sqrt(1.0 - y * y)
        azimuth = index * golden_angle + phase
        directions.append((radius * np.cos(azimuth), y,
                           radius * np.sin(azimuth)))
    train_direction_ids = (0, 1, 3, 4, 6, 7, 9, 10)
    heldout_direction_ids = (2, 5, 8, 11)
    views = []
    for scale_index, scale in enumerate((1.0, 0.55)):
        for direction_id, direction in enumerate(directions):
            view_id = scale_index * count + direction_id
            split = "train" if direction_id in train_direction_ids else "held_out"
            views.append({
                "view_id": view_id,
                "direction_group": direction_id,
                "screen_scale": scale,
                "split": split,
                "basis": make_basis(direction, scale).tolist(),
            })
    return {
        "status": "frozen_camera_manifest",
        "source_sha256": SOURCE_SHA,
        "geometry_archive_sha256": GEOMETRY_SHA,
        "prior_dag_receipt_sha256": PRIOR_SHA,
        "generation": {
            "direction_count": count,
            "sphere": "Fibonacci sphere, y=1-2*(i+0.5)/12",
            "azimuth": "i*pi*(3-sqrt(5))+0.2718281828459045 radians",
            "distance_scales": [1.0, 0.55],
            "training_direction_groups": list(train_direction_ids),
            "held_out_direction_groups": list(heldout_direction_ids),
            "split_unit": "whole viewing direction; both screen scales stay together",
        },
        "view_count": len(views),
        "train_view_ids": [view["view_id"] for view in views if view["split"] == "train"],
        "held_out_view_ids": [view["view_id"] for view in views if view["split"] == "held_out"],
        "views": views,
        "scope": "new camera coordinates for one reused development asset; not asset-held-out confirmation",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    manifest = build_manifest()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    sha = hashlib.sha256(args.out.read_bytes()).hexdigest()
    print(json.dumps({"status": manifest["status"], "views": manifest["view_count"],
                      "train": len(manifest["train_view_ids"]),
                      "held_out": len(manifest["held_out_view_ids"]),
                      "sha256": sha, "out": str(args.out)}))


if __name__ == "__main__":
    main()

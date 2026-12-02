#!/usr/bin/env python3
"""Independently rehash BC-1 images and reproduce its paired PSNR statistic."""

import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ARMS = ("global_qem", "locked_qem")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(row):
    relative = row["path"].removeprefix("/mnt/e/ManyMesh/")
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT / "out") or digest(path) != row["sha256"]:
        raise ValueError(f"Invalid image path or hash: {path}")
    with Image.open(path) as image:
        if image.size != (640, 360):
            raise ValueError(f"Unexpected image size: {path}")
        return np.asarray(image.convert("RGB"), dtype=np.int32)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    archive_path = ROOT / "tools/mmtrain/operator_floor_decomposition_20261201.json"
    archive = json.loads(archive_path.read_text(encoding="utf-8"))
    score = json.loads(args.score.read_text(encoding="utf-8"))
    if score["status"] != "complete" or score["archive_sha256"] != digest(archive_path):
        raise ValueError("Score receipt is incomplete or references a different archive")
    reference = {row["asset"]: row for row in archive["assets"]}
    per_group = defaultdict(list)
    errors = []
    checked_frames = 0
    for row in score["assets"]:
        if row["status"] != "scored":
            continue
        frozen = reference[row["asset"]]
        runs = {(r["distance"], r["arm"]): r for r in row["capture_runs"]}
        frozen_runs = {r["distance"]: r for r in frozen["runs"] if r["arm"] == "reference_full"}
        views = {(v["distance"], v["view"]): v for v in row["views"]}
        if len(runs) != 4 or len(views) != 24 or row["face_count"] != frozen["candidate_faces"]:
            raise ValueError(f"Wrong run, view or face count: {row['asset']}")
        penalties = []
        for distance, ref in sorted(frozen_runs.items()):
            for view, frame in enumerate(ref["images"]):
                pixels = load(frame)
                values = {}
                for arm in ARMS:
                    run = runs[(distance, arm)]
                    if run["camera_sha256"] != ref["camera_sha256"]:
                        raise ValueError("Camera hash mismatch")
                    residual = load(run["images"][view]) - pixels
                    sse = int(np.square(residual).sum(dtype=np.int64))
                    db = 120.0 if sse == 0 else 10 * math.log10(pixels.size * 255**2 / sse)
                    recorded = views[(distance, view)]["scores"][arm]["psnr_db"]
                    errors.append(abs(db - recorded))
                    values[arm] = db
                    checked_frames += 1
                penalties.append(values["global_qem"] - values["locked_qem"])
        penalty = math.fsum(penalties) / len(penalties)
        errors.append(abs(penalty - row["seam_penalty_db"]))
        per_group[row["group"]].append(penalty)
    if args.out.exists():
        raise FileExistsError(args.out)
    if checked_frames != score["scored_assets"] * 48 or not errors or max(errors) > 1e-9:
        raise ValueError("Frame counts or independent PSNR do not reproduce the score")
    values = np.asarray([np.mean(group) for group in per_group.values()])
    rng = np.random.default_rng(20261202)
    indices = rng.integers(0, len(values), size=(20_000, len(values)))
    interval = np.quantile(values[indices].mean(axis=1), (0.025, 0.975)).tolist()
    recorded = score["seam_penalty_db"]
    if not np.allclose([values.mean(), *interval],
                       [recorded["mean"], *recorded["ci95_percentile"]], rtol=0, atol=1e-9):
        raise ValueError("Independent source-group bootstrap did not reproduce the interval")
    result = {
        "status": "pass",
        "score_sha256": digest(args.score),
        "audit_script_sha256": digest(Path(__file__)),
        "checked_control_frames": checked_frames,
        "max_abs_psnr_difference_db": max(errors),
        "source_group_count": len(values),
        "seam_penalty_db": float(values.mean()),
        "ci95_percentile": interval,
    }
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()

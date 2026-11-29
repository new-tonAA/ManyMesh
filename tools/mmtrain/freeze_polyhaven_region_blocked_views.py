#!/usr/bin/env python3
"""Freeze a contiguous view-region split for the unscored Poly Haven pool."""

import hashlib
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
POOL = ROOT / "tools/mmtrain/polyhaven_confirmation_pool_20261125.json"
OLD_PROTOCOL = ROOT / "tools/mmtrain/polyhaven_confirmation_protocol_20261125.json"
OUTPUT = ROOT / "tools/mmtrain/polyhaven_region_blocked_views_20261128.json"
REPORT = ROOT / "tools/mmtrain/POLYHAVEN_REGION_BLOCKED_VIEWS_20261128.md"
TRAINING_SOURCE = ROOT / "tools/mmtrain/fit_appearance_cuda.py"
RENDERING_SOURCE = ROOT / "tools/mmtrain/bench_appearance_controls.py"
FIBONACCI_COUNT = 32768
FIBONACCI_PHASE = 1.16
TRAIN_DIRECTION_COUNT = 16
EVALUATION_DIRECTION_COUNT = 12
DISTANCES = (3.3, 5.2)
EVALUATION_CAP_DEGREES = 55.0
GUARD_BAND_DEGREES = 15.0


def sha256(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            value.update(block)
    return value.hexdigest()


def unit(vector):
    vector = np.asarray(vector, dtype=np.float64)
    return vector / np.linalg.norm(vector)


def angle_degrees(left, right):
    dots = np.clip(np.asarray(left) @ np.asarray(right).T, -1.0, 1.0)
    return np.rad2deg(np.arccos(dots))


def fibonacci_sphere(count, phase):
    index = np.arange(count, dtype=np.float64)
    y = 1.0 - (2.0 * index + 1.0) / count
    azimuth = phase + index * np.pi * (3.0 - np.sqrt(5.0))
    radius = np.sqrt(1.0 - y * y)
    return np.stack((radius * np.cos(azimuth), y,
                     radius * np.sin(azimuth)), axis=1)


def training_directions(center):
    minimum_training_angle = EVALUATION_CAP_DEGREES + GUARD_BAND_DEGREES
    candidates = fibonacci_sphere(FIBONACCI_COUNT, FIBONACCI_PHASE)
    candidates = candidates[
        candidates @ center <= np.cos(np.deg2rad(minimum_training_angle))]
    if len(candidates) < TRAIN_DIRECTION_COUNT:
        raise ValueError("not enough eligible training directions")

    seed_direction = unit(np.array([
        np.cos(np.deg2rad(minimum_training_angle)), 0.0,
        np.sin(np.deg2rad(minimum_training_angle))]))
    first = int(np.argmax(candidates @ seed_direction))
    selected_indices = [first]
    maximum_similarity_to_selected = candidates @ candidates[first]
    for _ in range(TRAIN_DIRECTION_COUNT - 1):
        next_index = int(np.argmin(maximum_similarity_to_selected))
        selected_indices.append(next_index)
        maximum_similarity_to_selected = np.maximum(
            maximum_similarity_to_selected, candidates @ candidates[next_index])
    return candidates[np.asarray(selected_indices)]


def evaluation_directions(center):
    index = np.arange(EVALUATION_DIRECTION_COUNT, dtype=np.float64)
    cap_cosine = np.cos(np.deg2rad(EVALUATION_CAP_DEGREES))
    cos_theta = 1.0 - (index + 0.5) / EVALUATION_DIRECTION_COUNT * (1.0 - cap_cosine)
    sin_theta = np.sqrt(1.0 - cos_theta * cos_theta)
    azimuth = index * np.pi * (3.0 - np.sqrt(5.0))
    local = np.stack((cos_theta, sin_theta * np.cos(azimuth),
                      sin_theta * np.sin(azimuth)), axis=1)
    # The held-out cap is centered on +X; local Y and Z span its tangent plane.
    return local


def view_rows(directions, distances, prefix):
    rows = []
    for direction_id, direction in enumerate(directions):
        for distance in distances:
            eye = (float(distance) * direction).tolist()
            rows.append({"view_id": f"{prefix}_{direction_id:02d}_d{distance:.1f}",
                         "direction_id": direction_id,
                         "distance": float(distance),
                         "direction": direction.tolist(),
                         "eye": eye})
    return rows


def verify_reserved_pool(pool, old_protocol):
    if pool.get("status") != "reserved_unscored_candidate_pool":
        raise ValueError("confirmation asset pool is no longer reserved")
    if pool.get("quality_scored") or pool.get("matched_face_preflight_scored_quality"):
        raise ValueError("confirmation pool has already been quality scored")
    if old_protocol.get("quality_scored") or old_protocol.get("scoring_enabled"):
        raise ValueError("legacy protocol is not in its unscored state")
    if len(old_protocol["assets"]) != 30 or old_protocol["counts"] != {
            "assets": 30, "source_families": 25, "categories": 9}:
        raise ValueError("reserved pool counts changed")

    checked = 0
    for asset, row in old_protocol["assets"].items():
        if row["quality_scored_before_freeze"]:
            raise ValueError(f"asset was scored before freeze: {asset}")
        geometry_dir = ROOT / row["geometry_dir"]
        for filename, expected in row["geometry_exports_sha256"].items():
            path = geometry_dir / filename
            if not path.is_file() or sha256(path) != expected:
                raise ValueError(f"frozen geometry hash mismatch: {asset}/{filename}")
            checked += 1
    return checked


def main():
    if OUTPUT.exists() or REPORT.exists():
        raise FileExistsError("refusing to overwrite an existing camera manifest")
    pool = json.loads(POOL.read_text(encoding="utf-8"))
    old_protocol = json.loads(OLD_PROTOCOL.read_text(encoding="utf-8"))
    checked_geometry_exports = verify_reserved_pool(pool, old_protocol)

    center = np.array([1.0, 0.0, 0.0])
    train = training_directions(center)
    evaluation = evaluation_directions(center)
    minimum_sampled_separation = float(angle_degrees(train, evaluation).min())
    theoretical_region_gap = (float(np.rad2deg(np.arccos(np.cos(np.deg2rad(
        EVALUATION_CAP_DEGREES + GUARD_BAND_DEGREES))))) - EVALUATION_CAP_DEGREES)
    if minimum_sampled_separation < GUARD_BAND_DEGREES - 1e-9:
        raise ValueError("sampled train/evaluation cameras violate the guard band")
    if abs(theoretical_region_gap - GUARD_BAND_DEGREES) > 1e-9:
        raise ValueError("the region-wide angular guard is inconsistent")
    train_angles = np.rad2deg(np.arccos(np.clip(train @ center, -1.0, 1.0)))
    eval_angles = np.rad2deg(np.arccos(np.clip(evaluation @ center, -1.0, 1.0)))
    pairwise_train = angle_degrees(train, train)
    pairwise_train += np.eye(len(train)) * 1000.0
    minimum_train_spacing = float(pairwise_train.min())

    training_views = view_rows(train, DISTANCES, "train")
    evaluation_views = view_rows(evaluation, DISTANCES, "eval")
    result = {
        "schema": 1,
        "status": "frozen_camera_split_only; image_scoring_disabled",
        "frozen_on": "2026-11-28",
        "purpose": "Supersede only the non-region-held-out camera split in the 2026-11-25 Poly Haven confirmation protocol; preserve its assets, references, metrics, and margins.",
        "quality_scored": False,
        "scoring_enabled": False,
        "pool_sha256": sha256(POOL),
        "legacy_protocol_sha256": sha256(OLD_PROTOCOL),
        "generator_sha256": sha256(__file__),
        "asset_counts": old_protocol["counts"],
        "verified_geometry_export_count": checked_geometry_exports,
        "verified_quality_scored_asset_count": 0,
        "camera_source_hashes": {
            TRAINING_SOURCE.relative_to(ROOT).as_posix(): sha256(TRAINING_SOURCE),
            RENDERING_SOURCE.relative_to(ROOT).as_posix(): sha256(RENDERING_SOURCE),
        },
        "legacy_camera_source_hash_match": {
            path: sha256(ROOT / path) == expected
            for path, expected in old_protocol["protocol_source_sha256"].items()
            if path in (TRAINING_SOURCE.relative_to(ROOT).as_posix(),
                        RENDERING_SOURCE.relative_to(ROOT).as_posix())
        },
        "camera_split": {
            "coordinate_convention": "Y-up, camera target at origin, eye = distance * unit direction; same bounds normalization as frozen controls",
            "evaluation_region": {
                "shape": "one contiguous spherical cap",
                "center_direction": center.tolist(),
                "angular_radius_degrees": EVALUATION_CAP_DEGREES,
                "direction_count": EVALUATION_DIRECTION_COUNT,
                "sampling": "equal-area radial samples with golden-angle azimuth",
                "directions": evaluation.tolist(),
                "sampled_polar_angle_range_degrees": [float(eval_angles.min()),
                                                       float(eval_angles.max())],
            },
            "guard_band_degrees": GUARD_BAND_DEGREES,
            "training_region": {
                "minimum_angle_from_cap_center_degrees": EVALUATION_CAP_DEGREES + GUARD_BAND_DEGREES,
                "candidate_set": "32,768-point Fibonacci sphere; retain directions outside the evaluation cap plus guard band",
                "selection": "seed nearest the cap boundary at the positive-Z tangent, then deterministic farthest-point sampling by maximum-minimum angular separation",
                "candidate_phase_radians": FIBONACCI_PHASE,
                "candidate_count": FIBONACCI_COUNT,
                "direction_count": TRAIN_DIRECTION_COUNT,
                "directions": train.tolist(),
                "sampled_polar_angle_range_degrees": [float(train_angles.min()),
                                                       float(train_angles.max())],
                "minimum_pairwise_direction_spacing_degrees": minimum_train_spacing,
            },
            "distance_bands": list(DISTANCES),
            "training_count": len(training_views),
            "evaluation_count": len(evaluation_views),
            "training_views": training_views,
            "evaluation_views": evaluation_views,
            "minimum_sampled_train_to_eval_angle_degrees": minimum_sampled_separation,
            "minimum_continuous_region_gap_degrees": theoretical_region_gap,
        },
        "limits": [
            "Camera manifest only; it does not authorize image-quality scoring.",
            "The confirmation method and development gate remain unresolved.",
            "The current rendering source hash differs from the legacy protocol source hash; a final scorer must pin its current source and binary separately before any scoring.",
            "The view split tests per-asset fitting on unseen directions; it does not test transfer of a cross-asset learned model.",
            "No equal-time, hardware-GPU, mobile, temporal, or human-preference evidence is added.",
        ],
    }
    OUTPUT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n",
                      encoding="utf-8", newline="\n")

    markdown = f"""# Poly Haven region-blocked camera manifest

Frozen 2026-11-28 as a camera-split supplement only. The original 30-model
confirmation pool remains unscored and scoring remains disabled until a method
passes its development gate.

## Split

- Assets: 30 Poly Haven CC0 models, 25 source-family groups, nine categories.
- Evaluation: 12 equal-area directions inside one contiguous spherical cap
  centered at `{center.tolist()}`, with a {EVALUATION_CAP_DEGREES:.0f}-degree
  radius; render each at distances {DISTANCES[0]:.1f} and {DISTANCES[1]:.1f}.
- Training: {TRAIN_DIRECTION_COUNT} maximin directions outside the cap plus a
  {GUARD_BAND_DEGREES:.0f}-degree guard band; render at both distance bands.
- The sampled train/evaluation separation is
  {minimum_sampled_separation:.2f} degrees. The continuous cap-to-training
  region gap is at least {theoretical_region_gap:.2f} degrees.
- Counts: {len(training_views)} training camera-distance pairs and
  {len(evaluation_views)} evaluation camera-distance pairs per asset.

All 30 assets' five frozen geometry/material exports were re-hash-checked
({checked_geometry_exports} files); zero assets had been image-quality scored.
The 30-model pool and legacy confirmation protocol hashes are recorded in the
JSON manifest. The current camera-fitting and rendering source hashes are
recorded too. The rendering source no longer matches the legacy protocol's
source hash, so a future final scorer must freeze its current source and binary
before any scoring.

This file supersedes only the old sampled-view split. It does not update the
asset pool, method, renderer settings, metrics, margins, or authorize scoring.
No rendering or image-quality computation was performed.

Reproduce with `python tools/mmtrain/freeze_polyhaven_region_blocked_views.py`.
Generator SHA-256: `{sha256(__file__)}`. Camera manifest SHA-256:
`{sha256(OUTPUT)}`.

See [the original frozen confirmation protocol](POLYHAVEN_CONFIRMATION_PROTOCOL_20261125.md),
[the unscored asset pool](POLYHAVEN_CONFIRMATION_POOL_20261125.md), and the
[machine-readable camera manifest](polyhaven_region_blocked_views_20261128.json).
"""
    REPORT.write_text(markdown, encoding="utf-8", newline="\n")
    print(json.dumps({
        "status": result["status"],
        "quality_scored": False,
        "scoring_enabled": False,
        "assets": len(old_protocol["assets"]),
        "geometry_exports_verified": checked_geometry_exports,
        "training_views": len(training_views),
        "evaluation_views": len(evaluation_views),
        "sampled_minimum_separation_degrees": minimum_sampled_separation,
        "continuous_region_gap_degrees": theoretical_region_gap,
        "report": REPORT.relative_to(ROOT).as_posix(),
        "manifest": OUTPUT.relative_to(ROOT).as_posix(),
    }, indent=2))


if __name__ == "__main__":
    main()

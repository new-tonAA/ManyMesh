#!/usr/bin/env python3
"""Independently recompute training-only losses and geometry checks."""

import hashlib
import json
from pathlib import Path

import numpy as np
import torch

import run_fsr1_multicut_secant_optimizer as probe
from fsr1_mobile_torch import fsr1_mobile


ROOT = probe.ROOT
OUT = ROOT / "out/fsr1-feasible-step-diagnostic-20261128"
RESULT = OUT / "result.json"
DERIVATIVES = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json"
AUDIT = OUT / "audit.json"
NORMAL_FLOOR = 0.20
TRAIN_VIEWS = range(8)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    torch.set_num_threads(2)
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    derivatives = json.loads(DERIVATIVES.read_text(encoding="utf-8"))
    archive = np.load(probe.GEOMETRY / "frozen_geometry_and_directions.npz",
                      allow_pickle=False)
    targets = [probe.read_rgb(probe.DATA / "source_reference" /
                              f"frame_v{index:02d}.png")
               for index in TRAIN_VIEWS]
    baseline_camera = probe.camera_rows(probe.DATA / "source_reference" / "cameras.txt")
    rows, per_arm = [], {}

    for arm, arm_data in result["arms"].items():
        arm_rows = []
        for candidate in arm_data["candidates"]:
            fraction = candidate["fraction_of_geometry_max"]
            name = f"{arm}_safe_{fraction:g}"
            candidate_dir = OUT / "candidates" / name
            candidate_entities = []
            for saved in candidate["entities"]:
                key = saved["key"]
                if key.startswith("mmlg_"):
                    index = {"mmlg_0.25": 0, "mmlg_0.50": 1,
                             "mmlg_0.75": 2}[key]
                    ids = archive[f"mm_cut_{index}_union_ids"].astype(np.int64)
                    base = archive["union_positions"].astype(np.float64)[ids]
                    faces = archive[f"mm_cut_{index}_faces"].astype(np.int64)
                    locked = archive[f"mm_cut_{index}_locked"].astype(bool)
                else:
                    index = int(key.split("_")[1])
                    base = archive[f"control_{index}_positions"].astype(np.float64)
                    faces = archive[f"control_{index}_faces"].astype(np.int64)
                    locked = archive[f"control_{index}_locked"].astype(bool)

                obj = candidate_dir / f"{key}.obj"
                positions, parsed_faces = probe.read_obj(obj)
                if not np.array_equal(parsed_faces, faces):
                    raise AssertionError(f"face list changed: {key}")
                if not np.array_equal(positions[locked], base[locked]):
                    raise AssertionError(f"locked vertices moved: {key}")
                displacement = np.linalg.norm(positions - base, axis=1)
                ratio = probe.min_normal_ratio(base, positions, faces)
                if ratio < NORMAL_FLOOR or displacement.max() > 0.012 + 1e-9:
                    raise AssertionError(f"geometry constraint failed: {key}")

                input_dir = candidate_dir / key / "input"
                if probe.camera_rows(input_dir / "cameras.txt") != baseline_camera:
                    raise AssertionError(f"camera manifest changed: {key}")
                frame_hashes = []
                losses = []
                for view in TRAIN_VIEWS:
                    frame = input_dir / f"frame_v{view:02d}.png"
                    frame_hashes.append(digest(frame))
                    if frame_hashes[-1] != saved["input_capture_sha256"][view]:
                        raise AssertionError(f"training input hash mismatch: {key}, view {view}")
                    image = probe.read_rgb(frame)
                    output = fsr1_mobile(torch.from_numpy(image.copy())).detach().numpy().clip(0, 1)
                    losses.append(float(np.mean((output - targets[view]) ** 2)))
                mean_loss = float(np.mean(losses))
                delta = mean_loss - saved["training_loss"]
                if abs(delta) > 1e-10:
                    raise AssertionError(f"loss mismatch {key}: {delta}")
                obj_hash_matches = digest(obj) == saved["obj_sha256"]
                if not obj_hash_matches:
                    raise AssertionError(f"candidate OBJ hash mismatch: {key}")
                candidate_entities.append({
                    "key": key,
                    "recorded_training_mse": saved["training_loss"],
                    "recomputed_training_mse": mean_loss,
                    "max_abs_loss_difference": abs(delta),
                    "training_input_hashes_match": True,
                    "face_list_preserved": True,
                    "locked_vertices_exact": True,
                    "minimum_normal_ratio": ratio,
                    "maximum_displacement": float(displacement.max()),
                    "obj_sha256_matches": obj_hash_matches,
                })
            arm_rows.append({"fraction_of_geometry_max": fraction,
                             "entities": candidate_entities})
            rows.extend(candidate_entities)
        per_arm[arm] = arm_rows

    base_losses = derivatives["base_results"]
    descent_by_entity = {}
    for arm, arm_data in result["arms"].items():
        for entity_key in [entry["key"] for row in arm_data["candidates"]
                           for entry in row["entities"]]:
            if entity_key in descent_by_entity:
                continue
            baseline = float(base_losses[entity_key]["training_loss"])
            vals = [entry["recomputed_training_mse"] for row in per_arm[arm]
                    for entry in row["entities"] if entry["key"] == entity_key]
            descent_by_entity[entity_key] = {
                "baseline_training_mse": baseline,
                "candidate_training_mse": vals,
                "has_strict_training_descent": any(value < baseline for value in vals),
            }
    all_controls_descend = all(
        descent_by_entity[key]["has_strict_training_descent"]
        for key in descent_by_entity if key.startswith("control_")
    )
    all_mmlg_cuts_descend = all(
        descent_by_entity[key]["has_strict_training_descent"]
        for key in descent_by_entity if key.startswith("mmlg_")
    )
    audit = {
        "schema": 1,
        "status": "audit_pass",
        "result_sha256": digest(RESULT),
        "audit_runner_sha256": digest(__file__),
        "heldout_images_read": False,
        "training_capture_count": len(rows),
        "training_input_frames_recomputed": len(rows) * len(TRAIN_VIEWS),
        "all_obj_hashes_match": all(row["obj_sha256_matches"] for row in rows),
        "all_training_metrics_recomputed_within_1e-10": True,
        "all_camera_manifests_match": True,
        "all_geometry_constraints_pass": True,
        "per_entity": descent_by_entity,
        "all_mmlg_cuts_have_training_descent": all_mmlg_cuts_descend,
        "all_exact_face_controls_have_training_descent": all_controls_descend,
        "decision": ("eligible_for_a_new_frozen_development_protocol_only"
                     if all_mmlg_cuts_descend and all_controls_descend else
                     "no_heldout_or_confirmation_scoring"),
        "limits": [
            "training-only verification on one reused source mesh",
            "no quality, generalization, hardware, mobile, or novelty claim",
        ],
    }
    AUDIT.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Training-only geometry-feasible step-size diagnostic for the frozen FSR1 study."""

import hashlib
import json
import subprocess
import time
from pathlib import Path

import numpy as np
import torch
from scipy.sparse import coo_matrix, diags, eye

import optimize_fsr1_multicut_secant as optimizer
import run_fsr1_multicut_secant_optimizer as probe


ROOT = probe.ROOT
GEOMETRY = probe.GEOMETRY
DATA = probe.DATA
DERIVATIVES = probe.RECEIPT
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_PROTOCOL.md"
OUT = ROOT / "out/fsr1-feasible-step-diagnostic-20261128"
RESULT = OUT / "result.json"
BASELINE_HASH = "1377d6563e4504e6f9086037ba37ca8852337272145d894b89a12384d3fea71c"
PREFLIGHT_HASH = "eb2f1e5fd64cb47f386fabc6844a23f641c13e013b6fa86f700f5da48c0d3ca3"
ORIGINAL_PROTOCOL_HASH = "db46e312fb53dcbb4491b2372a56f816ec5a401a910cf929d4d1fd73cc061b88"
SOURCE = ROOT / "out/stream-rate-distortion-preflight-20261127/84736/source.obj"
SOURCE_HASH = "b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c"
TRAIN_VIEWS = range(8)
SCALE_FRACTIONS = (1.0, 0.5, 0.25)
NORMAL_FLOOR = 0.20
BISECTION_STEPS = 50
GEOMETRY_SCAN_STEPS = 1024


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def graph_operator(vertex_count, edges):
    edges = np.unique(np.sort(np.asarray(edges, dtype=np.int64), axis=1), axis=0)
    src = np.concatenate((edges[:, 0], edges[:, 1]))
    dst = np.concatenate((edges[:, 1], edges[:, 0]))
    adjacency = coo_matrix((np.ones(len(src)), (src, dst)),
                           shape=(vertex_count, vertex_count)).tocsc()
    degree = np.asarray(adjacency.sum(axis=1)).ravel()
    return (eye(vertex_count, format="csc") + 4.0 *
            (diags(degree, format="csc") - adjacency)).tocsc()


def quantize_obj(points):
    return np.asarray([[float(f"{value:.9g}") for value in row]
                       for row in points], dtype=np.float64)


def geometry_rows(points, faces, locked):
    del faces, locked
    return quantize_obj(points)


def safe_ratio(base, step, scalar, faces):
    moved = quantize_obj(base + scalar * step)
    return probe.min_normal_ratio(base, moved, faces)


def max_legal_scalar(base, step, face_sets):
    def minimum_ratio(scalar):
        ratios = [safe_ratio(base, step, scalar, faces) for faces in face_sets]
        return min(ratios)

    previous = 0.0
    first_invalid = None
    for index in range(1, GEOMETRY_SCAN_STEPS + 1):
        scalar = index / GEOMETRY_SCAN_STEPS
        if minimum_ratio(scalar) < NORMAL_FLOOR:
            first_invalid = scalar
            break
        previous = scalar
    if first_invalid is None:
        return 1.0, minimum_ratio(1.0)
    lo, hi = previous, first_invalid
    for _ in range(BISECTION_STEPS):
        mid = (lo + hi) * 0.5
        if minimum_ratio(mid) >= NORMAL_FLOOR:
            lo = mid
        else:
            hi = mid
    return lo, minimum_ratio(lo)


def make_updates(entities, receipt, archive):
    ids = archive["union_global_ids"].astype(np.int64)
    union_base = geometry_rows(archive["union_positions"].astype(np.float64),
                               np.empty((0, 3), dtype=np.int64),
                               np.zeros(len(ids), dtype=bool))
    union_locked = archive["union_locked"].astype(bool)
    mm_edges = archive["mm_graph_edges"].astype(np.int64)
    A_shared = graph_operator(len(union_base), mm_edges)
    keys = [f"mmlg_{value}" for value in ("0.25", "0.50", "0.75")]
    predicted = receipt["directions"]
    shared_slopes = np.mean([[row["predicted_derivative"] for row in predicted[key]]
                             for key in keys], axis=0)
    shared_directions = np.load(GEOMETRY / "mm_directions.npy",
                                 allow_pickle=False).astype(np.float64)
    shared_q = np.mean(shared_slopes[:, None, None] * shared_directions, axis=0)
    shared_step = -(A_shared @ shared_q)
    shared_step[union_locked] = 0.0
    maximum = float(np.linalg.norm(shared_step, axis=1).max())
    if not np.isfinite(maximum) or maximum <= 0:
        raise ValueError("shared secant update is empty")
    shared_step *= min(1.0, 0.002 / maximum)

    updates = {"mmlg_shared": {"base": union_base, "step": shared_step,
                               "locked": union_locked, "entities":
                               [item for item in entities if item["family"] == "mmlg"],
                               "face_sets": [item["union_ids"][item["faces"]]
                                             for item in entities
                                             if item["family"] == "mmlg"]}}
    for index in range(3):
        key = f"control_{index}_{(2286, 5290, 7934)[index]}"
        entity = next(item for item in entities if item["key"] == key)
        slopes = np.asarray([row["predicted_derivative"] for row in predicted[key]])
        q = np.mean(slopes[:, None, None] * entity["directions"], axis=0)
        edges = optimizer.edges_from_faces(entity["faces"])
        operator_matrix = graph_operator(len(entity["positions"]), edges)
        step = -(operator_matrix @ q)
        step[entity["locked"]] = 0.0
        maximum = float(np.linalg.norm(step, axis=1).max())
        if not np.isfinite(maximum) or maximum <= 0:
            raise ValueError(f"control update is empty: {key}")
        step *= min(1.0, 0.002 / maximum)
        updates[key] = {"base": geometry_rows(entity["positions"], entity["faces"],
                                               entity["locked"]),
                        "step": step, "locked": entity["locked"],
                        "entities": [entity], "face_sets": [entity["faces"]]}
    updates["mmlg_shared"]["base"] = union_base
    return updates


def main():
    torch.set_num_threads(2)
    if OUT.exists():
        raise FileExistsError(f"refusing to overwrite diagnostic output: {OUT}")
    receipt = json.loads(DERIVATIVES.read_text(encoding="utf-8"))
    if receipt.get("status") != "directional_gate_pass":
        raise ValueError("source derivative gate is not passed")
    if digest(DERIVATIVES) != BASELINE_HASH:
        raise ValueError("the frozen derivative receipt changed")
    if receipt["preflight_sha256"] != PREFLIGHT_HASH:
        raise ValueError("derivative receipt is not bound to the frozen geometry preflight")
    if receipt["protocol_sha256"] != ORIGINAL_PROTOCOL_HASH:
        raise ValueError("derivative receipt is not bound to the closed optimizer protocol")
    if receipt["runner_sha256"] != digest(ROOT / "tools/mmtrain/run_fsr1_multicut_secant_optimizer.py"):
        raise ValueError("renderer/derivative runner changed since the frozen study")
    if digest(SOURCE) != SOURCE_HASH:
        raise ValueError("the pinned source mesh changed")
    bench_hash = subprocess.run(
        ["wsl.exe", "-d", probe.DISTRO, "-u", "root", "--exec", "sha256sum", probe.BENCH],
        capture_output=True, text=True, check=True).stdout.split()[0]
    if bench_hash != probe.BENCH_SHA256:
        raise ValueError(f"mm_bench binary hash changed: {bench_hash}")

    archive = np.load(GEOMETRY / "frozen_geometry_and_directions.npz", allow_pickle=False)
    entities = probe.make_geometry_sets()
    updates = make_updates(entities, receipt, archive)
    reference_dir = DATA / "source_reference"
    cameras = probe.camera_rows(reference_dir / "cameras.txt")
    targets = [probe.read_rgb(reference_dir / f"frame_v{view:02d}.png")
               for view in TRAIN_VIEWS]
    baseline = receipt["base_results"]

    OUT.mkdir(parents=True)
    (OUT / "candidates").mkdir()
    result = {
        "schema": 1,
        "status": "running",
        "protocol_sha256": digest(PROTOCOL),
        "runner_sha256": digest(__file__),
        "derivative_receipt_sha256": digest(DERIVATIVES),
        "preflight_sha256": PREFLIGHT_HASH,
        "original_optimizer_protocol_sha256": ORIGINAL_PROTOCOL_HASH,
        "source_sha256": digest(SOURCE),
        "geometry_archive_sha256": digest(GEOMETRY / "frozen_geometry_and_directions.npz"),
        "renderer_binary_sha256": bench_hash,
        "baseline_reference_camera_sha256": digest(reference_dir / "cameras.txt"),
        "view_scope": {"training_indices_scored": list(TRAIN_VIEWS),
                       "heldout_indices_read_or_scored": False},
        "normal_floor": NORMAL_FLOOR,
        "bisection_steps": BISECTION_STEPS,
        "scale_fractions": list(SCALE_FRACTIONS),
        "arms": {},
        "limits": [
            "single reused Thingi10K train asset 84736",
            "training loss only; no held-out images or metrics",
            "Vulkan llvmpipe software rendering, not hardware evidence",
            "diagnostic only; not a contribution or quality result",
        ],
    }
    RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    started = time.perf_counter()

    for arm, update in updates.items():
        base = update["base"]
        step = update["step"]
        arm_entities = update["entities"]
        face_sets = update["face_sets"]
        maximum_scalar, at_max_ratio = max_legal_scalar(base, step, face_sets)
        arm_result = {
            "geometry_max_scalar": float(maximum_scalar),
            "minimum_normal_ratio_at_max": float(at_max_ratio),
            "baseline_training_loss": (float(np.mean([baseline[entity["key"]]["training_loss"]
                                                       for entity in arm_entities]))
                                       if arm == "mmlg_shared" else
                                       float(baseline[arm_entities[0]["key"]]["training_loss"])),
            "candidates": [],
        }
        result["arms"][arm] = arm_result
        RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        if maximum_scalar <= 1e-8:
            arm_result["status"] = "no_positive_geometry_feasible_step"
            continue

        seen = set()
        for fraction in SCALE_FRACTIONS:
            scalar = maximum_scalar * fraction
            scalar_key = round(scalar, 15)
            if scalar_key in seen:
                continue
            seen.add(scalar_key)
            candidate_name = f"{arm}_safe_{fraction:g}"
            row = {"fraction_of_geometry_max": fraction,
                   "scalar": float(scalar), "entities": []}
            candidate_dir = OUT / "candidates" / candidate_name
            candidate_dir.mkdir()
            for entity in arm_entities:
                if arm == "mmlg_shared":
                    moved_union = quantize_obj(base + scalar * step)
                    positions = moved_union[entity["union_ids"]]
                else:
                    positions = quantize_obj(base + scalar * step)
                obj = candidate_dir / f"{entity['key']}.obj"
                probe.save_obj(obj, positions, entity["faces"])
                parsed, faces = probe.read_obj(obj)
                if not np.array_equal(faces, entity["faces"]):
                    raise ValueError(f"serialized faces changed for {entity['key']}")
                if not np.array_equal(parsed[entity["locked"]],
                                      entity["positions"][entity["locked"]]):
                    raise ValueError(f"locked coordinates changed for {entity['key']}")
                ratio = probe.min_normal_ratio(entity["positions"], parsed, faces)
                displacement = np.linalg.norm(parsed - entity["positions"], axis=1)
                if ratio < NORMAL_FLOOR or float(displacement.max()) > 0.012 + 1e-9:
                    raise ValueError(f"serialized geometry is ineligible for {entity['key']}")
                capture = probe.run_capture(
                    obj, candidate_dir / entity["key"] / "input", "input", cameras)
                losses = []
                for view in TRAIN_VIEWS:
                    image = probe.read_rgb(ROOT / capture["frames"][view])
                    output = probe.fsr1_mobile(torch.from_numpy(image.copy())).numpy().clip(0, 1)
                    losses.append(float(np.mean((output - targets[view]) ** 2)))
                row["entities"].append({
                    "key": entity["key"],
                    "training_loss_by_view": losses,
                    "training_loss": float(np.mean(losses)),
                    "minimum_oriented_normal_ratio": float(ratio),
                    "maximum_displacement": float(displacement.max()),
                    "obj_sha256": digest(obj),
                    "input_capture_sha256": capture["frame_sha256"],
                    "capture_seconds": capture["elapsed_seconds"],
                })
            row["training_loss"] = float(np.mean([item["training_loss"]
                                                   for item in row["entities"]]))
            row["strict_training_descent"] = row["training_loss"] < arm_result["baseline_training_loss"]
            arm_result["candidates"].append(row)
            RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        arm_result["status"] = ("has_training_feasible_descent"
                                 if any(row["strict_training_descent"]
                                        for row in arm_result["candidates"])
                                 else "no_training_feasible_descent")
        RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    mmlg_keys = [key for key in result["arms"] if key.startswith("mmlg_")]
    control_keys = [key for key in result["arms"] if key.startswith("control_")]
    result["decision"] = (
        "geometry_safe_scale_schedule_can_reach_training_descent_for_every_arm"
        if all(result["arms"][key]["status"] == "has_training_feasible_descent"
               for key in mmlg_keys + control_keys)
        else "stop_no_authorization_for_heldout_or_confirmation_scoring")
    result["status"] = "completed_training_only_diagnostic"
    result["elapsed_seconds"] = time.perf_counter() - started
    RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "decision": result["decision"],
                      "elapsed_seconds": result["elapsed_seconds"],
                      "arms": {key: {"safe_scalar": value["geometry_max_scalar"],
                                     "status": value["status"],
                                     "baseline": value["baseline_training_loss"],
                                     "candidate_losses": [row["training_loss"]
                                                          for row in value["candidates"]]}
                               for key, value in result["arms"].items()}}, indent=2))


if __name__ == "__main__":
    main()

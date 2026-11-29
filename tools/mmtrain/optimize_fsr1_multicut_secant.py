#!/usr/bin/env python3
"""Build one frozen graph-preconditioned update and score held-out FSR1 images."""

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import psutil
import torch
from PIL import Image
from scipy.sparse import coo_matrix, diags, eye
from scipy.stats import spearmanr
from skimage.metrics import structural_similarity

import run_fsr1_multicut_secant_optimizer as probe

ROOT = probe.ROOT
DATA = probe.DATA
GEOMETRY = probe.GEOMETRY
PROTOCOL = probe.PROTOCOL
PREFLIGHT = probe.PREFLIGHT
DERIVATIVES = probe.RECEIPT
OUT = DATA / "optimizer-v4"
RESULT = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_RESULT.json"
TARGETS = None
TRAIN_VIEWS, HELDOUT_VIEWS = range(8), range(8, 12)
MULTIPLIERS = (1.0, 0.5, 0.25, 0.125)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def boundary_edges(faces):
    edges = np.sort(np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]],
                                    faces[:, [2, 0]]), axis=0), axis=1)
    unique, counts = np.unique(edges, axis=0, return_counts=True)
    return unique[counts == 1]


def audit_geometry(base, moved, faces, locked, epsilon):
    if moved.shape != base.shape or np.any(~np.isfinite(moved)):
        raise ValueError("candidate has invalid position dimensions or values")
    if faces.ndim != 2 or faces.shape[1] != 3 or len(faces) == 0:
        raise ValueError("candidate has invalid triangle array")
    if faces.min() < 0 or faces.max() >= len(moved):
        raise ValueError("candidate face index out of range")
    if not np.array_equal(moved[locked], base[locked]):
        raise ValueError("candidate moved a locked vertex")
    displacement = np.linalg.norm(moved - base, axis=1)
    if float(displacement.max()) > 0.012 + 1e-9:
        raise ValueError("candidate exceeded the total 0.012 source-radius displacement cap")
    ratio = probe.min_normal_ratio(base, moved, faces)
    if ratio < 0.20:
        raise ValueError(f"candidate oriented normal ratio {ratio} below 0.20")
    base_edges = boundary_edges(faces)
    candidate_edges = boundary_edges(faces)
    if not np.array_equal(base_edges, candidate_edges):
        raise ValueError("candidate boundary topology changed")
    ordered = np.sort(faces, axis=1)
    if len(np.unique(ordered, axis=0)) != len(faces):
        raise ValueError("candidate has duplicate index triangles")
    return {"faces": int(len(faces)), "vertices": int(len(moved)),
            "locked_vertices": int(locked.sum()),
            "locked_max_displacement": float(displacement[locked].max()) if locked.any() else 0.0,
            "max_displacement": float(displacement.max()),
            "minimum_oriented_normal_ratio": ratio,
            "boundary_edges": int(len(candidate_edges)), "topology_pass": True}


def graph_operator(vertex_count, edges):
    edges = np.unique(np.sort(np.asarray(edges, dtype=np.int64), axis=1), axis=0)
    src = np.concatenate((edges[:, 0], edges[:, 1]))
    dst = np.concatenate((edges[:, 1], edges[:, 0]))
    adjacency = coo_matrix((np.ones(len(src)), (src, dst)),
                           shape=(vertex_count, vertex_count)).tocsc()
    degree = np.asarray(adjacency.sum(axis=1)).ravel()
    return (eye(vertex_count, format="csc") + 4.0 *
            (diags(degree, format="csc") - adjacency)).tocsc()


def edges_from_faces(faces):
    return np.unique(np.sort(np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]],
                                             faces[:, [2, 0]]), axis=0), axis=1), axis=0)


def image_loss(image, target):
    return float(np.mean((image - target) ** 2))


def cpu_fsr_loss(input_path, target):
    source = torch.from_numpy(probe.read_rgb(input_path).copy())
    with torch.no_grad():
        output = fsr = probe.fsr1_mobile(source).numpy().clip(0, 1)
    return image_loss(output, target)


def metric_pair(reference_path, candidate_path):
    reference = probe.read_rgb(reference_path).astype(np.float64)
    candidate = probe.read_rgb(candidate_path).astype(np.float64)
    difference = reference - candidate
    mse = float(np.mean(difference * difference))
    _, ssim_map = structural_similarity(reference, candidate, channel_axis=2,
                                        data_range=1.0, full=True)
    from flip_evaluator import evaluate as flip_evaluate
    _, flip_mean, _ = flip_evaluate(
        str(reference_path), str(candidate_path), "LDR", inputsRGB=True,
        applyMagma=False, computeMeanError=True, parameters={"ppd": 67.0})
    reference_mask = np.max(reference, axis=2) > (8.0 / 255.0)
    candidate_mask = np.max(candidate, axis=2) > (8.0 / 255.0)
    return {"mse": mse,
            "psnr_db": 120.0 if mse == 0 else float(10.0 * np.log10(1.0 / mse)),
            "ssim": float(ssim_map.mean()), "ldr_flip": float(flip_mean),
            "silhouette_xor_fraction": float(np.mean(reference_mask != candidate_mask))}


def aggregate_metrics(rows):
    mean = {key: float(np.mean([row[key] for row in rows]))
            for key in ("mse", "ssim", "ldr_flip", "silhouette_xor_fraction")}
    mean["psnr_db"] = 120.0 if mean["mse"] == 0 else float(10.0 * np.log10(1.0 / mean["mse"]))
    return mean


def render_geometry(entity, positions, name, cameras):
    obj = OUT / "candidate_geometry" / f"{name}.obj"
    probe.save_obj(obj, positions, entity["faces"])
    parsed, faces = probe.read_obj(obj)
    if not np.array_equal(faces, entity["faces"]):
        raise ValueError(f"candidate OBJ changed face topology: {name}")
    if not np.array_equal(parsed[entity["locked"]], entity["positions"][entity["locked"]]):
        raise ValueError(f"candidate OBJ changed locked vertices: {name}")
    try:
        stats = audit_geometry(entity["positions"], parsed, faces, entity["locked"], 0.0)
    except ValueError as error:
        return {"eligible": False, "rejection_reason": str(error), "obj": obj,
                "positions": parsed}
    inputs = probe.run_capture(obj, OUT / "line_search" / name / "input", "input", cameras)
    train_losses = [cpu_fsr_loss(ROOT / inputs["frames"][view], TARGETS[view])
                    for view in TRAIN_VIEWS]
    return {"eligible": True, "obj": obj, "positions": parsed, "geometry": stats,
            "input_capture": inputs, "training_loss": float(np.mean(train_losses))}


def main():
    torch.set_num_threads(2)
    if (OUT.exists() and any(OUT.iterdir())) or RESULT.exists():
        raise FileExistsError("refusing to overwrite optimizer artifacts")
    derivative_receipt = json.loads(DERIVATIVES.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    if derivative_receipt.get("status") != "directional_gate_pass":
        raise ValueError("directional derivative gates did not pass")
    if derivative_receipt["protocol_sha256"] != sha(PROTOCOL):
        raise ValueError("derivative result no longer matches the frozen protocol")
    if derivative_receipt["preflight_sha256"] != sha(PREFLIGHT):
        raise ValueError("derivative result no longer matches frozen geometry preflight")
    if derivative_receipt["runner_sha256"] != sha(ROOT / "tools/mmtrain/run_fsr1_multicut_secant_optimizer.py"):
        raise ValueError("derivative runner has changed since the result was recorded")
    entities = probe.make_geometry_sets()
    OUT.mkdir(parents=True, exist_ok=True)
    global_archive = np.load(GEOMETRY / "frozen_geometry_and_directions.npz", allow_pickle=False)
    global_edges = global_archive["mm_graph_edges"].astype(np.int64)
    many_ids = global_archive["union_global_ids"].astype(np.int64)
    union_initial = global_archive["union_positions"].astype(np.float64)
    union_locked = np.load(GEOMETRY / "mm_locked.npy", allow_pickle=False).astype(bool)
    A_shared = graph_operator(len(union_initial), global_edges)
    predicted = derivative_receipt["directions"]

    # One shared update uses equal weights for the three legal cuts.
    many_keys = [e["key"] for e in entities if e["family"] == "mmlg"]
    slopes = np.mean([[r["predicted_derivative"] for r in predicted[key]]
                      for key in many_keys], axis=0)
    d_shared = np.load(GEOMETRY / "mm_directions.npy", allow_pickle=False).astype(np.float64)
    q_shared = np.mean(slopes[:, None, None] * d_shared, axis=0)
    p_shared = -(A_shared @ q_shared)
    p_shared[union_locked] = 0.0
    max_shared = float(np.linalg.norm(p_shared, axis=1).max())
    if not np.isfinite(max_shared) or max_shared <= 0:
        raise ValueError("shared graph-preconditioned update is empty")
    p_shared *= min(1.0, 0.002 / max_shared)

    updates = {}
    for entity in entities:
        key = entity["key"]
        if entity["family"] == "mmlg":
            direction_map = entity["union_ids"]
            local_step = p_shared[direction_map]
            current = entity["positions"]
        else:
            slopes_control = np.asarray([r["predicted_derivative"] for r in predicted[key]])
            q = np.mean(slopes_control[:, None, None] * entity["directions"], axis=0)
            A = graph_operator(len(entity["positions"]), edges_from_faces(entity["faces"]))
            local_step = -(A @ q)
            local_step[entity["locked"]] = 0.0
            maximum = float(np.linalg.norm(local_step, axis=1).max())
            if not np.isfinite(maximum) or maximum <= 0:
                raise ValueError(f"empty control update for {key}")
            local_step *= min(1.0, 0.002 / maximum)
            current = entity["positions"]
        updates[key] = {"entity": entity, "step": local_step, "base": current}

    # The shared objective is the equal mean over the three cuts and eight train views.
    targets_dir = DATA / "source_reference"
    global TARGETS
    TARGETS = [probe.read_rgb(targets_dir / f"frame_v{view:02d}.png") for view in range(12)]
    cameras = probe.camera_rows(targets_dir / "cameras.txt")
    base_receipt = derivative_receipt["base_results"]
    accepted = {}
    line_search_log = []
    update_start = time.perf_counter()
    for multiplier in MULTIPLIERS:
        candidate_batch = {}
        for key, item in updates.items():
            if key in accepted:
                continue
            entity = item["entity"]
            candidate_positions = item["base"] + multiplier * item["step"]
            if entity["family"] == "mmlg":
                ids = entity["union_ids"]
                shared_positions = union_initial + multiplier * p_shared
                candidate_positions = shared_positions[ids]
            candidate_batch[key] = render_geometry(entity, candidate_positions,
                                                   f"{key}_m{multiplier:g}", cameras)
        active_many = [key for key in many_keys if key not in accepted]
        many_eligible = (all(candidate_batch[key]["eligible"] for key in active_many)
                         if active_many else True)
        many_loss = (float(np.mean([candidate_batch[key]["training_loss"] for key in many_keys]))
                     if many_eligible and active_many else None)
        group_rows = {"multiplier": multiplier, "mmlg_geometry_eligible": many_eligible,
                      "mmlg_rejections": {key: candidate_batch[key]["rejection_reason"]
                                          for key in many_keys if key in candidate_batch and
                                          not candidate_batch[key]["eligible"]},
                      "mmlg_pooled_training_loss": many_loss,
                      "control_training_losses": {
                          key: candidate_batch[key]["training_loss"] for key in updates
                          if key.startswith("control_") and key in candidate_batch and
                          candidate_batch[key]["eligible"]},
                      "control_rejections": {
                          key: candidate_batch[key]["rejection_reason"] for key in updates
                          if key.startswith("control_") and key in candidate_batch and
                          not candidate_batch[key]["eligible"]}}
        line_search_log.append(group_rows)
        if many_eligible and active_many:
            baseline = float(np.mean([base_receipt[k]["training_loss"] for k in many_keys]))
            if many_loss < baseline:
                for key in many_keys:
                    if key not in accepted:
                        accepted[key] = {**candidate_batch[key], "multiplier": multiplier,
                                         "baseline_training_loss": baseline}
        for key in updates:
            if key.startswith("control_") and key not in accepted:
                candidate = candidate_batch[key]
                if candidate["eligible"] and candidate["training_loss"] < float(base_receipt[key]["training_loss"]):
                    accepted[key] = {**candidate, "multiplier": multiplier,
                                     "baseline_training_loss": float(base_receipt[key]["training_loss"])}
        (OUT / "line_search.partial.json").write_text(
            json.dumps({"protocol_sha256": sha(PROTOCOL),
                        "derivative_receipt_sha256": sha(DERIVATIVES),
                        "line_search": line_search_log,
                        "accepted": {key: value["multiplier"] for key, value in accepted.items()}},
                       indent=2, allow_nan=False) + "\n",
            encoding="utf-8", newline="\n")
        many_display = f"{many_loss:.9g}" if many_loss is not None else "geometry-ineligible"
        print(f"line search {multiplier:g}: pooled MMLG {many_display}; "
              f"accepted {len(accepted)}/{len(updates)}", flush=True)
        if len(accepted) == len(updates):
            break
    if len(accepted) != len(updates):
        rejected = sorted(set(updates) - set(accepted))
        raise ValueError(f"no training-loss-decreasing legal update for: {rejected}")

    # Reuse a single shared candidate for all three cuts and audit exact shared coordinates.
    shared_multiplier = accepted[many_keys[0]]["multiplier"]
    if any(accepted[key]["multiplier"] != shared_multiplier for key in many_keys):
        raise ValueError("the three shared DAG cuts selected different line-search steps")
    shared_candidate = union_initial + shared_multiplier * p_shared
    if np.any(shared_candidate[union_locked] != union_initial[union_locked]):
        raise ValueError("shared update moved a union-locked vertex")
    for key in many_keys:
        entity = updates[key]["entity"]
        ids = entity["union_ids"]
        if not np.array_equal(accepted[key]["positions"], shared_candidate[ids]):
            raise ValueError("serialized cuts do not share exactly one candidate position field")

    # Final actual Filament FSR1 renders and held-out image metrics.
    final_rows, final_capture_seconds = {}, 0.0
    for key, candidate in accepted.items():
        entity = updates[key]["entity"]
        fsr = probe.run_capture(candidate["obj"], OUT / "final_fsr" / key, "fsr", cameras)
        final_capture_seconds += fsr["elapsed_seconds"]
        per_view = {}
        for view in HELDOUT_VIEWS:
            ref_path = targets_dir / f"frame_v{view:02d}.png"
            got_path = ROOT / fsr["frames"][view]
            per_view[str(view)] = metric_pair(ref_path, got_path)
        base_fsr = DATA / "base" / key / "fsr"
        base_per_view = {str(view): metric_pair(
            targets_dir / f"frame_v{view:02d}.png",
            base_fsr / f"frame_v{view:02d}.png") for view in HELDOUT_VIEWS}
        final_rows[key] = {
            "faces": int(len(entity["faces"])), "vertices": int(len(candidate["positions"])),
            "update_multiplier": candidate["multiplier"],
            "training_loss_before": candidate["baseline_training_loss"],
            "training_loss_after": candidate["training_loss"],
            "training_relative_reduction": 1.0 - candidate["training_loss"] / candidate["baseline_training_loss"],
            "geometry_audit": candidate["geometry"],
            "candidate_obj": str(candidate["obj"].relative_to(ROOT)),
            "candidate_obj_sha256": sha(candidate["obj"]),
            "candidate_obj_bytes": candidate["obj"].stat().st_size,
            "final_fsr_capture": fsr, "heldout_updated_per_view": per_view,
            "heldout_updated_mean": aggregate_metrics(list(per_view.values())),
            "heldout_raw_per_view": base_per_view,
            "heldout_raw_mean": aggregate_metrics(list(base_per_view.values())),
        }

    # Sampled geometry metrics use the original full source, never the DAG full-detail cut.
    from cluster_decoder_surface_quality import surface_metrics
    source_positions, source_faces = probe.read_obj(GEOMETRY / "source_normalized.obj")
    for key, candidate in accepted.items():
        final_rows[key]["surface_metrics"] = surface_metrics(
            (source_positions, source_faces),
            (candidate["positions"], updates[key]["entity"]["faces"]),
            sample_count=20000, seed=20261128)

    comparisons = []
    for index, many_key in enumerate(many_keys):
        control_keys = [key for key, item in updates.items()
                        if item["entity"]["budget"] == index and item["entity"]["family"] == "control"]
        if len(control_keys) != 1:
            raise ValueError(f"missing exact-face control for {many_key}")
        control_key = control_keys[0]
        many = final_rows[many_key]["heldout_updated_mean"]
        control = final_rows[control_key]["heldout_updated_mean"]
        comparisons.append({"face_budget": final_rows[many_key]["faces"],
                            "manymesh": many_key, "control": control_key,
                            "psnr_delta_db": many["psnr_db"] - control["psnr_db"],
                            "flip_delta": many["ldr_flip"] - control["ldr_flip"],
                            "ssim_delta": many["ssim"] - control["ssim"],
                            "silhouette_xor_delta": many["silhouette_xor_fraction"] - control["silhouette_xor_fraction"]})

    wins = sum(row["psnr_delta_db"] >= 0.10 and row["flip_delta"] <= -0.0003
               for row in comparisons)
    nonregressing = all(row["psnr_delta_db"] >= -0.50 and row["ssim_delta"] >= -0.001
                        for row in comparisons)
    passed = wins >= 2 and nonregressing
    rss = psutil.Process().memory_info().rss
    receipt = {
        "schema": 1, "status": "development_gate_pass" if passed else "development_gate_failed",
        "decision": "advance_to_asset_heldout_screen" if passed else "close_this_one_step_configuration",
        "protocol_sha256": sha(PROTOCOL), "preflight_sha256": sha(PREFLIGHT),
        "derivative_receipt_sha256": sha(DERIVATIVES),
        "optimizer_runner_sha256": sha(Path(__file__)),
        "directional_runner_sha256": derivative_receipt["runner_sha256"],
        "reference_obj_sha256": sha(GEOMETRY / "source_normalized.obj"),
        "reference_faces": int(len(source_faces)),
        "renderer": "Filament Vulkan under WSL2; software Vulkan, not mobile or hardware-GPU evidence",
        "torch_version": torch.__version__, "torch_device": "cpu",
        "line_search": line_search_log, "line_search_seconds": time.perf_counter() - update_start,
        "final_capture_seconds": final_capture_seconds,
        "peak_process_rss_bytes": int(rss), "entities": final_rows,
        "matched_comparisons": comparisons,
        "decision_gate": {"eligible_wins": wins, "required_wins": 2,
                          "nonregressing": nonregressing, "pass": passed,
                          "thresholds": {"psnr_delta_db_min": 0.10, "flip_delta_max": -0.0003,
                                         "psnr_regression_floor_db": -0.50,
                                         "ssim_regression_floor": -0.001}},
        "statistical_unit": "one Thingi10K train asset; four held-out views are correlated",
        "limitations": ["one train asset only", "software Vulkan renderer, not hardware GPU",
                        "no mobile-device evidence", "not a novelty or perceptual-preference claim"],
    }
    RESULT.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                      encoding="utf-8", newline="\n")
    (OUT / "result.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                                      encoding="utf-8", newline="\n")
    print(json.dumps({"status": receipt["status"], "decision": receipt["decision"],
                      "matched_comparisons": comparisons,
                      "decision_gate": receipt["decision_gate"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()

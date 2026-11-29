#!/usr/bin/env python3
"""Select and score one-shot feasible direction-search candidates under FSR1."""

import hashlib
import json
import time
from pathlib import Path

import numpy as np

import optimize_fsr1_multicut_secant as optimizer
import run_fsr1_multicut_secant_optimizer as probe


ROOT = probe.ROOT
GEOMETRY = probe.GEOMETRY
DATA = probe.DATA
PRELIGHT = ROOT / "tools/mmtrain/filament_fsr1_multicut_secant_optimizer_20261128_PREFLIGHT_FROZEN_V3.json"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_PROTOCOL_V3.md"
DERIVATIVES = probe.RECEIPT
GEOMETRY_AUDIT = ROOT / "out/fsr1-serialized-geometry-audit-20261128/result.json"
OUT = ROOT / "out/fsr1-random-feasible-search-20261128-v3"
RESULT = OUT / "result.json"
SOURCE = ROOT / "out/stream-rate-distortion-preflight-20261127/84736/source.obj"
SOURCE_SHA256 = "b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c"
DERIVATIVE_SHA256 = "1377d6563e4504e6f9086037ba37ca8852337272145d894b89a12384d3fea71c"
PREFLIGHT_SHA256 = "eb2f1e5fd64cb47f386fabc6844a23f641c13e013b6fa86f700f5da48c0d3ca3"
SOURCE_PROTOCOL_SHA256 = "db46e312fb53dcbb4491b2372a56f816ec5a401a910cf929d4d1fd73cc061b88"
GEOMETRY_AUDIT_SHA256 = "004ace993b04bd1a0eacd41e5e0d3883d5844c9b6802cec9d2ab9442a97b9363"
TRAIN_VIEWS = range(8)
HELDOUT_VIEWS = range(8, 12)
NORMAL_FLOOR = 0.20
SEARCH_INDICES = {
    "mmlg_0.25": [0, 1, 2, 3, 5, 6, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18],
    "mmlg_0.50": [0, 1, 2, 3, 5, 6, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18],
    "mmlg_0.75": [0, 1, 2, 3, 5, 6, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18],
    "control_0_2286": [0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17],
    "control_1_5290": [2, 3, 5, 7, 8, 11, 12, 13, 14, 16, 17, 19, 20, 27, 28, 29],
    "control_2_7934": [0, 2, 4, 10, 11, 12, 13, 14, 16, 19, 21, 22, 25, 26, 27, 28],
}


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def mean_mse(candidate_path, reference):
    candidate = probe.read_rgb(candidate_path)
    difference = candidate - reference
    return float(np.mean(difference * difference))


def capture_path(relative):
    return ROOT / Path(relative)


def entity_geometry(archive, key):
    if key.startswith("mmlg_"):
        index = {"mmlg_0.25": 0, "mmlg_0.50": 1, "mmlg_0.75": 2}[key]
        ids = archive[f"mm_cut_{index}_union_ids"].astype(np.int64)
        return {
            "positions": archive["union_positions"].astype(np.float64)[ids],
            "faces": archive[f"mm_cut_{index}_faces"].astype(np.int64),
            "locked": archive[f"mm_cut_{index}_locked"].astype(bool),
        }
    index = int(key.split("_")[1])
    return {
        "positions": archive[f"control_{index}_positions"].astype(np.float64),
        "faces": archive[f"control_{index}_faces"].astype(np.int64),
        "locked": archive[f"control_{index}_locked"].astype(bool),
    }


def candidate_record(receipt_row, key, sign):
    frames = receipt_row["captures"][sign]["fsr"]["frames"]
    hashes = receipt_row["captures"][sign]["fsr"]["frame_sha256"]
    if len(frames) != 12 or len(hashes) != 12:
        raise ValueError(f"expected 12 frozen FSR frames for {key} {sign}")
    obj = DATA / "directions" / key / f"d{receipt_row['direction']:02d}" / sign / "mesh.obj"
    if digest(obj) != receipt_row["geometry"][sign]["obj_sha256"]:
        raise ValueError(f"perturbed geometry hash mismatch: {key} {sign}")
    return {"frames": frames, "obj": obj, "epsilon": receipt_row["epsilon"],
            "frame_sha256": hashes,
            "normal_ratio_receipt": receipt_row["geometry"][sign]["minimum_normal_ratio"],
            "obj_sha256": receipt_row["geometry"][sign]["obj_sha256"]}


def verify_geometry(base, faces, locked, record, sign):
    positions, parsed_faces = probe.read_obj(record["obj"])
    if not np.array_equal(parsed_faces, faces):
        raise ValueError("candidate changed its frozen face list")
    if not np.array_equal(positions[locked], base[locked]):
        raise ValueError("candidate moved a locked vertex")
    ratio = probe.min_normal_ratio(base, positions, faces)
    if ratio < NORMAL_FLOOR:
        raise ValueError("candidate failed the oriented-normal floor")
    displacement = float(np.linalg.norm(positions - base, axis=1).max())
    if displacement > 0.001001:
        raise ValueError("candidate exceeds the frozen direction displacement cap")
    return {"face_count": int(len(faces)),
            "locked_vertices": int(locked.sum()),
            "minimum_oriented_normal_ratio": ratio,
            "maximum_displacement": displacement,
            "face_list_preserved": True,
            "locked_vertices_exact": True}


def audit_entity_pool_geometry(key, receipt, archive, allowed_indices):
    rows = receipt["directions"][key]
    base_file = DATA / "geometry" / f"{key}.obj"
    base, faces = probe.read_obj(base_file)
    geometry = entity_geometry(archive, key)
    if not np.array_equal(base, geometry["positions"]):
        raise ValueError(f"base vertex positions differ from the frozen archive: {key}")
    if not np.array_equal(faces, geometry["faces"]):
        raise ValueError(f"base face list differs from the frozen archive: {key}")
    locked = geometry["locked"]
    candidates = []
    for row in rows:
        if int(row["direction"]) not in allowed_indices:
            continue
        for sign in ("plus", "minus"):
            candidate = candidate_record(row, key, sign)
            candidate["geometry_audit"] = verify_geometry(base, faces, locked,
                                                           candidate, sign)
            candidate["direction"] = int(row["direction"])
            candidate["sign"] = sign
            candidate["epsilon"] = float(candidate["epsilon"])
            candidates.append(candidate)
    return candidates


def score_entity_pool(key, candidates, targets):
    scored = []
    for candidate in candidates:
        losses = []
        for view in TRAIN_VIEWS:
            output = capture_path(candidate["frames"][view])
            if digest(output) != candidate["frame_sha256"][view]:
                raise ValueError(f"FSR frame hash mismatch: {key} {candidate['sign']} v{view:02d}")
            losses.append(mean_mse(output, targets[view]))
        scored.append({
                "direction": candidate["direction"],
                "sign": candidate["sign"],
                "epsilon": candidate["epsilon"],
                "training_mse_by_view": losses,
                "training_mse": float(np.mean(losses)),
                "candidate": candidate,
            })
    return scored


def summarize_selection(key, chosen, candidate_pool, baseline):
    base_training_mse = float(baseline[key])
    return {"key": key,
            "baseline_training_mse": base_training_mse,
            "candidate_count": len(candidate_pool),
            "selected_direction": chosen["direction"],
            "selected_sign": chosen["sign"],
            "selected_epsilon": chosen["epsilon"],
            "selected_training_mse_by_view": chosen["training_mse_by_view"],
            "selected_training_mse": chosen["training_mse"],
            "strict_training_descent": chosen["training_mse"] < base_training_mse,
            "candidate_geometry": chosen["candidate"]["geometry_audit"],
            "selected_obj_sha256": chosen["candidate"]["obj_sha256"],
            "selected_frames": chosen["candidate"]["frames"],
            "all_candidate_losses": [
                {"direction": item["direction"], "sign": item["sign"],
                 "training_mse": item["training_mse"]} for item in candidate_pool],
            "checked_candidate_geometry_count": len(candidate_pool)}


def score_quality(selected, targets, arm):
    per_view = []
    for view in HELDOUT_VIEWS:
        ref = DATA / "source_reference" / f"frame_v{view:02d}.png"
        candidate_path = capture_path(selected["selected_frames"][view])
        per_view.append({"view": view, **optimizer.metric_pair(ref, candidate_path)})
    aggregate = optimizer.aggregate_metrics(per_view)
    return {"arm": arm, "per_view": per_view, "pooled": aggregate}


def main():
    if OUT.exists():
        raise FileExistsError(f"refusing to overwrite output: {OUT}")
    receipt = json.loads(DERIVATIVES.read_text(encoding="utf-8"))
    preflight = json.loads(PRELIGHT.read_text(encoding="utf-8"))
    geometry_audit = json.loads(GEOMETRY_AUDIT.read_text(encoding="utf-8"))
    if digest(DERIVATIVES) != DERIVATIVE_SHA256:
        raise ValueError("frozen derivative receipt hash mismatch")
    if digest(PRELIGHT) != PREFLIGHT_SHA256:
        raise ValueError("frozen geometry preflight hash mismatch")
    if digest(GEOMETRY_AUDIT) != GEOMETRY_AUDIT_SHA256:
        raise ValueError("serialized-geometry audit hash mismatch")
    if geometry_audit["status"] != "completed_serialized_geometry_audit":
        raise ValueError("serialized-geometry audit did not complete")
    if (geometry_audit["eligible_signed_candidate_count"] != 339 or
            geometry_audit["ineligible_signed_candidate_count"] != 45):
        raise ValueError("serialized-geometry audit counts changed")
    if digest(SOURCE) != SOURCE_SHA256 or preflight["source_sha256"] != SOURCE_SHA256:
        raise ValueError("frozen original source hash mismatch")
    if preflight["protocol_sha256"] != SOURCE_PROTOCOL_SHA256:
        raise ValueError("source preflight protocol binding mismatch")
    if receipt["status"] != "directional_gate_pass":
        raise ValueError("source directional gate is not passed")
    if receipt["preflight_sha256"] != PREFLIGHT_SHA256:
        raise ValueError("derivative receipt is not bound to the frozen preflight")
    if receipt["protocol_sha256"] != SOURCE_PROTOCOL_SHA256:
        raise ValueError("derivative receipt is not bound to the frozen source protocol")
    if receipt["runner_sha256"] != digest(ROOT / "tools/mmtrain/run_fsr1_multicut_secant_optimizer.py"):
        raise ValueError("derivative capture runner changed")
    bench_hash = receipt["mm_bench_sha256"]
    if bench_hash != probe.BENCH_SHA256:
        raise ValueError("captured-renderer binary hash mismatch")

    archive = np.load(GEOMETRY / "frozen_geometry_and_directions.npz", allow_pickle=False)
    keys = ["mmlg_0.25", "mmlg_0.50", "mmlg_0.75",
            "control_0_2286", "control_1_5290", "control_2_7934"]
    if any(len(receipt["directions"][key]) != 32 for key in keys):
        raise ValueError("every arm must contain the frozen 32-direction set")
    for key in keys:
        audited = geometry_audit["per_arm"][key]["valid_direction_indices"]
        if (len(SEARCH_INDICES[key]) != 16 or
                SEARCH_INDICES[key] != sorted(set(SEARCH_INDICES[key])) or
                not set(SEARCH_INDICES[key]).issubset(audited)):
            raise ValueError(f"frozen geometry-valid direction indices changed: {key}")

    OUT.mkdir(parents=True)
    result = {
        "schema": 1,
        "status": "training_selection_running",
        "decision": None,
        "protocol_sha256": digest(PROTOCOL),
        "runner_sha256": digest(__file__),
        "source_derivative_receipt_sha256": digest(DERIVATIVES),
        "source_preflight_sha256": digest(PRELIGHT),
        "serialized_geometry_audit_sha256": digest(GEOMETRY_AUDIT),
        "serialized_valid_direction_indices": SEARCH_INDICES,
        "source_sha256": SOURCE_SHA256,
        "renderer_binary_sha256": bench_hash,
        "candidate_method": "best_actual_FSR1_training_MSE_over_16_serialized_feasible_random_directions_and_two_signs",
        "heldout_images_read": False,
        "candidate_selection": {},
        "quality_metrics": None,
        "limitations": [
            "retrospective development screen over previously captured perturbations",
            "one reused Thingi10K training asset and four held-out camera views",
            "Vulkan llvmpipe software rendering, not hardware GPU or mobile evidence",
            "random feasible direction search is a baseline, not a novelty claim",
        ],
    }
    RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    start = time.perf_counter()
    # Audit every candidate geometry before opening any candidate render.
    geometry_pools = {}
    for key in keys:
        geometry_pools[key] = audit_entity_pool_geometry(
            key, receipt, archive, set(SEARCH_INDICES[key]))
        if len(geometry_pools[key]) != 32:
            raise ValueError(f"expected 32 signed candidates for {key}")
    pair_key = lambda item: (item["direction"], item["sign"])
    mmlg_geometry = [{pair_key(item) for item in geometry_pools[key]} for key in keys[:3]]
    if not (mmlg_geometry[0] == mmlg_geometry[1] == mmlg_geometry[2]):
        raise ValueError("the three MMLG cuts do not share the frozen geometry pool")
    result["geometry_audit_complete_before_candidate_scoring"] = True
    result["candidate_geometry_counts"] = {key: len(geometry_pools[key]) for key in keys}
    RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    targets_train = [probe.read_rgb(DATA / "source_reference" /
                                   f"frame_v{view:02d}.png")
                     for view in TRAIN_VIEWS]
    baseline = {}
    for key in keys:
        fsr = receipt["base_results"][key]["fsr"]
        losses = []
        for view in TRAIN_VIEWS:
            frame = capture_path(fsr["frames"][view])
            if digest(frame) != fsr["frame_sha256"][view]:
                raise ValueError(f"baseline FSR frame hash mismatch: {key} v{view:02d}")
            losses.append(mean_mse(frame, targets_train[view]))
        baseline[key] = float(np.mean(losses))
    result["baseline_actual_fsr_training_mse"] = baseline

    pools = {}
    for key in keys:
        pools[key] = score_entity_pool(key, geometry_pools[key], targets_train)
        result["candidate_selection"][key] = {"status": "32_candidates_scored",
                                               "candidate_count": len(pools[key]),
                                               "training_losses": [
                                                   {"direction": item["direction"],
                                                    "sign": item["sign"],
                                                    "training_mse": item["training_mse"]}
                                                   for item in pools[key]]}
        RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    mmlg_pools = {key: {pair_key(item): item for item in pools[key]} for key in keys[:3]}
    common_pairs = set.intersection(*(set(pool) for pool in mmlg_pools.values()))
    if len(common_pairs) != 32:
        raise ValueError("MMLG cuts do not share all 16 direction/sign candidates")
    shared_choice = min(
        common_pairs,
        key=lambda pair: (float(np.mean([mmlg_pools[key][pair]["training_mse"]
                                         for key in keys[:3]])),
                          pair[0], 0 if pair[1] == "plus" else 1))
    for key in keys[:3]:
        result["candidate_selection"][key] = summarize_selection(
            key, mmlg_pools[key][shared_choice], pools[key], baseline)
    for key in keys[3:]:
        chosen = min(pools[key], key=lambda item: (item["training_mse"],
                                                   item["direction"],
                                                   0 if item["sign"] == "plus" else 1))
        result["candidate_selection"][key] = summarize_selection(
            key, chosen, pools[key], baseline)

    mmlg = [result["candidate_selection"][key] for key in keys[:3]]
    controls = [result["candidate_selection"][key] for key in keys[3:]]
    training_gate = all(item["strict_training_descent"] for item in mmlg + controls)
    result["shared_mmlg_choice"] = {
        "direction": shared_choice[0],
        "sign": shared_choice[1],
        "shared_position_field": True,
    }
    result["all_six_arms_have_training_descent"] = training_gate
    if not training_gate:
        result["status"] = "stopped_training_gate_failed"
        result["decision"] = "heldout_images_not_read"
        result["elapsed_training_selection_seconds"] = time.perf_counter() - start
        RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"status": result["status"],
                          "decision": result["decision"],
                          "selection": {key: {"direction": value["selected_direction"],
                                              "sign": value["selected_sign"],
                                              "baseline": value["baseline_training_mse"],
                                              "candidate": value["selected_training_mse"],
                                              "descent": value["strict_training_descent"]}
                                        for key, value in result["candidate_selection"].items()}},
                         indent=2))
        return

    # Held-out files are first opened only after all six training arms improve.
    result["heldout_images_read"] = True
    targets_heldout = [probe.read_rgb(DATA / "source_reference" /
                                     f"frame_v{view:02d}.png")
                       for view in HELDOUT_VIEWS]
    # Retain the exact target paths for FLIP and other file-based metrics.
    result["quality_metrics"] = {}
    for key in keys:
        result["quality_metrics"][key] = score_quality(
            result["candidate_selection"][key], targets_heldout, key)
    comparisons = []
    for index, (many_key, control_key) in enumerate(zip(keys[:3], keys[3:], strict=True)):
        many = result["quality_metrics"][many_key]["pooled"]
        control = result["quality_metrics"][control_key]["pooled"]
        delta = {"psnr_db": many["psnr_db"] - control["psnr_db"],
                 "ssim": many["ssim"] - control["ssim"],
                 "ldr_flip": many["ldr_flip"] - control["ldr_flip"],
                 "silhouette_xor_fraction": many["silhouette_xor_fraction"] - control["silhouette_xor_fraction"]}
        comparisons.append({"budget_index": index, "mmlg": many_key,
                            "control": control_key, "delta": delta,
                            "passes_improvement": delta["psnr_db"] >= 0.10 and delta["ldr_flip"] <= -0.0003,
                            "passes_nonregression": delta["psnr_db"] >= -0.50 and delta["ssim"] >= -0.001})
    result["quality_comparisons"] = comparisons
    result["quality_gate_pass"] = (
        sum(row["passes_improvement"] for row in comparisons) >= 2 and
        all(row["passes_nonregression"] for row in comparisons))
    result["status"] = "completed_heldout_development_screen"
    result["decision"] = ("advance_only_to_fresh_asset_development_protocol"
                          if result["quality_gate_pass"] else "close_direct_search_screen")
    result["elapsed_training_selection_seconds"] = time.perf_counter() - start
    RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "decision": result["decision"],
                      "quality_gate_pass": result["quality_gate_pass"],
                      "quality_comparisons": comparisons}, indent=2))


if __name__ == "__main__":
    main()

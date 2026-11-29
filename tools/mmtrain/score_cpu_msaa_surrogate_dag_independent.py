#!/usr/bin/env python3
"""Score full-resolution fitted DAG and equal-face controls on fresh held-out views."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys

import numpy as np
from cluster_decoder_surface_quality import surface_metrics

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))

HELD_OUT = (1, 4, 7, 10, 13, 16, 19, 22)
GROUPS = {1: 1, 4: 4, 7: 7, 10: 10, 13: 1, 16: 4, 19: 7, 22: 10}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def linear_to_srgb8(image):
    linear = np.clip(np.asarray(image, dtype=np.float64), 0.0, 1.0)
    srgb = np.where(linear <= 0.0031308, 12.92 * linear,
                    1.055 * np.power(linear, 1.0 / 2.4) - 0.055)
    return np.rint(srgb * 255.0).clip(0, 255).astype(np.uint8)


def image_metrics(reference_linear, candidate_linear):
    import flip_evaluator
    from skimage.metrics import structural_similarity

    reference8, candidate8 = (linear_to_srgb8(reference_linear),
                              linear_to_srgb8(candidate_linear))
    reference = reference8.astype(np.float32) / 255.0
    candidate = candidate8.astype(np.float32) / 255.0
    mse = float(np.mean((reference - candidate) ** 2, dtype=np.float64))
    _, flip, _ = flip_evaluator.evaluate(
        np.repeat(reference[..., None], 3, axis=-1),
        np.repeat(candidate[..., None], 3, axis=-1), "LDR",
        inputsRGB=True, applyMagma=False, parameters={"ppd": 67.})
    ssim = float(structural_similarity(
        reference, candidate, data_range=1., gaussian_weights=True,
        sigma=1.5, use_sample_covariance=False))
    return {"mse_srgb": mse,
            "psnr_db": None if mse == 0 else float(-10 * np.log10(mse)),
            "ssim": ssim, "flip": float(flip),
            "silhouette_xor_fraction": float(np.mean(
                (reference_linear > 0) != (candidate_linear > 0)))}


def summarize(rows, arm):
    values = [row[arm] for row in rows]
    pooled_mse = float(np.mean([value["mse_srgb"] for value in values]))
    groups = {}
    for group in sorted(set(GROUPS.values())):
        selected = [row[arm]["psnr_db"] for row in rows if GROUPS[row["view_id"]] == group]
        groups[str(group)] = float(np.mean(selected))
    return {
        "pooled_mse_srgb": pooled_mse,
        "pooled_psnr_db": None if pooled_mse == 0 else float(-10 * np.log10(pooled_mse)),
        "mean_ssim": float(np.mean([value["ssim"] for value in values])),
        "mean_flip": float(np.mean([value["flip"] for value in values])),
        "worst_flip": float(np.max([value["flip"] for value in values])),
        "mean_silhouette_xor_fraction": float(np.mean(
            [value["silhouette_xor_fraction"] for value in values])),
        "heldout_direction_group_mean_psnr_db": groups,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, required=True)
    parser.add_argument("--capture-receipt", type=Path, required=True)
    parser.add_argument("--fit-receipt", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    capture = json.loads(args.capture_receipt.read_text(encoding="utf-8"))
    fit = json.loads(args.fit_receipt.read_text(encoding="utf-8"))
    protocol_hash = digest(args.protocol)
    if (capture.get("status") != "raw_d3d12_captures_complete" or
            fit.get("status") != "cpu_independent_dag_cuts_and_controls_fit_complete" or
            capture.get("protocol_sha256") != protocol_hash or
            capture.get("fit_receipt_sha256") != digest(args.fit_receipt) or
            capture.get("fit_archive_sha256") != digest(args.fit_receipt.with_suffix(".npz")) or
            fit.get("protocol_sha256") != protocol_hash or
            digest(args.captures) != capture.get("capture_archive_sha256")):
        raise ValueError("Capture and optimizer receipts do not match the frozen run")
    if (capture.get("source_sha256") != fit.get("source_sha256") or
            capture.get("geometry_sha256") != fit.get("geometry_sha256") or
            capture.get("manifest_sha256") != fit.get("manifest_sha256")):
        raise ValueError("Input identities differ between fit and hardware capture")
    if not all(item.get("structural", {}).get("pass") for item in fit["arms"].values()):
        raise ValueError("A fitted geometry failed its frozen structural checks")

    fit_archive = args.fit_receipt.with_suffix(".npz")
    geometry_arms = {}
    positions_by_cut = {}
    with np.load(args.geometry, allow_pickle=False) as geometry, np.load(
            fit_archive, allow_pickle=False) as fitted:
        source = (geometry["source_positions"].astype(np.float64),
                  geometry["source_faces"].astype(np.int64))
        union_initial = geometry["union_initial_positions"].astype(np.float64)
        global_ids = geometry["global_ids"]
        for count in (2286, 5290, 7934):
            key = f"cut_{count:05d}"
            union_ids = geometry[f"{key}_union_ids"].astype(np.int64)
            independent_name = f"dag_independent_{count:05d}"
            independent_positions = fitted[f"{independent_name}_positions"].astype(np.float64)
            if len(independent_positions) != len(union_ids):
                raise ValueError(f"Independent fit vertex count mismatch at {count}")
            positions_by_cut[count] = (union_ids, independent_positions)
            global_faces = geometry[f"{key}_faces"].astype(np.int64)
            to_local = np.full(len(global_ids), -1, dtype=np.int64)
            to_local[union_ids] = np.arange(len(union_ids))
            dag_faces = to_local[global_faces]
            if np.any(dag_faces < 0):
                raise ValueError("DAG geometry archive contains an unmapped face")
            control_type = "qem" if count == 7934 else "meshoptimizer"
            control_name = f"control_{count:05d}_{control_type}"
            control_faces = geometry[f"{key}_baseline_faces"].astype(np.int64)
            geometry_arms[count] = {
                "dag_raw": (union_initial[union_ids], dag_faces),
                "dag_fit": (independent_positions, dag_faces),
                "control_raw": (geometry[f"{key}_baseline_positions"].astype(np.float64),
                                control_faces),
                "control_fit": (fitted[f"{control_name}_positions"].astype(np.float64),
                                control_faces),
            }

    occurrence = {}
    per_id_positions = {}
    for union_ids, fitted_positions in positions_by_cut.values():
        for global_id, point in zip(union_ids, fitted_positions, strict=True):
            global_id = int(global_id)
            occurrence[global_id] = occurrence.get(global_id, 0) + 1
            per_id_positions.setdefault(global_id, []).append(point)
    shared_ids = [global_id for global_id, count in occurrence.items() if count > 1]
    shared_divergence = []
    for global_id in shared_ids:
        points = np.asarray(per_id_positions[global_id], dtype=np.float64)
        shared_divergence.extend(
            float(np.linalg.norm(points[i] - points[j]))
            for i in range(len(points)) for j in range(i + 1, len(points)))
    max_shared_divergence = max(shared_divergence, default=0.0)
    hierarchy_consistency = {
        "shared_mmlg_vertex_count": len(shared_ids),
        "pairwise_shared_vertex_comparisons": len(shared_divergence),
        "max_position_divergence": max_shared_divergence,
        "rms_position_divergence": (float(np.sqrt(np.mean(np.square(shared_divergence))))
                                     if shared_divergence else 0.0),
        "tolerance": 1e-6,
        "pass": bool(max_shared_divergence <= 1e-6),
    }

    with np.load(args.captures, allow_pickle=False) as data:
        rows_by_budget = {}
        for count in (2286, 5290, 7934):
            control_type = "qem" if count == 7934 else "meshoptimizer"
            raw_dag, raw_control = f"dag_{count:05d}", f"control_{count:05d}_{control_type}"
            fit_dag, fit_control = f"dagfit_{count:05d}", f"controlfit_{count:05d}_{control_type}"
            rows = []
            for view_id in HELD_OUT:
                reference = data["source"][view_id]
                row = {"view_id": view_id, "direction_group": GROUPS[view_id],
                       "screen_scale": 1.0 if view_id < 12 else 0.55}
                for arm in (raw_dag, raw_control, fit_dag, fit_control):
                    row[arm] = image_metrics(reference, data[arm][view_id])
                rows.append(row)
            summary = {arm: summarize(rows, arm) for arm in
                       (raw_dag, raw_control, fit_dag, fit_control)}
            candidate, control = summary[fit_dag], summary[fit_control]
            group_deltas = {group: candidate["heldout_direction_group_mean_psnr_db"][group] -
                            control["heldout_direction_group_mean_psnr_db"][group]
                            for group in candidate["heldout_direction_group_mean_psnr_db"]}
            delta = {
                "pooled_psnr_db": candidate["pooled_psnr_db"] - control["pooled_psnr_db"],
                "mean_ssim": candidate["mean_ssim"] - control["mean_ssim"],
                "mean_flip": candidate["mean_flip"] - control["mean_flip"],
                "mean_silhouette_xor_fraction":
                    candidate["mean_silhouette_xor_fraction"] -
                    control["mean_silhouette_xor_fraction"],
                "direction_group_psnr_db_delta": group_deltas,
                "minimum_direction_group_psnr_delta_db": min(group_deltas.values()),
            }
            threshold = {"psnr_delta_db_min": 0.10, "flip_delta_max": -0.0001,
                         "ssim_delta_min": -0.001, "direction_group_psnr_min_db": -0.10}
            passed = (delta["pooled_psnr_db"] >= threshold["psnr_delta_db_min"] and
                      delta["mean_flip"] <= threshold["flip_delta_max"] and
                      delta["mean_ssim"] >= threshold["ssim_delta_min"] and
                      delta["minimum_direction_group_psnr_delta_db"] >=
                      threshold["direction_group_psnr_min_db"] and
                      fit["arms"][f"dag_independent_{count:05d}"]["structural"]["pass"] and
                      fit["arms"][raw_control]["structural"]["pass"])
            rows_by_budget[str(count)] = {
                "face_count": count, "control": control_type,
                "per_view": rows, "summaries": summary,
                "fitted_dag_minus_fitted_control": delta,
                "gate_thresholds": threshold, "pass": bool(passed),
                "fitted_geometry_structure": {
                    "independent_cut": fit["arms"][f"dag_independent_{count:05d}"]["structural"],
                    "control": fit["arms"][raw_control]["structural"]},
                "surface_vs_original_source": {
                    name: surface_metrics(source, mesh, sample_count=20000,
                                          seed=20261127 + count + offset)
                    for offset, (name, mesh) in enumerate(geometry_arms[count].items())},
                "standard_geometry_bytes": {
                    name: int(points.astype(np.float32).nbytes +
                              faces.astype(np.uint32).nbytes)
                    for name, (points, faces) in geometry_arms[count].items()},
            }

    budget_passes = sum(row["pass"] for row in rows_by_budget.values())
    quality_gate_pass = budget_passes >= 2
    gate_pass = quality_gate_pass and hierarchy_consistency["pass"]
    if gate_pass:
        decision = "advance_to_new_hierarchy_representation_study"
    elif quality_gate_pass:
        decision = "quality_signal_but_shared_vertex_consistency_failed"
    else:
        decision = "close_independent_cut_position_fit_family"
    report = {
        "status": "heldout_hardware_quality_scored", "decision": decision,
        "pass": gate_pass, "budgets_passing": budget_passes,
        "quality_gate_pass": quality_gate_pass,
        "hierarchy_consistency": hierarchy_consistency,
        "source_sha256": capture["source_sha256"],
        "geometry_sha256": capture["geometry_sha256"],
        "manifest_sha256": capture["manifest_sha256"],
        "protocol_sha256": protocol_hash,
        "capture_receipt_sha256": digest(args.capture_receipt),
        "capture_archive_sha256": digest(args.captures),
        "fit_receipt_sha256": digest(args.fit_receipt),
        "fit_archive_sha256": digest(args.fit_receipt.with_suffix(".npz")),
        "hardware": capture["adapter"],
        "metrics": "sRGB pooled PSNR, Gaussian SSIM, LDR-FLIP at 67 ppd, linear coverage XOR",
        "flip_evaluator_version": importlib.metadata.version("flip-evaluator"),
        "scikit_image_version": importlib.metadata.version("scikit-image"),
        "numpy_version": importlib.metadata.version("numpy"),
        "heldout_view_ids": list(HELD_OUT),
        "independent_units": "one reused asset; four held-out viewing direction groups",
        "budget_results": rows_by_budget,
        "limitations": ["independent per-cut fits are an upper-bound diagnostic, not a shared DAG",
                        "no asset-level confidence interval", "one development asset only",
                        "fixed flat-face grayscale shader", "not mobile performance evidence",
                        "not a novelty determination", "no human preference study"],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n",
                        encoding="utf-8", newline="\n")
    print(json.dumps({"decision": decision, "budgets_passing": budget_passes,
                      "budget_deltas": {k: v["fitted_dag_minus_fitted_control"]
                                        for k, v in rows_by_budget.items()}}),
          flush=True)


if __name__ == "__main__":
    main()

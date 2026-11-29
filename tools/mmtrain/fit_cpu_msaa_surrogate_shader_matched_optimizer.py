#!/usr/bin/env python3
"""Fit and locally score the frozen shader-matched geometry pilot."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import tempfile
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
import probe_cpu_msaa_surrogate_fidelity as legacy
from probe_cpu_msaa_surrogate_fidelity import (FACE_FLOOR, SIZE, digest,
    load_inputs)
from probe_mitsuba_shader_matched_fullmesh_gradient_smoke import (
    make_cpu_ad_params, scene, sensor, write_colored_triangle_soup)

VIEWS = (0, 4, 8, 12, 16, 20)
TRAIN = (0, 4, 8, 12)
HELD_OUT = (16, 20)
RENDER_SEED = 20261128
STEP = 1e-4
MAX_DISPLACEMENT = 5e-4
# Leave room for float32 storage rounding so the serialized mesh also satisfies
# the frozen 5e-4 bound when checked independently.
SERIALIZED_DISPLACEMENT_LIMIT = MAX_DISPLACEMENT - 1e-7
MAX_ITERATIONS = 8
MAX_BACKTRACKS = 8


def require_protocol(args):
    protocol_hash = digest(args.protocol)
    required = ("CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_PROTOCOL_20261127.md")
    if args.protocol.name != required:
        raise ValueError(f"Unexpected optimizer protocol: {args.protocol}")
    return protocol_hash


def locked_open_boundary_vertices(faces, vertex_count):
    edges = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]],
                            faces[:, [2, 0]]), axis=0)
    unique, counts = np.unique(np.sort(edges, axis=1), axis=0,
                               return_counts=True)
    if np.any(counts > 2):
        raise ValueError("Non-manifold edge in frozen starting mesh")
    boundary = unique[counts == 1]
    locked = np.zeros(vertex_count, dtype=bool)
    if len(boundary):
        locked[np.unique(boundary)] = True
    return locked, len(boundary)


def verify_common(args, common, protocol_hash):
    positions, faces, _, _, _, source, geometry, prior = common
    if digest(args.protocol) != protocol_hash:
        raise ValueError("Protocol changed during the run")
    if len(faces) != 2286 or len(positions) != 1143:
        raise ValueError("Frozen meshoptimizer geometry must be 2,286 faces / 1,143 vertices")
    if digest(source) != legacy.SOURCE_SHA or digest(geometry) != legacy.GEOMETRY_SHA:
        raise ValueError("Frozen source or geometry hash mismatch")
    return positions, faces, source, geometry, prior


def cpu_backend(args, common, protocol_hash):
    import drjit as dr
    import mitsuba as mi

    started = time.perf_counter()
    mi.set_variant("llvm_ad_rgb")
    positions, faces, source, geometry, prior = verify_common(args, common, protocol_hash)
    pattern = json.loads(args.pattern_receipt.read_text(encoding="utf-8"))
    reference_receipt = json.loads(args.cpu_reference.read_text(encoding="utf-8"))
    gpu_reference_receipt = json.loads(args.gpu_reference.read_text(encoding="utf-8"))
    for receipt in (pattern, reference_receipt, gpu_reference_receipt):
        if receipt.get("status") != "capture_complete" and receipt is not pattern:
            raise ValueError("Renderer capture receipt is incomplete")
    if pattern.get("status") != "sample_positions_measured":
        raise ValueError("Measured D3D12 sample positions are required")
    if reference_receipt.get("pattern_receipt_sha256") != digest(args.pattern_receipt):
        raise ValueError("CPU reference capture does not identify the sample-position receipt")
    for receipt in (reference_receipt, gpu_reference_receipt):
        if (receipt.get("source_sha256") != digest(source) or
                receipt.get("geometry_sha256") != digest(geometry) or
                receipt.get("prior_receipt_sha256") != digest(prior) or
                receipt.get("view_indices") != list(VIEWS)):
            raise ValueError("Reference capture identity or camera rows mismatch")
    cpu_archive = args.cpu_reference.with_suffix(".npz")
    gpu_archive = args.gpu_reference.with_suffix(".npz")
    if (digest(cpu_archive) != reference_receipt["capture_archive_sha256"] or
            digest(gpu_archive) != gpu_reference_receipt["capture_archive_sha256"]):
        raise ValueError("Reference image archive hash mismatch")
    offsets = {(row["axis"], row["sample_index"]): row["subpixel_coordinate_px"]
               for row in pattern["rows"]}
    with np.load(cpu_archive, allow_pickle=False) as captured:
        references = captured["cpu_source"].astype(np.float32)
    if references.shape != (6, SIZE, SIZE):
        raise ValueError("Unexpected CPU source-reference image dimensions")
    bases = common[4]
    candidate_mesh_path = Path(args.work) / "shader_matched_optimizer_start.ply"
    candidate_mesh_path.parent.mkdir(parents=True, exist_ok=True)
    write_colored_triangle_soup(candidate_mesh_path, positions, faces)
    candidate_scene = scene(mi, candidate_mesh_path,
                            {"type": "direct_projective", "sppp": 1,
                             "sppc": 1, "sppi": 0})
    locked, boundary_edges = locked_open_boundary_vertices(faces, len(positions))
    initial_normals = np.cross(positions[faces[:, 1]] - positions[faces[:, 0]],
                               positions[faces[:, 2]] - positions[faces[:, 0]])
    initial_norm_sq = np.einsum("ij,ij->i", initial_normals, initial_normals)
    if np.any(initial_norm_sq <= 1e-20):
        raise ValueError("Degenerate starting triangle")
    sample_cameras = {}
    sample_references = {}
    for view_slot, view_index in enumerate(VIEWS):
        for sample in range(4):
            sx, sy = offsets[("x", sample)], offsets[("y", sample)]
            sample_cameras[(view_index, sample)] = sensor(
                mi, bases[view_slot], SIZE, SIZE,
                (sx - 0.5) / SIZE, (sy - 0.5) / SIZE)
            gray = references[view_slot]
            sample_references[(view_index, sample)] = mi.TensorXf(
                np.repeat(gray[..., None], 3, axis=2))

    face_indices = faces.astype(np.uint32)
    train_slots = tuple(VIEWS.index(i) for i in TRAIN)

    def evaluate(points, with_gradient):
        params, parameter = make_cpu_ad_params(mi, dr, candidate_scene,
                                                points.astype(np.float32), face_indices)
        total = None
        for view_index in TRAIN:
            for sample in range(4):
                image = mi.render(
                    candidate_scene, params=params,
                    sensor=sample_cameras[(view_index, sample)],
                    seed=RENDER_SEED + 4 * view_index + sample)
                term = dr.mean(dr.square(
                    image - sample_references[(view_index, sample)])) / (len(TRAIN) * 4)
                total = term if total is None else total + term
        value = float(np.asarray(total.numpy()).item())
        if not with_gradient:
            return value, None
        dr.backward(total)
        gradient = np.asarray(dr.grad(parameter).numpy(), dtype=np.float64).reshape(points.shape)
        if not np.all(np.isfinite(gradient)):
            raise ValueError("Non-finite optimizer gradient")
        return value, gradient

    current = positions.astype(np.float64).copy()
    rows = []
    start_loss, _ = evaluate(current, False)
    for iteration in range(MAX_ITERATIONS):
        before, gradient = evaluate(current, True)
        update = -gradient
        update[locked] = 0.0
        max_norm = float(np.linalg.norm(update, axis=1).max())
        row = {"iteration": iteration, "train_loss_before": before,
               "train_loss_after": before, "max_gradient_step_norm": max_norm,
               "accepted": False, "backtracks": None,
               "min_normal_ratio": 1.0, "max_displacement": 0.0}
        rows.append(row)
        if not np.isfinite(max_norm) or max_norm <= 1e-20:
            row["stop_reason"] = "zero_or_nonfinite_gradient"
            break
        update *= STEP / max_norm
        for backtrack in range(MAX_BACKTRACKS + 1):
            proposal = current + update * (0.5 ** backtrack)
            displacement = proposal - positions
            length = np.linalg.norm(displacement, axis=1)
            over = length > SERIALIZED_DISPLACEMENT_LIMIT
            if np.any(over):
                displacement[over] *= (SERIALIZED_DISPLACEMENT_LIMIT / length[over])[:, None]
                proposal = positions + displacement
            proposal[locked] = positions[locked]
            normals = np.cross(proposal[faces[:, 1]] - proposal[faces[:, 0]],
                               proposal[faces[:, 2]] - proposal[faces[:, 0]])
            ratios = np.einsum("ij,ij->i", initial_normals, normals) / initial_norm_sq
            min_ratio = float(ratios.min())
            max_displacement = float(np.linalg.norm(proposal - positions, axis=1).max())
            row["min_normal_ratio"] = min_ratio
            row["max_displacement"] = max_displacement
            if min_ratio < FACE_FLOOR or max_displacement > MAX_DISPLACEMENT + 1e-10:
                row.setdefault("rejected_trials", []).append({
                    "backtracks": backtrack, "reason": "geometry_constraint",
                    "min_normal_ratio": min_ratio,
                    "max_displacement": max_displacement})
                continue
            after, _ = evaluate(proposal, False)
            if after < before - 1e-12:
                current = proposal
                row.update(train_loss_after=after, accepted=True,
                           backtracks=backtrack)
                break
            row.setdefault("rejected_trials", []).append({
                "backtracks": backtrack, "reason": "no_train_loss_decrease",
                "train_loss": after})
        if not row["accepted"]:
            row["stop_reason"] = "line_search_exhausted"
            break

    # Validate the actual float32 artifact, not only its float64 optimizer state.
    stored = current.astype(np.float32).astype(np.float64)
    stored_delta = stored - positions.astype(np.float64)
    stored_length = np.linalg.norm(stored_delta, axis=1)
    stored_over = stored_length > SERIALIZED_DISPLACEMENT_LIMIT
    if np.any(stored_over):
        stored_delta[stored_over] *= (SERIALIZED_DISPLACEMENT_LIMIT /
                                      stored_length[stored_over])[:, None]
        stored = (positions.astype(np.float64) + stored_delta).astype(np.float32).astype(np.float64)
    stored[locked] = positions[locked]
    current = stored
    final_loss, _ = evaluate(current, False)
    face_same = bool(np.array_equal(faces, common[1]))
    max_displacement = float(np.linalg.norm(current - positions, axis=1).max())
    normals = np.cross(current[faces[:, 1]] - current[faces[:, 0]],
                       current[faces[:, 2]] - current[faces[:, 0]])
    min_normal_ratio = float((np.einsum("ij,ij->i", initial_normals, normals) /
                              initial_norm_sq).min())
    boundary_locked = bool(np.array_equal(current[locked], positions[locked]))
    structural_pass = (face_same and boundary_locked and
                       max_displacement <= MAX_DISPLACEMENT and
                       min_normal_ratio >= FACE_FLOOR)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    mesh_path = args.out.with_suffix(".npz")
    np.savez_compressed(mesh_path, positions=current.astype(np.float32), faces=faces)
    try:
        portable_mesh_path = mesh_path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError as exc:
        raise ValueError("Candidate archive must be inside the repository") from exc
    receipt = {
        "status": "cpu_optimizer_complete", "backend": "Mitsuba llvm_ad_rgb direct_projective",
        "source_sha256": digest(source), "geometry_sha256": digest(geometry),
        "prior_receipt_sha256": digest(prior), "protocol": str(args.protocol),
        "protocol_sha256": protocol_hash, "runner_sha256": digest(Path(__file__)),
        "cpu_reference_receipt_sha256": digest(args.cpu_reference),
        "gpu_reference_receipt_sha256": digest(args.gpu_reference),
        "pattern_receipt_sha256": digest(args.pattern_receipt),
        "candidate_archive": portable_mesh_path,
        "candidate_archive_sha256": digest(mesh_path),
        "face_count": int(len(faces)), "vertex_count": int(len(current)),
        "train_views": list(TRAIN), "held_out_views": list(HELD_OUT),
        "initial_train_mse": start_loss, "final_train_mse": final_loss,
        "accepted_steps": sum(bool(row["accepted"]) for row in rows),
        "iterations": rows, "structural": {
            "pass": structural_pass, "faces_unchanged": face_same,
            "open_boundary_edges": boundary_edges,
            "open_boundary_vertices_locked": boundary_locked,
            "max_displacement": max_displacement,
            "max_displacement_limit": MAX_DISPLACEMENT,
            "min_signed_normal_ratio": min_normal_ratio,
            "normal_floor": FACE_FLOOR},
        "optimizer": {"type": "full_batch_steepest_descent",
                      "max_iterations": MAX_ITERATIONS, "max_step": STEP,
                      "max_backtracks": MAX_BACKTRACKS,
                      "render_seed_rule": "20261128 + 4 * view_index + sample_index"},
        "package_versions": {name: importlib.metadata.version(name)
                             for name in ("mitsuba", "drjit", "numpy")},
        "elapsed_seconds": time.perf_counter() - started,
        "limits": ["one reused asset", "four training and two correlated held-out views",
                   "flat grayscale shader", "not QEM comparison or DAG hierarchy fit",
                   "not asset-generalization or mobile evidence"]}
    args.out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "accepted_steps": receipt["accepted_steps"],
                      "train_mse_start": start_loss, "train_mse_final": final_loss,
                      "structural_pass": structural_pass,
                      "elapsed_seconds": receipt["elapsed_seconds"]}))


def d3d12_backend(args, common, protocol_hash):
    import wgpu
    from bench_component_gpu import Offscreen, select_adapter
    from bench_contour_priority_aa import upload
    from bench_cluster_dag_multicut_final_msaa import camera_matrix, render

    _, faces, source, geometry, prior = verify_common(args, common, protocol_hash)
    cpu = json.loads(args.cpu_receipt.read_text(encoding="utf-8"))
    if (cpu.get("status") != "cpu_optimizer_complete" or
            cpu.get("protocol_sha256") != protocol_hash or
            cpu.get("source_sha256") != digest(source) or
            cpu.get("geometry_sha256") != digest(geometry) or
            digest(ROOT / cpu["candidate_archive"]) != cpu["candidate_archive_sha256"]):
        raise ValueError("CPU optimizer receipt or candidate archive does not match this protocol")
    with np.load(geometry, allow_pickle=False) as arrays:
        initial = arrays["cut_02286_baseline_fit"].astype(np.float32)
        initial_faces = arrays["cut_02286_baseline_faces"].astype(np.uint32)
    with np.load(ROOT / cpu["candidate_archive"], allow_pickle=False) as arrays:
        candidate = arrays["positions"].astype(np.float32)
        candidate_faces = arrays["faces"].astype(np.uint32)
    if not np.array_equal(initial_faces, faces) or not np.array_equal(candidate_faces, faces):
        raise ValueError("Optimizer candidate changed the frozen topology")
    reference_receipt = json.loads(args.gpu_reference.read_text(encoding="utf-8"))
    reference_archive = args.gpu_reference.with_suffix(".npz")
    if (digest(reference_archive) != reference_receipt["capture_archive_sha256"] or
            reference_receipt.get("source_sha256") != digest(source) or
            reference_receipt.get("geometry_sha256") != digest(geometry)):
        raise ValueError("D3D12 reference capture hash or identity mismatch")
    with np.load(reference_archive, allow_pickle=False) as captures:
        raw_references = captures["gpu_source"]
        if np.issubdtype(raw_references.dtype, np.integer):
            references = raw_references.astype(np.float32) / 255.0
            reference_encoding = "uint8-normalized-to-[0,1]"
        elif (np.issubdtype(raw_references.dtype, np.floating) and
              float(np.nanmin(raw_references)) >= 0.0 and
              float(np.nanmax(raw_references)) <= 1.0):
            references = raw_references.astype(np.float32)
            reference_encoding = "float32-already-in-[0,1]"
        else:
            raise ValueError("Unexpected D3D12 reference pixel encoding")
    adapter = select_adapter("Intel(R) Iris(R) Xe Graphics", "D3D12")
    if (adapter.info.get("adapter_type") != "IntegratedGPU" or
            "Iris" not in adapter.info.get("device", "") or
            adapter.info.get("backend_type") != "D3D12"):
        raise RuntimeError(f"Refusing non-Iris-Xe hardware adapter: {dict(adapter.info)}")
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    raster = Offscreen(device, SIZE, SIZE, 1, False)
    arm_meshes = {name: upload(device, points, faces)
                  for name, points in (("meshoptimizer_initial", initial),
                                       ("shader_matched_fit", candidate))}
    per_view = []
    image_capture = {}
    for slot, view_index in enumerate(VIEWS):
        uniform = camera_matrix(raster, common[4][slot])
        reference = references[slot]
        row = {"view_index": view_index, "training": view_index in TRAIN,
               "arms": {}}
        for arm, mesh in arm_meshes.items():
            pixels = render(raster, mesh, "msaa4").astype(np.float32) / 255.0
            mse = float(np.mean((pixels - reference) ** 2))
            baseline_mask = reference > 0
            candidate_mask = pixels > 0
            silhouette_xor = float(np.mean(baseline_mask != candidate_mask))
            row["arms"][arm] = {"linear_gray_mse": mse,
                                "psnr_db": None if mse == 0 else float(-10 * np.log10(mse)),
                                "silhouette_xor_fraction": silhouette_xor}
            image_capture[f"{arm}_view_{view_index}"] = np.rint(
                np.clip(pixels, 0, 1) * 255).astype(np.uint8)
        per_view.append(row)
        uniform.destroy()
    for buffers in arm_meshes.values():
        buffers[0].destroy()
        buffers[1].destroy()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    archive = args.out.with_suffix(".npz")
    np.savez_compressed(archive, **image_capture)
    receipt = {
        "status": "d3d12_optimizer_score_complete", "backend": "local D3D12 4x MSAA",
        "source_sha256": digest(source), "geometry_sha256": digest(geometry),
        "prior_receipt_sha256": digest(prior), "protocol": str(args.protocol),
        "protocol_sha256": protocol_hash, "cpu_receipt_sha256": digest(args.cpu_receipt),
        "gpu_reference_receipt_sha256": digest(args.gpu_reference),
        "capture_archive_sha256": digest(archive), "capture_archive_bytes": archive.stat().st_size,
        "adapter": dict(adapter.info), "wgpu_version": importlib.metadata.version("wgpu"),
        "resolution": [SIZE, SIZE], "source_reference": "2x MSAA render resolved by 2x2 linear box",
        "reference_pixel_encoding": reference_encoding,
        "runner_sha256": digest(Path(__file__)),
        "per_view": per_view,
        "limits": ["one reused asset", "two correlated held-out views",
                   "flat grayscale shader", "no full-color perceptual metrics"]}
    args.out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "adapter": receipt["adapter"],
                      "views": len(per_view), "archive_bytes": archive.stat().st_size}))


def score_backend(args, protocol_hash):
    cpu = json.loads(args.cpu_receipt.read_text(encoding="utf-8"))
    gpu = json.loads(args.gpu_receipt.read_text(encoding="utf-8"))
    if (cpu.get("protocol_sha256") != protocol_hash or
            gpu.get("protocol_sha256") != protocol_hash or
            cpu.get("source_sha256") != gpu.get("source_sha256") or
            cpu.get("geometry_sha256") != gpu.get("geometry_sha256")):
        raise ValueError("CPU/GPU optimizer receipts disagree on protocol or inputs")
    if cpu.get("status") != "cpu_optimizer_complete" or gpu.get("status") != "d3d12_optimizer_score_complete":
        raise ValueError("Both optimizer backends must complete")
    means = {}
    for group, views in (("train", TRAIN), ("held_out", HELD_OUT)):
        selected = [row for row in gpu["per_view"] if row["view_index"] in views]
        means[group] = {}
        for arm in ("meshoptimizer_initial", "shader_matched_fit"):
            means[group][arm] = float(np.mean([
                row["arms"][arm]["linear_gray_mse"] for row in selected]))
    initial = means["held_out"]["meshoptimizer_initial"]
    fitted = means["held_out"]["shader_matched_fit"]
    improvement = 1.0 - fitted / initial if initial else 0.0
    heldout_rows = [row for row in gpu["per_view"] if row["view_index"] in HELD_OUT]
    per_view_nonregression = all(
        row["arms"]["shader_matched_fit"]["linear_gray_mse"] <=
        1.01 * row["arms"]["meshoptimizer_initial"]["linear_gray_mse"]
        for row in heldout_rows)
    accepted = int(cpu["accepted_steps"])
    structural = bool(cpu["structural"]["pass"])
    passed = (accepted > 0 and structural and improvement >= 0.01 and
              per_view_nonregression)
    result = {
        "status": "scored",
        "decision": "advance_to_separately_frozen_dag_and_multi_asset_study" if passed
                    else "close_this_fixed_topology_optimizer_configuration",
        "protocol": str(args.protocol), "protocol_sha256": protocol_hash,
        "cpu_receipt_sha256": digest(args.cpu_receipt),
        "gpu_receipt_sha256": digest(args.gpu_receipt),
        "source_sha256": cpu["source_sha256"], "geometry_sha256": cpu["geometry_sha256"],
        "accepted_steps": accepted, "structural_pass": structural,
        "held_out_mean_mse": means["held_out"],
        "held_out_relative_improvement": improvement,
        "held_out_per_view_nonregression": per_view_nonregression,
        "train_mean_mse": means["train"],
        "thresholds": {"minimum_accepted_steps": 1,
                       "minimum_held_out_mean_mse_improvement": 0.01,
                       "maximum_per_view_regression": 0.01},
        "pass": passed,
        "scope": "single reused Thingi10K asset; four training views; two correlated held-out views",
        "limits": ["development feasibility only", "flat grayscale shader",
                   "no equal-face QEM arm", "not a hierarchy-boundary experiment",
                   "no FLIP/SSIM/LPIPS", "no mobile or human-preference evidence"]}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "decision": result["decision"],
                      "held_out_improvement": improvement,
                      "accepted_steps": accepted, "structural_pass": structural}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("cpu", "d3d12", "score"), required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--pattern-receipt", type=Path)
    parser.add_argument("--cpu-reference", type=Path)
    parser.add_argument("--gpu-reference", type=Path)
    parser.add_argument("--cpu-receipt", type=Path)
    parser.add_argument("--gpu-receipt", type=Path)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--work", type=Path, default=Path("out/msaa-shader-matched-optimizer-20261127/work"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    protocol_hash = require_protocol(args)
    if args.backend == "score":
        if not args.cpu_receipt or not args.gpu_receipt:
            parser.error("score backend requires --cpu-receipt and --gpu-receipt")
        score_backend(args, protocol_hash)
        return
    common = load_inputs(args.source, args.geometry, args.prior_receipt)
    verify_common(args, common, protocol_hash)
    if args.backend == "cpu":
        required = (args.pattern_receipt, args.cpu_reference, args.gpu_reference)
        if not all(required):
            parser.error("cpu backend requires pattern, CPU reference, and GPU reference receipts")
        cpu_backend(args, common, protocol_hash)
    else:
        if not args.cpu_receipt or not args.gpu_reference:
            parser.error("d3d12 backend requires --cpu-receipt and --gpu-reference")
        d3d12_backend(args, common, protocol_hash)


if __name__ == "__main__":
    main()

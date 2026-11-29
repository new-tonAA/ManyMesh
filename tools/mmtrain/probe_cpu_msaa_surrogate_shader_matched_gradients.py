#!/usr/bin/env python3
"""Geometry, CPU-AD, and D3D12 finite-difference backends for the corrected shader."""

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
from probe_cpu_msaa_surrogate_fidelity import (FACE_FLOOR, HIGH_SIZE, LIGHT,
    SIZE, digest, face_ratio, load_inputs)
from probe_mitsuba_shader_matched_fullmesh_gradient_smoke import (
    sensor, scene, write_colored_triangle_soup)

SEED = 20261129
RENDER_SEED = 20261128
STEP_CAP = 0.001
MIN_EPSILON = 1e-4
NORMAL_FLOOR = FACE_FLOOR
VIEW_INDICES = (0, 4, 8, 12, 16, 20)


def directions_for(vertex_count, path):
    rng = np.random.default_rng(SEED)
    values = rng.integers(0, 2, size=(32, vertex_count, 3), dtype=np.int8)
    values = (values * 2 - 1).astype(np.float32)
    values /= np.linalg.norm(values, axis=2).max(axis=1)[:, None, None]
    direction_hash = hashlib.sha256(values.astype("<f4").tobytes()).hexdigest()
    path = Path(path)
    if path.exists():
        prior = np.load(path, allow_pickle=False)
        if prior.shape != values.shape or not np.array_equal(prior, values):
            raise ValueError("Existing directions do not match the frozen seed")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, values, allow_pickle=False)
    if hashlib.sha256(np.load(path, allow_pickle=False).astype("<f4").tobytes()).hexdigest() != direction_hash:
        raise ValueError("Direction file hash mismatch")
    return values, direction_hash


def geometry_preflight(args, common, directions, direction_hash):
    positions, faces = common[0], common[1]
    rows = []
    for index, direction in enumerate(directions):
        low, high = 0.0, STEP_CAP
        for _ in range(40):
            midpoint = (low + high) * 0.5
            ratios = (face_ratio(positions, positions + midpoint * direction, faces),
                      face_ratio(positions, positions - midpoint * direction, faces))
            if min(ratios) >= NORMAL_FLOOR:
                low = midpoint
            else:
                high = midpoint
        ratios = (face_ratio(positions, positions + low * direction, faces),
                  face_ratio(positions, positions - low * direction, faces))
        rows.append({"index": index, "epsilon": float(low),
                     "min_normal_ratio": float(min(ratios)),
                     "eligible": bool(low >= MIN_EPSILON and min(ratios) >= NORMAL_FLOOR)})
    failed = [row["index"] for row in rows if not row["eligible"]]
    output = {
        "status": "geometry_preflight_complete" if not failed else "geometry_preflight_failed",
        "source_sha256": digest(common[5]), "geometry_sha256": digest(common[6]),
        "prior_receipt_sha256": digest(common[7]), "direction_sha256": direction_hash,
        "protocol_sha256": digest(args.protocol), "runner_sha256": digest(Path(__file__)),
        "direction_seed": SEED, "step_cap": STEP_CAP,
        "minimum_epsilon": MIN_EPSILON, "normal_floor": NORMAL_FLOOR,
        "bisection_iterations": 40, "failed_direction_indices": failed,
        "directions": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    vals = np.asarray([row["epsilon"] for row in rows])
    print(json.dumps({"status": output["status"], "eligible": len(rows) - len(failed),
                      "epsilon_min": float(vals.min()), "epsilon_median": float(np.median(vals)),
                      "epsilon_max": float(vals.max()), "out": str(args.out)}))


def setup_common_check(args, common, directions, direction_hash):
    if not args.step_scan or not args.step_scan.exists():
        raise ValueError("This backend requires the geometry-only step scan")
    scan = json.loads(args.step_scan.read_text(encoding="utf-8"))
    if (scan["status"] != "geometry_preflight_complete" or
            scan["source_sha256"] != digest(common[5]) or
            scan["geometry_sha256"] != digest(common[6]) or
            scan["direction_sha256"] != direction_hash or
            scan["protocol_sha256"] != digest(args.protocol) or
            len(scan["directions"]) != 32 or
            scan["failed_direction_indices"]):
        raise ValueError("The geometry scan failed or does not match frozen inputs")
    return scan


def run_cpu(args, common, directions, direction_hash, scan):
    import drjit as dr
    import mitsuba as mi
    mi.set_variant("llvm_ad_rgb")
    positions, faces, source_positions, source_faces, bases, source_path, geometry_path, prior_path = common
    pattern = json.loads(args.pattern_receipt.read_text(encoding="utf-8"))
    cpu_capture = json.loads(args.reference_receipt.read_text(encoding="utf-8"))
    if pattern.get("status") != "sample_positions_measured" or cpu_capture.get("status") != "capture_complete":
        raise ValueError("Measured sample positions and exact-shader CPU reference are required")
    for key, path in (("source_sha256", source_path), ("geometry_sha256", geometry_path),
                      ("prior_receipt_sha256", prior_path),
                      ("pattern_receipt_sha256", args.pattern_receipt)):
        expected = digest(path) if key != "pattern_receipt_sha256" else digest(path)
        actual_key = "pattern_receipt_sha256" if key == "pattern_receipt_sha256" else key
        if cpu_capture.get(actual_key) != expected:
            raise ValueError(f"CPU reference receipt mismatch: {actual_key}")
    gpu_capture = json.loads(args.gpu_capture_receipt.read_text(encoding="utf-8"))
    if (gpu_capture.get("source_sha256") != digest(source_path) or
            gpu_capture.get("geometry_sha256") != digest(geometry_path) or
            gpu_capture.get("prior_receipt_sha256") != digest(prior_path)):
        raise ValueError("D3D12 sample capture does not identify the frozen inputs")
    reference_npz = args.reference_receipt.with_suffix(".npz")
    if digest(reference_npz) != cpu_capture["capture_archive_sha256"]:
        raise ValueError("CPU reference image archive hash mismatch")
    offsets = {(row["axis"], row["sample_index"]): row["subpixel_coordinate_px"]
               for row in pattern["rows"]}
    with np.load(reference_npz, allow_pickle=False) as ref_images:
        references = ref_images["cpu_source"].astype(np.float32)
        if references.shape != (6, SIZE, SIZE):
            raise ValueError("Unexpected source reference image shape")

    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="mm-shader-matched-gradients-") as temp:
        temp = Path(temp)
        candidate_path = temp / "candidate.ply"
        write_colored_triangle_soup(candidate_path, positions, faces)
        candidate_scene = scene(mi, candidate_path, {"type": "direct_projective",
                                                       "sppp": 1, "sppc": 1, "sppi": 0})

        # Eligibility: the direct-projective primal image must first match the
        # exact local D3D12 capture on every frozen view.
        gpu = gpu_capture
        gpu_npz = args.gpu_capture_receipt.with_suffix(".npz")
        if gpu.get("status") != "capture_complete" or digest(gpu_npz) != gpu.get("capture_archive_sha256"):
            raise ValueError("Completed and hash-valid per-sample D3D12 captures are required")
        with np.load(gpu_npz, allow_pickle=False) as gpu_images:
            primal_rows = []
            for view_slot, view_index in enumerate(VIEW_INDICES):
                cpu_image = np.zeros((SIZE, SIZE), dtype=np.float64)
                for sample in range(4):
                    sx, sy = offsets[("x", sample)], offsets[("y", sample)]
                    camera = sensor(mi, bases[view_slot], SIZE, SIZE,
                                    (sx - 0.5) / SIZE, (sy - 0.5) / SIZE)
                    img = mi.render(candidate_scene, sensor=camera,
                                    seed=RENDER_SEED + view_index * 4 + sample).numpy()
                    cpu_image += img.mean(axis=2) / 4.0
                gpu_image = np.mean(np.stack([
                    gpu_images[f"gpu_candidate_sample_{sample}"][view_slot]
                    for sample in range(4)]), axis=0).astype(np.float64)
                corr = float(np.corrcoef(cpu_image.ravel(), gpu_image.ravel())[0, 1])
                rmse = float(np.sqrt(np.mean((cpu_image - gpu_image) ** 2)))
                primal_rows.append({"view_index": view_index,
                                    "pearson_correlation": corr,
                                    "rmse": rmse,
                                    "cpu_mean": float(cpu_image.mean()),
                                    "d3d12_mean": float(gpu_image.mean())})
        if any(row["pearson_correlation"] < 0.99 or row["rmse"] > 0.02
               for row in primal_rows):
            output = {
                "status": "primal_parity_failed_before_gradient_scoring",
                "decision": "gradient_ineligible",
                "source_sha256": digest(source_path), "geometry_sha256": digest(geometry_path),
                "prior_receipt_sha256": digest(prior_path),
                "direction_sha256": direction_hash,
                "protocol_sha256": digest(args.protocol),
                "step_scan_sha256": digest(args.step_scan),
                "view_indices": list(VIEW_INDICES), "primal_parity": primal_rows,
            }
            args.out.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"status": output["status"],
                              "minimum_correlation": min(r["pearson_correlation"] for r in primal_rows),
                              "maximum_rmse": max(r["rmse"] for r in primal_rows)}))
            return

        params = mi.traverse(candidate_scene)
        params.keep(["shape.vertex_positions", "shape.vertex_color"])
        parameter = mi.Float(positions.astype(np.float32).ravel())
        dr.enable_grad(parameter)
        points = mi.Point3f(parameter[0::3], parameter[1::3], parameter[2::3])
        faces_u = faces.astype(np.uint32)
        p0 = dr.gather(mi.Point3f, points, mi.UInt(np.ascontiguousarray(faces_u[:, 0])))
        p1 = dr.gather(mi.Point3f, points, mi.UInt(np.ascontiguousarray(faces_u[:, 1])))
        p2 = dr.gather(mi.Point3f, points, mi.UInt(np.ascontiguousarray(faces_u[:, 2])))
        normals = dr.normalize(dr.cross(p1 - p0, p2 - p0))
        light = mi.Vector3f(*(float(component) for component in LIGHT))
        face_values = 0.20 + 0.75 * dr.maximum(dr.dot(normals, light), 0.0)
        dynamic_colors = dr.repeat(face_values, 9)
        position_indices = (faces.reshape(-1, 1) * 3 +
                            np.arange(3, dtype=np.int32)).reshape(-1)
        dynamic_positions = dr.gather(mi.Float, parameter,
                                      mi.UInt(position_indices.astype(np.uint32)))
        params["shape.vertex_positions"] = dynamic_positions
        params["shape.vertex_color"] = dynamic_colors
        params.update()

        gradient = np.zeros_like(positions, dtype=np.float64)
        view_losses = []
        for view_slot, view_index in enumerate(VIEW_INDICES):
            view_terms = []
            reference_rgb = np.repeat(references[view_slot][..., None], 3, axis=2)
            reference = mi.TensorXf(reference_rgb)
            for sample in range(4):
                sx, sy = offsets[("x", sample)], offsets[("y", sample)]
                camera = sensor(mi, bases[view_slot], SIZE, SIZE,
                                (sx - 0.5) / SIZE, (sy - 0.5) / SIZE)
                image = mi.render(candidate_scene, params=params, sensor=camera,
                                  seed=RENDER_SEED + view_index * 4 + sample)
                term = dr.mean(dr.square(image - reference)) / 4.0
                view_terms.append(term)
            view_loss = view_terms[0] + view_terms[1] + view_terms[2] + view_terms[3]
            dr.set_grad(parameter, mi.Float(0.0))
            dr.backward(view_loss)
            gradient += np.asarray(dr.grad(parameter).numpy()).reshape(positions.shape) / len(VIEW_INDICES)
            view_losses.append({"view_index": view_index,
                                "linear_rgb_mse": float(np.asarray(view_loss.numpy()).item())})
        projections = np.einsum("dvc,vc->d", directions.astype(np.float64),
                                gradient.astype(np.float64))

    output = {
        "status": "cpu_gradient_complete", "backend": "Mitsuba llvm_ad_rgb direct_projective",
        "source_sha256": digest(source_path), "geometry_sha256": digest(geometry_path),
        "prior_receipt_sha256": digest(prior_path), "direction_sha256": direction_hash,
        "protocol_sha256": digest(args.protocol), "step_scan_sha256": digest(args.step_scan),
        "runner_sha256": digest(Path(__file__)),
        "reference_receipt_sha256": digest(args.reference_receipt),
        "pattern_receipt_sha256": digest(args.pattern_receipt),
        "d3d12_capture_receipt_sha256": digest(args.gpu_capture_receipt),
        "view_indices": list(VIEW_INDICES), "primal_parity": primal_rows,
        "primal_parity_pass": True, "views": view_losses,
        "directions": [{"index": i, "cpu_gradient_projection": float(value),
                        "epsilon": float(scan["directions"][i]["epsilon"]),
                        "min_normal_ratio": float(scan["directions"][i]["min_normal_ratio"])}
                       for i, value in enumerate(projections)],
        "elapsed_seconds": time.perf_counter() - started,
        "shading": {"ambient": 0.20, "diffuse_scale": 0.75,
                    "light_direction": LIGHT.tolist(), "flat_face_normals": True},
        "integrator": {"type": "direct_projective", "sppp": 1,
                       "sppc": 1, "sppi": 0, "four_fixed_sample_offsets": True},
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": output["status"], "directions": len(projections),
                      "primal_min_correlation": min(r["pearson_correlation"] for r in primal_rows),
                      "primal_max_rmse": max(r["rmse"] for r in primal_rows),
                      "elapsed_seconds": output["elapsed_seconds"]}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("geometry", "cpu", "d3d12"), required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--directions", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--step-scan", type=Path)
    parser.add_argument("--pattern-receipt", type=Path)
    parser.add_argument("--reference-receipt", type=Path)
    parser.add_argument("--gpu-capture-receipt", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    common = load_inputs(args.source, args.geometry, args.prior_receipt)
    directions, direction_hash = directions_for(len(common[0]), args.directions)
    if args.backend == "geometry":
        geometry_preflight(args, common, directions, direction_hash)
        return
    scan = setup_common_check(args, common, directions, direction_hash)
    if args.backend == "cpu":
        if not all((args.pattern_receipt, args.reference_receipt, args.gpu_capture_receipt)):
            parser.error("CPU backend requires pattern, reference, and GPU capture receipts")
        run_cpu(args, common, directions, direction_hash, scan)
    else:
        # Reuse the audited Iris Xe adapter and objective implementation, but
        # supply fresh directions and this protocol's geometry-only scan.
        args.step_scan = args.step_scan
        legacy.run_d3d12(args, common, directions, direction_hash)


if __name__ == "__main__":
    main()

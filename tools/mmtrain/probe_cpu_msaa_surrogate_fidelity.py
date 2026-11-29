#!/usr/bin/env python3
"""Compare CPU projective gradients with local Iris Xe 4x-MSAA differences."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))

SOURCE_SHA = "b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c"
GEOMETRY_SHA = "3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe"
SIZE = 640
HIGH_SIZE = 1280
SPP = 4
EPSILON = 0.001
SEED = 20261127
VIEW_INDICES = (0, 4, 8, 12, 16, 20)
LIGHT = np.asarray((0.36, 0.80, 0.48), dtype=np.float64)
FACE_FLOOR = 0.20


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_inputs(source_path, geometry_path, prior_path):
    source_path, geometry_path, prior_path = map(Path, (source_path, geometry_path, prior_path))
    if digest(source_path) != SOURCE_SHA or digest(geometry_path) != GEOMETRY_SHA:
        raise ValueError("Source or geometry archive hash differs from frozen protocol")
    prior = json.loads(prior_path.read_text(encoding="utf-8"))
    if prior["source_sha256"] != SOURCE_SHA or prior["geometry_sha256"] != GEOMETRY_SHA:
        raise ValueError("Prior fit receipt does not identify the frozen inputs")
    cut = next(row for row in prior["cuts"] if row["face_count"] == 2286)
    audit = cut["audits"]["meshoptimizer_fit"]
    if audit["topology_error"] is not None or not audit["boundary_preserved"]:
        raise ValueError("The frozen fitted meshoptimizer control is not eligible")
    views = cut["means_and_per_view"]["views"]
    selected = [views[index] for index in VIEW_INDICES]
    with np.load(geometry_path, allow_pickle=False) as arrays:
        suffix = "02286"
        positions = arrays[f"cut_{suffix}_baseline_fit"].astype(np.float32)
        faces = arrays[f"cut_{suffix}_baseline_faces"].astype(np.uint32)
        source_positions = arrays["source_positions"].astype(np.float32)
        source_faces = arrays["source_faces"].astype(np.uint32)
    if len(faces) != 2286 or len(positions) != 1143 or len(source_faces) != 10580:
        raise ValueError("Frozen face or vertex counts do not match the protocol")
    if not all(cut["face_count"] == 2286 for _ in selected):
        raise ValueError("Camera rows are not from the frozen 2,286-face cut")
    bases = [np.asarray(row["basis"], dtype=np.float64) for row in selected]
    return (positions, faces, source_positions, source_faces, bases,
            source_path, geometry_path, prior_path)


def directions_for(vertex_count, path):
    rng = np.random.default_rng(SEED)
    values = rng.integers(0, 2, size=(32, vertex_count, 3), dtype=np.int8)
    values = (values * 2 - 1).astype(np.float32)
    scale = np.linalg.norm(values, axis=2).max(axis=1)
    values /= scale[:, None, None]
    expected_hash = hashlib.sha256(values.astype("<f4").tobytes()).hexdigest()
    path = Path(path)
    if path.exists():
        saved = np.load(path, allow_pickle=False)
        if saved.shape != values.shape or not np.array_equal(saved, values):
            raise ValueError("Existing perturbation directions differ from frozen seed")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, values, allow_pickle=False)
    if hashlib.sha256(np.load(path, allow_pickle=False).astype("<f4").tobytes()).hexdigest() != expected_hash:
        raise ValueError("Perturbation direction hash mismatch")
    return values, expected_hash


def run_geometry_preflight(args, common, directions, direction_hash):
    positions, faces, _, _, _, source_path, geometry_path, prior_path = common
    rows = []
    for index, direction in enumerate(directions):
        low, high = 0.0, EPSILON
        for _ in range(40):
            midpoint = (low + high) * 0.5
            positive_ratio = face_ratio(positions, positions + midpoint * direction, faces)
            negative_ratio = face_ratio(positions, positions - midpoint * direction, faces)
            if min(positive_ratio, negative_ratio) >= FACE_FLOOR:
                low = midpoint
            else:
                high = midpoint
        ratio = min(face_ratio(positions, positions + low * direction, faces),
                    face_ratio(positions, positions - low * direction, faces))
        rows.append({"index": index, "epsilon": low,
                     "min_normal_ratio": ratio, "eligible": low >= 1e-4 and ratio >= FACE_FLOOR})
    failed = [row["index"] for row in rows if not row["eligible"]]
    output = {
        "status": "geometry_preflight_complete" if not failed else "geometry_preflight_failed",
        "source_sha256": digest(source_path), "geometry_sha256": digest(geometry_path),
        "prior_receipt_sha256": digest(prior_path), "direction_sha256": direction_hash,
        "protocol_sha256": digest(args.protocol), "script_sha256": digest(Path(__file__)),
        "step_cap": EPSILON, "minimum_epsilon": 1e-4, "normal_floor": FACE_FLOOR,
        "bisection_iterations": 40, "failed_direction_indices": failed,
        "directions": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    values = np.asarray([row["epsilon"] for row in rows])
    print(json.dumps({"status": output["status"], "eligible": len(rows) - len(failed),
                      "epsilon_min": float(values.min()),
                      "epsilon_median": float(np.median(values)),
                      "epsilon_max": float(values.max()), "out": str(args.out)}))


def face_ratio(base, moved, faces):
    old_tri = base[faces]
    new_tri = moved[faces]
    old_n = np.cross(old_tri[:, 1] - old_tri[:, 0], old_tri[:, 2] - old_tri[:, 0])
    new_n = np.cross(new_tri[:, 1] - new_tri[:, 0], new_tri[:, 2] - new_tri[:, 0])
    denominator = np.einsum("ij,ij->i", old_n, old_n)
    return float(np.min(np.einsum("ij,ij->i", old_n, new_n) / denominator))


def _write_flat_ply(path, positions, faces):
    with Path(path).open("w", encoding="ascii", newline="\n") as stream:
        stream.write(f"ply\nformat ascii 1.0\nelement vertex {len(positions)}\n"
                     "property float x\nproperty float y\nproperty float z\n"
                     f"element face {len(faces)}\nproperty list uchar int vertex_indices\n"
                     "end_header\n")
        np.savetxt(stream, positions, fmt="%.9g")
        np.savetxt(stream, faces.astype(np.int64), fmt="3 %d %d %d")


def _mitsuba_scene(mi, path, positions, faces, differentiable):
    _write_flat_ply(path, positions, faces)
    samples = SPP
    return mi.load_dict({
        "type": "scene",
        "integrator": {"type": "direct_projective",
                       "sppp": SPP if differentiable else 0,
                       "sppc": SPP if differentiable else 0,
                       "sppi": 0},
        "background": {"type": "constant", "radiance": {
            "type": "rgb", "value": [0.0, 0.0, 0.0]}},
        "key_light": {"type": "directional", "direction": (-LIGHT).tolist(),
                      "irradiance": {"type": "rgb", "value":
                                     [float(0.75 * np.pi)] * 3}},
        "shape": {"type": "ply", "filename": str(path), "face_normals": True,
                  "bsdf": {"type": "diffuse", "reflectance": {
                      "type": "rgb", "value": [1.0, 1.0, 1.0]}},
                  "emitter": {"type": "area", "radiance": {
                      "type": "rgb", "value": [0.20, 0.20, 0.20]}}},
        "sensor": {"type": "perspective",
                   "film": {"type": "hdrfilm", "width": SIZE, "height": SIZE,
                            "pixel_format": "rgb", "sample_border": True,
                            "rfilter": {"type": "box"}},
                   "sampler": {"type": "independent", "sample_count": samples}},
    })


def _sensor(mi, basis, width, height):
    basis = np.asarray(basis, dtype=np.float64)
    scale = np.linalg.norm(basis[:, 0])
    distance = 3.2
    transform = mi.ScalarTransform4f().look_at(
        origin=(-distance * basis[:, 2] / scale**2).tolist(), target=[0., 0., 0.],
        up=(-basis[:, 1] / scale).tolist())
    return mi.load_dict({
        "type": "perspective", "to_world": transform, "fov_axis": "x",
        "fov": float(np.degrees(2 * np.arctan(1 / (0.9 * distance)))),
        "near_clip": 0.05, "far_clip": 25.0,
        "film": {"type": "hdrfilm", "width": width, "height": height,
                 "pixel_format": "rgb", "sample_border": True,
                 "rfilter": {"type": "box"}},
        "sampler": {"type": "independent", "sample_count": SPP},
    })


def run_cpu(args, common, directions, direction_hash):
    import drjit as dr
    import mitsuba as mi

    mi.set_variant("llvm_ad_rgb")
    positions, faces, source_positions, source_faces, bases, source_path, geometry_path, prior_path = common
    if args.step_scan is None or not args.step_scan.exists():
        raise ValueError("CPU backend requires the frozen geometry-only step scan")
    step_scan = json.loads(args.step_scan.read_text(encoding="utf-8"))
    if (step_scan["status"] != "geometry_preflight_complete" or
            step_scan["source_sha256"] != digest(source_path) or
            step_scan["geometry_sha256"] != digest(geometry_path) or
            step_scan["direction_sha256"] != direction_hash or
            step_scan["protocol_sha256"] != digest(args.protocol) or
            len(step_scan["directions"]) != len(directions)):
        raise ValueError("Geometry-only step scan does not match frozen inputs")
    started = time.perf_counter()
    with __import__("tempfile").TemporaryDirectory(prefix="mm-msaa-surrogate-") as temp:
        temp = Path(temp)
        source_scene = _mitsuba_scene(mi, temp / "source.ply", source_positions,
                                      source_faces, False)
        candidate_scene = _mitsuba_scene(mi, temp / "candidate.ply", positions,
                                         faces, True)
        params = mi.traverse(candidate_scene)
        params.keep(["shape.vertex_positions"])
        gradients = np.zeros_like(positions, dtype=np.float64)
        view_rows = []
        for view_index, basis in enumerate(bases):
            ref_sensor = _sensor(mi, basis, HIGH_SIZE, HIGH_SIZE)
            sensor = _sensor(mi, basis, SIZE, SIZE)
            ref = mi.render(source_scene, sensor=ref_sensor, seed=SEED + view_index).numpy()
            ref = ref.reshape(SIZE, 2, SIZE, 2, 3).mean(axis=(1, 3)).astype(np.float32)
            reference = mi.TensorXf(ref)
            parameter = mi.Float(positions.ravel())
            dr.enable_grad(parameter)
            params["shape.vertex_positions"] = parameter
            params.update()
            image = mi.render(candidate_scene, params=params, sensor=sensor,
                              seed=SEED + view_index)
            loss = dr.mean(dr.square(image.array - reference.array))
            dr.backward(loss)
            gradients += dr.grad(parameter).numpy().reshape(-1, 3)
            view_rows.append({"view_index": VIEW_INDICES[view_index],
                              "linear_rgb_mse": float(loss[0])})
        gradients /= len(bases)
    projections = np.einsum("dvc,vc->d", directions.astype(np.float64), gradients)
    output = {
        "status": "cpu_gradient_complete", "backend": "Mitsuba llvm_ad_rgb CPU",
        "source_sha256": digest(source_path), "geometry_sha256": digest(geometry_path),
        "prior_receipt_sha256": digest(prior_path), "direction_sha256": direction_hash,
        "protocol_sha256": digest(args.protocol) if args.protocol else None,
        "step_scan_sha256": digest(args.step_scan),
        "script_sha256": digest(Path(__file__)), "mi_variant": mi.variant(),
        "package_versions": {name: importlib.metadata.version(name) for name in
                              ("mitsuba", "drjit", "numpy")},
        "view_indices": list(VIEW_INDICES), "views": view_rows,
        "directions": [{"index": i, "cpu_gradient_projection": float(value)}
                       for i, value in enumerate(projections)],
        "elapsed_seconds": time.perf_counter() - started,
        "shading": {"ambient_emission": 0.20, "diffuse_scale": 0.75,
                    "light_direction": LIGHT.tolist(), "face_normals": True},
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": output["status"], "out": str(args.out),
                      "views": len(view_rows), "directions": len(projections),
                      "elapsed_seconds": output["elapsed_seconds"]}))


def run_d3d12(args, common, directions, direction_hash):
    import wgpu
    from bench_component_gpu import Offscreen, select_adapter
    from bench_contour_priority_aa import upload
    from bench_cluster_dag_multicut_final_msaa import camera_matrix, render

    positions, faces, source_positions, source_faces, bases, source_path, geometry_path, prior_path = common
    if args.step_scan is None or not args.step_scan.exists():
        raise ValueError("D3D12 backend requires the frozen geometry-only step scan")
    step_scan = json.loads(args.step_scan.read_text(encoding="utf-8"))
    if (step_scan["status"] != "geometry_preflight_complete" or
            step_scan["source_sha256"] != digest(source_path) or
            step_scan["geometry_sha256"] != digest(geometry_path) or
            step_scan["direction_sha256"] != direction_hash or
            step_scan["protocol_sha256"] != digest(args.protocol) or
            len(step_scan["directions"]) != len(directions)):
        raise ValueError("Geometry-only step scan does not match frozen inputs")
    eligibility = []
    for index, (direction, scan_row) in enumerate(zip(directions, step_scan["directions"], strict=True)):
        epsilon = float(scan_row["epsilon"])
        positive = positions + epsilon * direction
        negative = positions - epsilon * direction
        ratio = min(face_ratio(positions, positive, faces),
                    face_ratio(positions, negative, faces))
        eligibility.append({"index": index, "epsilon": epsilon,
                            "min_normal_ratio": ratio, "eligible": ratio >= FACE_FLOOR})
    rejected = [row["index"] for row in eligibility if not row["eligible"]]
    if rejected:
        output = {
            "status": "perturbation_eligibility_failed_before_msaa_scoring",
            "backend": "CPU geometry-only prerequisite for D3D12 4x MSAA",
            "source_sha256": digest(source_path), "geometry_sha256": digest(geometry_path),
            "prior_receipt_sha256": digest(prior_path),
            "direction_sha256": direction_hash, "script_sha256": digest(Path(__file__)),
            "protocol_sha256": digest(args.protocol),
            "step_scan_sha256": digest(args.step_scan),
            "epsilon": EPSILON, "normal_floor": FACE_FLOOR,
            "eligible_count": len(eligibility) - len(rejected),
            "direction_count": len(eligibility), "rejected_direction_indices": rejected,
            "directions": eligibility,
            "decision": "infeasible perturbation set; no finite differences or quality scores",
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"status": output["status"],
                          "eligible": output["eligible_count"],
                          "rejected": rejected, "out": str(args.out)}))
        return

    adapter = select_adapter("Intel(R) Iris(R) Xe Graphics", "D3D12")
    device_name = adapter.info.get("device", "")
    if (adapter.info.get("adapter_type") != "IntegratedGPU" or
            "Iris" not in device_name or "Xe" not in device_name or
            adapter.info.get("backend_type") != "D3D12"):
        raise RuntimeError(f"Refusing non-Iris-Xe hardware adapter: {dict(adapter.info)}")
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    raster = Offscreen(device, SIZE, SIZE, 1, False)
    high = Offscreen(device, HIGH_SIZE, HIGH_SIZE, 1, False)
    source_mesh = upload(device, source_positions, source_faces)
    references = []
    uniforms = []
    for basis in bases:
        uniforms.append(camera_matrix(high, basis))
        high_image = render(high, source_mesh, "msaa4").astype(np.float32) / 255.0
        references.append(high_image.reshape(SIZE, 2, SIZE, 2).mean(axis=(1, 3)))

    def objective(points, basis, reference):
        uniform = camera_matrix(raster, basis)
        mesh = upload(device, points.astype(np.float32), faces)
        image = render(raster, mesh, "msaa4").astype(np.float32) / 255.0
        value = float(np.mean((image - reference) ** 2))
        mesh[0].destroy()
        mesh[1].destroy()
        uniform.destroy()
        return value

    started = time.perf_counter()
    rows = []
    for direction_index, direction in enumerate(directions):
        epsilon = float(step_scan["directions"][direction_index]["epsilon"])
        positive = positions + epsilon * direction
        negative = positions - epsilon * direction
        ratio = min(face_ratio(positions, positive, faces),
                    face_ratio(positions, negative, faces))
        if ratio < FACE_FLOOR:
            raise ValueError(f"Direction {direction_index} violates normal floor: {ratio}")
        per_view = []
        for view_index, (basis, reference) in enumerate(zip(bases, references, strict=True)):
            plus_loss = objective(positive, basis, reference)
            minus_loss = objective(negative, basis, reference)
            per_view.append({"view_index": VIEW_INDICES[view_index],
                             "plus_mse": plus_loss, "minus_mse": minus_loss,
                             "central_difference": (plus_loss - minus_loss) / (2 * epsilon)})
        rows.append({"index": direction_index, "min_normal_ratio": ratio,
                     "epsilon": epsilon,
                     "gpu_directional_derivative": float(np.mean(
                         [entry["central_difference"] for entry in per_view])),
                     "views": per_view})
    for mesh_buffer in source_mesh[:2]:
        mesh_buffer.destroy()
    for uniform in uniforms:
        uniform.destroy()
    output = {
        "status": "d3d12_finite_differences_complete", "backend": "D3D12 4x MSAA",
        "source_sha256": digest(source_path), "geometry_sha256": digest(geometry_path),
        "prior_receipt_sha256": digest(prior_path), "direction_sha256": direction_hash,
        "protocol_sha256": digest(args.protocol), "step_scan_sha256": digest(args.step_scan),
        "script_sha256": digest(Path(__file__)), "adapter": dict(adapter.info),
        "wgpu_version": importlib.metadata.version("wgpu"),
        "view_indices": list(VIEW_INDICES), "directions": rows,
        "epsilon_rule": "per-direction maximum under normal-floor constraint",
        "elapsed_seconds": time.perf_counter() - started,
        "resolution": [SIZE, SIZE], "reference_resolution": [HIGH_SIZE, HIGH_SIZE],
        "shading": {"ambient": 0.20, "diffuse_scale": 0.75,
                    "light_direction": LIGHT.tolist(), "flat_face_normals": True},
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": output["status"], "out": str(args.out),
                      "views": len(bases), "directions": len(rows),
                      "adapter": dict(adapter.info),
                      "elapsed_seconds": output["elapsed_seconds"]}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("geometry", "cpu", "d3d12"), required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--directions", type=Path, required=True)
    parser.add_argument("--protocol", type=Path)
    parser.add_argument("--step-scan", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    common = load_inputs(args.source, args.geometry, args.prior_receipt)
    directions, direction_hash = directions_for(len(common[0]), args.directions)
    if args.protocol is None:
        parser.error("--protocol is required")
    if args.backend in ("cpu", "d3d12") and args.step_scan is None:
        parser.error("--step-scan is required for CPU and D3D12 backends")
    if args.backend == "geometry":
        run_geometry_preflight(args, common, directions, direction_hash)
    elif args.backend == "cpu":
        run_cpu(args, common, directions, direction_hash)
    else:
        run_d3d12(args, common, directions, direction_hash)


if __name__ == "__main__":
    main()

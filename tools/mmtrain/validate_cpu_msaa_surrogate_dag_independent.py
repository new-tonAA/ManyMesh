#!/usr/bin/env python3
"""Capture and validate renderer parity for full-resolution DAG/control meshes."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import tempfile
import time
import types

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))

SOURCE_SHA = "b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c"
GEOMETRY_SHA = "3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe"
PRIOR_SHA = "95ab6f518c57e1e7a34aa9c72ba0c16f763b0bb9716b2df6c59446ebecd8e200"
MANIFEST_SHA = "ef6d8cec4ed73372c5f105680fe3a251a29c25c6c10e0fd6bbdd3fb49b3636dd"
PATTERN_SHA = "a4b321b08a58c166342eb6ad78da8ea9a9e8f120949422d0c7aac52fee2a9c43"
SIZE = 640
HIGH = SIZE * 2
HELD_OUT = (1, 4, 7, 10, 13, 16, 19, 22)
DISTANCE = 3.2
FOCAL = 0.9 * DISTANCE
NEAR, FAR = 0.05, 25.0
LIGHT = np.asarray((0.36, 0.80, 0.48), dtype=np.float64)
SEED = 20261127


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_inputs(source_path, geometry_path, prior_path, manifest_path):
    expected = ((source_path, SOURCE_SHA), (geometry_path, GEOMETRY_SHA),
                (prior_path, PRIOR_SHA), (manifest_path, MANIFEST_SHA))
    for path, sha in expected:
        if digest(path) != sha:
            raise ValueError(f"Frozen input hash mismatch: {path}")
    if digest(ROOT / "tools/mmtrain/CPU_MSAA_SURROGATE_SAMPLE_POSITIONS_20261127.json") != PATTERN_SHA:
        raise ValueError("Measured D3D12 sample-pattern receipt changed")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    views = manifest["views"]
    if len(views) != 24 or [row["view_id"] for row in views] != list(range(24)):
        raise ValueError("Unexpected frozen view manifest")
    with np.load(geometry_path, allow_pickle=False) as data:
        source_positions = data["source_positions"].astype(np.float32)
        source_faces = data["source_faces"].astype(np.uint32)
        global_ids = data["global_ids"]
        arms = {"source": (source_positions, source_faces)}
        for count in (2286, 5290, 7934):
            key = f"cut_{count:05d}"
            local_union = data[f"{key}_union_ids"].astype(np.int64)
            global_faces = data[f"{key}_faces"].astype(np.int64)
            union_to_local = np.full(len(global_ids), -1, dtype=np.int64)
            union_to_local[local_union] = np.arange(len(local_union))
            local_faces = union_to_local[global_faces]
            if np.any(local_faces < 0) or len(local_faces) != count:
                raise ValueError(f"Malformed legal DAG cut at {count} faces")
            dag_positions = data["union_initial_positions"][local_union].astype(np.float32)
            arms[f"dag_{count:05d}"] = (dag_positions, local_faces.astype(np.uint32))
            control_positions = data[f"{key}_baseline_positions"].astype(np.float32)
            control_faces = data[f"{key}_baseline_faces"].astype(np.uint32)
            if len(control_faces) != count:
                raise ValueError(f"Malformed exact-face control at {count} faces")
            control_name = "qem" if count == 7934 else "meshoptimizer"
            arms[f"control_{count:05d}_{control_name}"] = (control_positions, control_faces)
    if len(source_faces) != 10580 or len(arms) != 7:
        raise ValueError("Unexpected source face count or renderer arm count")
    return arms, manifest


def add_fitted_arms(arms, args):
    if not args.fit_receipt:
        return None
    fit = json.loads(args.fit_receipt.read_text(encoding="utf-8"))
    fit_archive = args.fit_receipt.with_suffix(".npz")
    if (fit.get("status") != "cpu_independent_dag_cuts_and_controls_fit_complete" or
            fit.get("protocol_sha256") != digest(args.protocol) or
            fit.get("source_sha256") != SOURCE_SHA or
            fit.get("geometry_sha256") != GEOMETRY_SHA or
            digest(fit_archive) != fit.get("archive_sha256")):
        raise ValueError("Fitted geometry receipt does not match the frozen inputs")
    if not all(item.get("structural", {}).get("pass")
               for item in fit.get("arms", {}).values()):
        raise ValueError("Refusing hardware score for a structurally ineligible fit")
    with np.load(fit_archive, allow_pickle=False) as fitted:
        for count in (2286, 5290, 7934):
            raw_dag = arms[f"dag_{count:05d}"]
            fitted_key = f"dag_independent_{count:05d}_positions"
            fitted_positions = fitted[fitted_key].astype(np.float32)
            if len(fitted_positions) != len(raw_dag[0]):
                raise ValueError(f"Independent fit vertex count mismatch at {count} faces")
            arms[f"dagfit_{count:05d}"] = (fitted_positions, raw_dag[1])
            control_name = "qem" if count == 7934 else "meshoptimizer"
            key = f"control_{count:05d}_{control_name}"
            arms[f"controlfit_{count:05d}_{control_name}"] = (
                fitted[f"{key}_positions"].astype(np.float32), arms[key][1])
    return fit


def d3d_camera(raster, basis):
    import wgpu
    basis = np.asarray(basis, dtype=np.float64)
    scale = float(np.linalg.norm(basis[:, 0]))
    right, up, forward = basis[:, 0] / scale, -basis[:, 1] / scale, basis[:, 2] / scale
    eye = -DISTANCE * basis[:, 2] / scale**2
    camera = np.eye(4)
    camera[:3, :3] = (right, up, forward)
    camera[:3, 3] = -camera[:3, :3] @ eye
    transform = np.array(((FOCAL, 0, 0, 0), (0, FOCAL, 0, 0),
                          (0, 0, FAR / (FAR - NEAR), -FAR * NEAR / (FAR - NEAR)),
                          (0, 0, 1, 0)), dtype=np.float64)
    matrix = np.ascontiguousarray((transform @ camera).T, dtype=np.float32)
    uniform = raster.device.create_buffer_with_data(data=matrix, usage=wgpu.BufferUsage.UNIFORM)
    raster.camera = raster.device.create_bind_group(
        layout=raster.raster.get_bind_group_layout(0),
        entries=[{"binding": 0, "resource": {"buffer": uniform}}])
    raster.camera_msaa = raster.device.create_bind_group(
        layout=raster.raster_msaa.get_bind_group_layout(0),
        entries=[{"binding": 0, "resource": {"buffer": uniform}}])
    return uniform


def d3d_render(raster, mesh):
    import wgpu
    encoder = raster.device.create_command_encoder()
    raster.encode(encoder, mesh, "msaa4")
    raster.device.queue.submit([encoder.finish()])
    payload = raster.device.queue.read_texture(
        {"texture": raster.output},
        {"bytes_per_row": 4 * raster.width, "rows_per_image": raster.height},
        (raster.width, raster.height, 1))
    return np.frombuffer(payload, dtype=np.uint8).reshape(
        raster.height, raster.width, 4)[..., 0].astype(np.float32) / 255.0


def upload_flat(device, vertices, indices):
    """Upload flat-shaded triangle corners without importing the SSIM helper."""
    import wgpu

    triangles = vertices[indices]
    normals = np.cross(triangles[:, 1] - triangles[:, 0],
                       triangles[:, 2] - triangles[:, 0])
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    corners = np.column_stack((triangles.reshape(-1, 3),
                               np.repeat(normals, 3, axis=0)))
    packed = np.ascontiguousarray(corners, dtype=np.float32)
    sequence = np.arange(len(packed), dtype=np.uint32)
    return (device.create_buffer_with_data(data=packed, usage=wgpu.BufferUsage.VERTEX),
            device.create_buffer_with_data(data=sequence, usage=wgpu.BufferUsage.INDEX),
            len(sequence))


def capture_d3d12(args, arms, manifest):
    import wgpu

    # This capture never computes SSIM. bench_component_gpu imports an optional
    # SSIM helper at module load, whose SciPy DLL is blocked in this Windows
    # Python environment. Isolate that unused import so the already validated
    # WGPU raster path can still run; the actual metric scorer runs in pinned WSL.
    skimage_package = types.ModuleType("skimage")
    skimage_package.__path__ = []
    skimage_metrics = types.ModuleType("skimage.metrics")
    def unused_ssim(*_args, **_kwargs):
        raise RuntimeError("SSIM is evaluated by the pinned WSL scorer")
    skimage_metrics.structural_similarity = unused_ssim
    skimage_package.metrics = skimage_metrics
    sys.modules.setdefault("skimage", skimage_package)
    sys.modules.setdefault("skimage.metrics", skimage_metrics)
    from bench_component_gpu import Offscreen, select_adapter

    adapter = select_adapter("Intel(R) Iris(R) Xe Graphics", "D3D12")
    if (adapter.info.get("adapter_type") != "IntegratedGPU" or
            "Iris" not in adapter.info.get("device", "") or
            adapter.info.get("backend_type") != "D3D12"):
        raise RuntimeError(f"Expected local Iris Xe D3D12, got {dict(adapter.info)}")
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    low = Offscreen(device, SIZE, SIZE, 1, False)
    high = Offscreen(device, HIGH, HIGH, 1, False)
    meshes = {name: upload_flat(device, *geometry) for name, geometry in arms.items()
              if name != "source"}
    source_mesh = upload_flat(device, *arms["source"])
    captures = {"source": np.empty((24, SIZE, SIZE), dtype=np.float32)}
    captures.update({name: np.empty((24, SIZE, SIZE), dtype=np.float32)
                     for name in meshes})
    started = time.perf_counter()
    for view in manifest["views"]:
        index = int(view["view_id"])
        basis = np.asarray(view["basis"], dtype=np.float64)
        uniforms = (d3d_camera(low, basis), d3d_camera(high, basis))
        source_high = d3d_render(high, source_mesh)
        captures["source"][index] = source_high.reshape(SIZE, 2, SIZE, 2).mean(axis=(1, 3))
        for name, mesh in meshes.items():
            captures[name][index] = d3d_render(low, mesh)
        for uniform in uniforms:
            uniform.destroy()
        print(json.dumps({"backend": "d3d12", "view": index,
                          "elapsed_seconds": round(time.perf_counter() - started, 2)}), flush=True)
    for vertices, indices, _ in (*meshes.values(), source_mesh):
        vertices.destroy()
        indices.destroy()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    archive = args.out.with_suffix(".npz")
    np.savez_compressed(archive, **captures)
    receipt = {
        "status": "raw_d3d12_captures_complete", "backend": "Intel Iris Xe D3D12 4x MSAA",
        "source_sha256": digest(args.source), "geometry_sha256": digest(args.geometry),
        "prior_receipt_sha256": digest(args.prior_receipt),
        "fit_receipt_sha256": (digest(args.fit_receipt) if args.fit_receipt else None),
        "fit_archive_sha256": (digest(args.fit_receipt.with_suffix(".npz"))
                               if args.fit_receipt else None),
        "manifest_sha256": digest(args.manifest), "protocol_sha256": digest(args.protocol),
        "sample_pattern_sha256": PATTERN_SHA, "runner_sha256": digest(Path(__file__)),
        "capture_archive_sha256": digest(archive), "capture_archive_bytes": archive.stat().st_size,
        "adapter": dict(adapter.info), "wgpu_version": importlib.metadata.version("wgpu"),
        "reference": "source 1280x1280 4x MSAA then 2x2 linear box resolve",
        "candidate": "six raw or independently fitted DAG/control geometries, 640x640 4x MSAA",
        "arm_face_counts": {name: int(len(mesh[1])) for name, mesh in arms.items()},
        "resolution": [SIZE, SIZE], "view_count": 24,
        "elapsed_seconds": time.perf_counter() - started,
    }
    args.out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "archive_bytes": archive.stat().st_size,
                      "elapsed_seconds": receipt["elapsed_seconds"]}), flush=True)


def capture_cpu(args, arms, manifest):
    import mitsuba as mi
    mi.set_variant("llvm_ad_rgb")
    from probe_mitsuba_shader_matched_fullmesh_gradient_smoke import (
        sensor, write_colored_triangle_soup)
    from probe_mitsuba_shader_matched_projective_primal_parity import scene

    pattern_path = ROOT / "tools/mmtrain/CPU_MSAA_SURROGATE_SAMPLE_POSITIONS_20261127.json"
    pattern = json.loads(pattern_path.read_text(encoding="utf-8"))
    offsets = {(row["axis"], row["sample_index"]): row["subpixel_coordinate_px"]
               for row in pattern["rows"]}
    gpu_receipt = json.loads(args.gpu_receipt.read_text(encoding="utf-8"))
    gpu_archive = args.gpu_receipt.with_suffix(".npz")
    if digest(gpu_archive) != gpu_receipt["capture_archive_sha256"]:
        raise ValueError("D3D12 raw capture archive hash mismatch")
    with np.load(gpu_archive, allow_pickle=False) as refs:
        source_reference = refs["source"]
    with tempfile.TemporaryDirectory(prefix="mm-dag-parity-") as temp_name:
        temp = Path(temp_name)
        scenes = {}
        values = {}
        for name, (positions, faces) in arms.items():
            path = temp / f"{name}.ply"
            values[name] = write_colored_triangle_soup(path, positions, faces)
            scenes[name] = scene(mi, path, {"type": "path", "max_depth": 1})
        captures = {name: np.empty((24, SIZE, SIZE), dtype=np.float32)
                    for name in arms if name != "source"}
        started = time.perf_counter()
        for view in manifest["views"]:
            index = int(view["view_id"])
            basis = np.asarray(view["basis"], dtype=np.float64)
            for name in captures:
                accumulator = np.zeros((SIZE, SIZE), dtype=np.float64)
                for sample in range(4):
                    sx, sy = offsets[("x", sample)], offsets[("y", sample)]
                    camera = sensor(mi, basis, SIZE, SIZE,
                                    (sx - 0.5) / SIZE, (sy - 0.5) / SIZE)
                    image = mi.render(scenes[name], sensor=camera,
                                      seed=SEED + index * 4 + sample).numpy()
                    accumulator += image[..., 0].astype(np.float64) / 4.0
                captures[name][index] = accumulator.astype(np.float32)
            print(json.dumps({"backend": "mitsuba", "view": index,
                              "elapsed_seconds": round(time.perf_counter() - started, 2)}), flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    archive = args.out.with_suffix(".npz")
    np.savez_compressed(archive, **captures)
    receipt = {
        "status": "raw_cpu_captures_complete", "backend": "Mitsuba llvm_ad_rgb primary-ray emission",
        "source_sha256": digest(args.source), "geometry_sha256": digest(args.geometry),
        "prior_receipt_sha256": digest(args.prior_receipt),
        "manifest_sha256": digest(args.manifest), "protocol_sha256": digest(args.protocol),
        "pattern_sha256": PATTERN_SHA, "gpu_receipt_sha256": digest(args.gpu_receipt),
        "gpu_archive_sha256": digest(gpu_archive), "runner_sha256": digest(Path(__file__)),
        "capture_archive_sha256": digest(archive), "capture_archive_bytes": archive.stat().st_size,
        "sample_mode": "four deterministic 1-spp captures using measured D3D12 offsets",
        "source_reference_sha256": hashlib.sha256(source_reference.tobytes()).hexdigest(),
        "arm_face_counts": {name: int(len(mesh[1])) for name, mesh in arms.items()},
        "resolution": [SIZE, SIZE], "view_count": 24,
        "package_versions": {name: importlib.metadata.version(name)
                             for name in ("mitsuba", "drjit", "numpy")},
        "platform": platform.platform(), "elapsed_seconds": time.perf_counter() - started,
    }
    args.out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "archive_bytes": archive.stat().st_size,
                      "elapsed_seconds": receipt["elapsed_seconds"]}), flush=True)


def score(args):
    cpu = json.loads(args.cpu_receipt.read_text(encoding="utf-8"))
    gpu = json.loads(args.gpu_receipt.read_text(encoding="utf-8"))
    cpu_archive, gpu_archive = args.cpu_receipt.with_suffix(".npz"), args.gpu_receipt.with_suffix(".npz")
    if (cpu.get("status") != "raw_cpu_captures_complete" or
            gpu.get("status") != "raw_d3d12_captures_complete" or
            digest(cpu_archive) != cpu["capture_archive_sha256"] or
            digest(gpu_archive) != gpu["capture_archive_sha256"]):
        raise ValueError("Incomplete or corrupted renderer captures")
    for field in ("manifest_sha256", "source_sha256", "geometry_sha256",
                  "prior_receipt_sha256", "protocol_sha256"):
        if cpu.get(field) != gpu.get(field):
            raise ValueError(f"CPU and D3D12 receipts disagree on {field}")
    rows = []
    passes = True
    with np.load(cpu_archive, allow_pickle=False) as cpu_images, np.load(gpu_archive, allow_pickle=False) as gpu_images:
        for arm in sorted(cpu_images.files):
            x, y = cpu_images[arm].astype(np.float64), gpu_images[arm].astype(np.float64)
            for index in range(24):
                a, b = x[index].ravel(), y[index].ravel()
                corr = float(np.corrcoef(a, b)[0, 1])
                rmse = float(np.sqrt(np.mean((a - b) ** 2)))
                row_pass = bool(corr >= 0.99 and rmse <= 0.02)
                passes &= row_pass
                rows.append({"arm": arm, "view_id": index,
                             "split": "held_out" if index in HELD_OUT else "train",
                             "pearson_correlation": corr, "linear_gray_rmse": rmse,
                             "cpu_mean": float(a.mean()), "d3d12_mean": float(b.mean()),
                             "pass": row_pass})
    out = {
        "status": "renderer_parity_scored",
        "decision": "eligible_for_fitting" if passes else "stop_before_fitting_renderer_parity_failed",
        "pass": bool(passes), "source_sha256": gpu["source_sha256"],
        "geometry_sha256": gpu["geometry_sha256"],
        "manifest_sha256": gpu["manifest_sha256"],
        "protocol_sha256": gpu["protocol_sha256"],
        "cpu_receipt_sha256": digest(args.cpu_receipt),
        "gpu_receipt_sha256": digest(args.gpu_receipt),
        "comparison_count": len(rows),
        "thresholds": {"pearson_min": 0.99, "linear_gray_rmse_max": 0.02},
        "all_pairs_pass": bool(passes), "per_pair": rows,
        "scope": "one reused development asset; primal image parity only",
        "limitations": ["does not validate gradients", "does not measure geometry quality",
                        "does not establish held-out-asset generalization", "not mobile evidence"],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    failed = [row for row in rows if not row["pass"]]
    print(json.dumps({"decision": out["decision"], "pairs": len(rows),
                      "failed_pairs": len(failed),
                      "min_correlation": min(row["pearson_correlation"] for row in rows),
                      "max_rmse": max(row["linear_gray_rmse"] for row in rows)}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("d3d12", "cpu", "score"), required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--gpu-receipt", type=Path)
    parser.add_argument("--cpu-receipt", type=Path)
    parser.add_argument("--fit-receipt", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.backend == "score":
        if not args.cpu_receipt or not args.gpu_receipt:
            parser.error("score requires --cpu-receipt and --gpu-receipt")
        score(args)
        return
    arms, manifest = load_inputs(args.source, args.geometry, args.prior_receipt, args.manifest)
    if args.backend == "d3d12":
        fit = add_fitted_arms(arms, args)
        capture_d3d12(args, arms, manifest)
    else:
        if not args.gpu_receipt:
            parser.error("cpu requires --gpu-receipt")
        capture_cpu(args, arms, manifest)


if __name__ == "__main__":
    main()

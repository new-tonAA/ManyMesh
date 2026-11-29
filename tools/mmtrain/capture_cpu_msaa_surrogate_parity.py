#!/usr/bin/env python3
"""Capture matched CPU spp and Iris Xe 4x-MSAA reference/candidate images."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from probe_cpu_msaa_surrogate_fidelity import (HIGH_SIZE, SIZE, VIEW_INDICES,
    _mitsuba_scene, _sensor, digest, load_inputs)


def run_cpu(args, common):
    import mitsuba as mi

    mi.set_variant("llvm_ad_rgb")
    positions, faces, source_positions, source_faces, bases, source_path, geometry_path, prior_path = common
    captures = {"cpu_source": [], "cpu_candidate": []}
    with __import__("tempfile").TemporaryDirectory(prefix="mm-msaa-parity-") as temp:
        temp = Path(temp)
        source_scene = _mitsuba_scene(mi, temp / "source.ply", source_positions,
                                      source_faces, False)
        candidate_scene = _mitsuba_scene(mi, temp / "candidate.ply", positions,
                                         faces, False)
        for index, basis in enumerate(bases):
            high_sensor = _sensor(mi, basis, HIGH_SIZE, HIGH_SIZE)
            sensor = _sensor(mi, basis, SIZE, SIZE)
            source = mi.render(source_scene, sensor=high_sensor,
                               seed=20261127 + index).numpy()[..., 0]
            source = source.reshape(SIZE, 2, SIZE, 2).mean(axis=(1, 3))
            candidate = mi.render(candidate_scene, sensor=sensor,
                                  seed=20261127 + index).numpy()[..., 0]
            captures["cpu_source"].append(source.astype(np.float32))
            captures["cpu_candidate"].append(candidate.astype(np.float32))
    captures = {key: np.stack(value) for key, value in captures.items()}
    package_versions = {name: importlib.metadata.version(name)
                        for name in ("mitsuba", "drjit", "numpy")}
    adapter = None
    backend = "Mitsuba llvm_ad_rgb CPU"
    return save_capture(args, common, captures, backend, package_versions, adapter)


def run_d3d12(args, common):
    import wgpu
    from bench_component_gpu import Offscreen, select_adapter
    from bench_contour_priority_aa import upload
    from bench_cluster_dag_multicut_final_msaa import camera_matrix, render

    positions, faces, source_positions, source_faces, bases, source_path, geometry_path, prior_path = common
    adapter_obj = select_adapter("Intel(R) Iris(R) Xe Graphics", "D3D12")
    adapter = dict(adapter_obj.info)
    if (adapter.get("adapter_type") != "IntegratedGPU" or
            "Iris" not in adapter.get("device", "") or
            "Xe" not in adapter.get("device", "") or
            adapter.get("backend_type") != "D3D12"):
        raise RuntimeError(f"Refusing non-Iris-Xe hardware adapter: {adapter}")
    device = adapter_obj.request_device_sync(required_features=["timestamp-query"])
    raster = Offscreen(device, SIZE, SIZE, 1, False)
    high = Offscreen(device, HIGH_SIZE, HIGH_SIZE, 1, False)
    source_mesh = upload(device, source_positions, source_faces)
    candidate_mesh = upload(device, positions, faces)
    captures = {"gpu_source": [], "gpu_candidate": []}
    uniforms = []
    for basis in bases:
        uniforms.append(camera_matrix(high, basis))
        source = render(high, source_mesh, "msaa4").astype(np.float32) / 255.0
        source = source.reshape(SIZE, 2, SIZE, 2).mean(axis=(1, 3))
        uniforms.append(camera_matrix(raster, basis))
        candidate = render(raster, candidate_mesh, "msaa4").astype(np.float32) / 255.0
        captures["gpu_source"].append(source)
        captures["gpu_candidate"].append(candidate)
    captures = {key: np.stack(value) for key, value in captures.items()}
    for mesh_buffer in (*source_mesh[:2], *candidate_mesh[:2], *uniforms):
        mesh_buffer.destroy()
    return save_capture(args, common, captures, "D3D12 4x MSAA",
                        {"wgpu": importlib.metadata.version("wgpu"),
                         "numpy": np.__version__}, adapter)


def save_capture(args, common, captures, backend, package_versions, adapter):
    _, _, _, _, _, source_path, geometry_path, prior_path = common
    args.out.parent.mkdir(parents=True, exist_ok=True)
    capture_path = args.out.with_suffix(".npz")
    np.savez_compressed(capture_path, **captures)
    result = {
        "status": "capture_complete", "backend": backend,
        "source_sha256": digest(source_path), "geometry_sha256": digest(geometry_path),
        "prior_receipt_sha256": digest(prior_path),
        "capture_archive_sha256": digest(capture_path),
        "capture_archive_bytes": capture_path.stat().st_size,
        "script_sha256": digest(Path(__file__)),
        "renderer_runner_sha256": digest(ROOT / "tools/mmtrain/probe_cpu_msaa_surrogate_fidelity.py"),
        "view_indices": list(VIEW_INDICES), "resolution": [SIZE, SIZE],
        "source_reference_resolution": [HIGH_SIZE, HIGH_SIZE],
        "sample_mode": "4 spp" if backend.startswith("Mitsuba") else "4x MSAA",
        "package_versions": package_versions, "adapter": adapter,
        "captures": sorted(captures),
    }
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "backend": backend,
                      "out": str(args.out), "archive": str(capture_path),
                      "archive_bytes": result["capture_archive_bytes"]}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("cpu", "d3d12"), required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    common = load_inputs(args.source, args.geometry, args.prior_receipt)
    if args.backend == "cpu":
        run_cpu(args, common)
    else:
        run_d3d12(args, common)


if __name__ == "__main__":
    main()

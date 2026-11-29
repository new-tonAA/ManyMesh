#!/usr/bin/env python3
"""Capture a deterministic stratified CPU renderer parity diagnostic."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
import probe_cpu_msaa_surrogate_fidelity as base

LIGHT = base.LIGHT
SIZE = base.SIZE
HIGH_SIZE = base.HIGH_SIZE
VIEW_INDICES = base.VIEW_INDICES


def scene(mi, path, positions, faces, width, height):
    base._write_flat_ply(path, positions, faces)
    return mi.load_dict({
        "type": "scene",
        "integrator": {"type": "direct_projective", "sppp": 0,
                       "sppc": 0, "sppi": 0},
        "background": {"type": "constant", "radiance": {
            "type": "rgb", "value": [0.0, 0.0, 0.0]}},
        "key_light": {"type": "directional", "direction": (-LIGHT).tolist(),
                      "irradiance": {"type": "rgb", "value":
                                     [float(0.75 * np.pi)] * 3}},
        "shape": {"type": "ply", "filename": str(path), "face_normals": True,
                  "bsdf": {"type": "diffuse", "reflectance": {
                      "type": "rgb", "value": [1.0, 1.0, 1.0]}},
                  "emitter": {"type": "area", "radiance": {
                      "type": "rgb", "value": [0.20, 0.20, 0.20]},
                              "sampling_weight": 0.0}},
        "sensor": {"type": "perspective",
                   "film": {"type": "hdrfilm", "width": width,
                            "height": height, "pixel_format": "rgb",
                            "sample_border": True,
                            "rfilter": {"type": "box"}},
                   "sampler": {"type": "stratified", "sample_count": 4,
                               "jitter": False}},
    })


def sensor(mi, basis, width, height):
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
        "sampler": {"type": "stratified", "sample_count": 4,
                    "jitter": False},
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    import mitsuba as mi

    mi.set_variant("llvm_ad_rgb")
    _, _, source_positions, source_faces, bases, source_path, geometry_path, prior_path = \
        base.load_inputs(args.source, args.geometry, args.prior_receipt)
    with np.load(geometry_path, allow_pickle=False) as arrays:
        positions = arrays["cut_02286_baseline_fit"].astype(np.float32)
        faces = arrays["cut_02286_baseline_faces"].astype(np.uint32)
    captures = {"cpu_source": [], "cpu_candidate": []}
    with tempfile.TemporaryDirectory(prefix="mm-stratified-parity-") as temp:
        temp = Path(temp)
        source_scene = scene(mi, temp / "source.ply", source_positions,
                             source_faces, SIZE, SIZE)
        candidate_scene = scene(mi, temp / "candidate.ply", positions,
                                faces, SIZE, SIZE)
        for index, basis_vec in enumerate(bases):
            high_sensor = sensor(mi, basis_vec, HIGH_SIZE, HIGH_SIZE)
            raster_sensor = sensor(mi, basis_vec, SIZE, SIZE)
            source = mi.render(source_scene, sensor=high_sensor,
                               seed=base.SEED + index).numpy()[..., 0]
            source = source.reshape(SIZE, 2, SIZE, 2).mean(axis=(1, 3))
            candidate = mi.render(candidate_scene, sensor=raster_sensor,
                                  seed=base.SEED + index).numpy()[..., 0]
            captures["cpu_source"].append(source.astype(np.float32))
            captures["cpu_candidate"].append(candidate.astype(np.float32))
    captures = {key: np.stack(value) for key, value in captures.items()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    archive = args.out.with_suffix(".npz")
    np.savez_compressed(archive, **captures)
    result = {
        "status": "capture_complete",
        "backend": "Mitsuba llvm_ad_rgb CPU",
        "source_sha256": base.digest(source_path),
        "geometry_sha256": base.digest(geometry_path),
        "prior_receipt_sha256": base.digest(prior_path),
        "capture_archive_sha256": base.digest(archive),
        "capture_archive_bytes": archive.stat().st_size,
        "script_sha256": base.digest(Path(__file__)),
        "protocol_sha256": base.digest(args.protocol),
        "base_runner_sha256": base.digest(Path(base.__file__)),
        "view_indices": list(VIEW_INDICES),
        "resolution": [SIZE, SIZE],
        "source_reference_resolution": [HIGH_SIZE, HIGH_SIZE],
        "sample_mode": "4 spp; stratified 2x2; jitter=false; emitter sampling_weight=0",
        "package_versions": {name: importlib.metadata.version(name)
                              for name in ("mitsuba", "drjit", "numpy")},
        "captures": sorted(captures),
    }
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "out": str(args.out),
                      "archive_bytes": result["capture_archive_bytes"]}))


if __name__ == "__main__":
    main()

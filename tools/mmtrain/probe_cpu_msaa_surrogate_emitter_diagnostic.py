#!/usr/bin/env python3
"""Post-hoc smoke and parity diagnostic for Mitsuba's ambient area emitter."""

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


def plane_smoke(mi, out):
    vertices = np.asarray([[-10, -10, 0], [10, -10, 0], [10, 10, 0],
                           [-10, 10, 0]], dtype=np.float32)
    faces = np.asarray([[0, 1, 2], [0, 2, 3]], dtype=np.uint32)
    rows = []
    with tempfile.TemporaryDirectory(prefix="mm-emitter-smoke-") as temp:
        mesh_path = Path(temp) / "plane.ply"
        base._write_flat_ply(mesh_path, vertices, faces)
        for sampling_weight in (None, 0.0, "absent"):
            for spp in (4, 64):
                shape = {"type": "ply", "filename": str(mesh_path),
                         "face_normals": True,
                         "bsdf": {"type": "diffuse", "reflectance":
                                  {"type": "rgb", "value": [1, 1, 1]}}}
                if sampling_weight != "absent":
                    emitter = {"type": "area", "radiance": {"type": "rgb",
                               "value": [0.20, 0.20, 0.20]}}
                    if sampling_weight is not None:
                        emitter["sampling_weight"] = sampling_weight
                    shape["emitter"] = emitter
                scene = mi.load_dict({
                    "type": "scene",
                    "integrator": {"type": "direct_projective", "sppp": spp,
                                   "sppc": spp, "sppi": 0},
                    "key_light": {"type": "directional",
                                  "direction": (-LIGHT).tolist(),
                                  "irradiance": {"type": "rgb", "value":
                                                 [float(0.75 * np.pi)] * 3}},
                    "shape": shape,
                    "sensor": {"type": "perspective",
                               "to_world": mi.ScalarTransform4f.look_at(
                                   origin=[0, 0, 3.2], target=[0, 0, 0], up=[0, 1, 0]),
                               "fov": 38.3,
                               "film": {"type": "hdrfilm", "width": 128,
                                        "height": 128, "pixel_format": "rgb",
                                        "rfilter": {"type": "box"}},
                               "sampler": {"type": "independent",
                                           "sample_count": spp}},
                })
                image = mi.render(scene, seed=123).numpy()[..., 0]
                interior = image[16:-16, 16:-16]
                rows.append({
                    "sampling_weight": sampling_weight,
                    "spp": spp,
                    "mean": float(interior.mean()),
                    "stddev": float(interior.std()),
                    "min": float(interior.min()),
                    "max": float(interior.max()),
                    "expected_mean": float(0.20 + 0.75 * LIGHT[2]
                                            if sampling_weight != "absent"
                                            else 0.75 * LIGHT[2]),
                })
    result = {"status": "synthetic_smoke_complete", "rows": rows,
              "expected_directional_only": float(0.75 * LIGHT[2]),
              "script_sha256": base.digest(Path(__file__))}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "rows": rows, "out": str(out)}))


def scene(mi, path, positions, faces):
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
                   "film": {"type": "hdrfilm", "width": SIZE,
                            "height": SIZE, "pixel_format": "rgb",
                            "sample_border": True,
                            "rfilter": {"type": "box"}},
                   "sampler": {"type": "independent", "sample_count": 4}},
    })


def capture_cpu(args, common):
    import mitsuba as mi

    mi.set_variant("llvm_ad_rgb")
    _, _, source_positions, source_faces, bases, source_path, geometry_path, prior_path = common
    with np.load(geometry_path, allow_pickle=False) as arrays:
        positions = arrays["cut_02286_baseline_fit"].astype(np.float32)
        faces = arrays["cut_02286_baseline_faces"].astype(np.uint32)
    captures = {"cpu_source": [], "cpu_candidate": []}
    with tempfile.TemporaryDirectory(prefix="mm-emitter-parity-") as temp:
        temp = Path(temp)
        source_scene = scene(mi, temp / "source.ply", source_positions, source_faces)
        candidate_scene = scene(mi, temp / "candidate.ply", positions, faces)
        for index, basis in enumerate(bases):
            high_sensor = base._sensor(mi, basis, HIGH_SIZE, HIGH_SIZE)
            sensor = base._sensor(mi, basis, SIZE, SIZE)
            source = mi.render(source_scene, sensor=high_sensor,
                               seed=base.SEED + index).numpy()[..., 0]
            source = source.reshape(SIZE, 2, SIZE, 2).mean(axis=(1, 3))
            candidate = mi.render(candidate_scene, sensor=sensor,
                                  seed=base.SEED + index).numpy()[..., 0]
            captures["cpu_source"].append(source.astype(np.float32))
            captures["cpu_candidate"].append(candidate.astype(np.float32))
    captures = {key: np.stack(value) for key, value in captures.items()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    archive = args.out.with_suffix(".npz")
    np.savez_compressed(archive, **captures)
    result = {
        "status": "capture_complete", "backend": "Mitsuba llvm_ad_rgb CPU",
        "source_sha256": base.digest(source_path),
        "geometry_sha256": base.digest(geometry_path),
        "prior_receipt_sha256": base.digest(prior_path),
        "capture_archive_sha256": base.digest(archive),
        "capture_archive_bytes": archive.stat().st_size,
        "script_sha256": base.digest(Path(__file__)),
        "base_runner_sha256": base.digest(Path(base.__file__)),
        "protocol_sha256": base.digest(args.protocol),
        "view_indices": list(VIEW_INDICES), "resolution": [SIZE, SIZE],
        "source_reference_resolution": [HIGH_SIZE, HIGH_SIZE],
        "sample_mode": "4 spp; area emitter sampling_weight 0",
        "package_versions": {name: importlib.metadata.version(name)
                              for name in ("mitsuba", "drjit", "numpy")},
        "captures": sorted(captures),
    }
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "out": str(args.out),
                      "archive_bytes": result["capture_archive_bytes"]}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("smoke", "capture-cpu"), required=True)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--geometry", type=Path)
    parser.add_argument("--prior-receipt", type=Path)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    import mitsuba as mi
    mi.set_variant("llvm_ad_rgb")
    if args.mode == "smoke":
        plane_smoke(mi, args.out)
    else:
        for name in ("source", "geometry", "prior_receipt"):
            if getattr(args, name) is None:
                parser.error(f"--{name.replace('_', '-')} is required in capture-cpu mode")
        capture_cpu(args, base.load_inputs(args.source, args.geometry,
                                           args.prior_receipt))


if __name__ == "__main__":
    main()

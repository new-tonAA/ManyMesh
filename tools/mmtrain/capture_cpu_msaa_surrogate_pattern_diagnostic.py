#!/usr/bin/env python3
"""Capture CPU renders at the measured Iris Xe 4x-MSAA sample positions."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from probe_cpu_msaa_surrogate_fidelity import (HIGH_SIZE, LIGHT, SIZE,
    _write_flat_ply, digest, load_inputs)


def pattern_scene(mi, path, positions, faces):
    _write_flat_ply(path, positions, faces)
    return mi.load_dict({
        "type": "scene",
        "integrator": {"type": "direct_projective", "sppp": 1,
                       "sppc": 1, "sppi": 0},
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
                   "sampler": {"type": "stratified", "sample_count": 1,
                               "jitter": False}},
    })


def sensor(mi, basis, width, height, offset_x, offset_y):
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
        "principal_point_offset_x": float(offset_x),
        "principal_point_offset_y": float(offset_y),
        "film": {"type": "hdrfilm", "width": width, "height": height,
                 "pixel_format": "rgb", "sample_border": True,
                 "rfilter": {"type": "box"}},
        "sampler": {"type": "stratified", "sample_count": 1,
                    "jitter": False},
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--pattern-receipt", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    pattern = json.loads(args.pattern_receipt.read_text(encoding="utf-8"))
    if pattern.get("status") != "sample_positions_measured" or not pattern.get("positions_measured"):
        raise ValueError("Measured D3D12 sample positions are required")
    offsets = {(row["axis"], row["sample_index"]): row["subpixel_coordinate_px"]
               for row in pattern["rows"]}
    if len(offsets) != 8:
        raise ValueError("Expected four measured coordinates on each axis")

    import mitsuba as mi

    mi.set_variant("llvm_ad_rgb")
    positions, faces, source_positions, source_faces, bases, source_path, geometry_path, prior_path = load_inputs(
        args.source, args.geometry, args.prior_receipt)
    captures = {"cpu_source": [], "cpu_candidate": []}
    for sample in range(4):
        captures[f"cpu_source_sample_{sample}"] = []
        captures[f"cpu_candidate_sample_{sample}"] = []
    with __import__("tempfile").TemporaryDirectory(prefix="mm-msaa-pattern-") as temporary:
        temporary = Path(temporary)
        source_scene = pattern_scene(mi, temporary / "source.ply", source_positions,
                                     source_faces)
        candidate_scene = pattern_scene(mi, temporary / "candidate.ply", positions,
                                        faces)

        for index, basis in enumerate(bases):
            # The saved D3D12 source was rendered at 2x linear resolution and
            # box-averaged to 640x640; reproduce that construction exactly.
            source_accum = np.zeros((HIGH_SIZE, HIGH_SIZE), dtype=np.float64)
            candidate_accum = np.zeros((SIZE, SIZE), dtype=np.float64)
            for sample in range(4):
                sx = offsets[("x", sample)]
                sy = offsets[("y", sample)]
                high_sensor = sensor(mi, basis, HIGH_SIZE, HIGH_SIZE,
                                     (sx - 0.5) / HIGH_SIZE,
                                     (sy - 0.5) / HIGH_SIZE)
                low_sensor = sensor(mi, basis, SIZE, SIZE,
                                    (sx - 0.5) / SIZE,
                                    (sy - 0.5) / SIZE)
                source = mi.render(source_scene, sensor=high_sensor,
                                   seed=20261127 + index * 4 + sample).numpy()[..., 0]
                candidate = mi.render(candidate_scene, sensor=low_sensor,
                                      seed=20261127 + index * 4 + sample).numpy()[..., 0]
                source = np.asarray(source, dtype=np.float32)
                candidate = np.asarray(candidate, dtype=np.float32)
                source_resolved = source.reshape(SIZE, 2, SIZE, 2).mean(axis=(1, 3))
                captures[f"cpu_source_sample_{sample}"].append(source_resolved)
                captures[f"cpu_candidate_sample_{sample}"].append(candidate)
                source_accum += np.asarray(source, dtype=np.float64) / 4.0
                candidate_accum += np.asarray(candidate, dtype=np.float64) / 4.0
            source_resolved = source_accum.reshape(SIZE, 2, SIZE, 2).mean(axis=(1, 3))
            captures["cpu_source"].append(source_resolved.astype(np.float32))
            captures["cpu_candidate"].append(candidate_accum.astype(np.float32))

    captures = {key: np.stack(value) for key, value in captures.items()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    archive = args.out.with_suffix(".npz")
    np.savez_compressed(archive, **captures)
    result = {
        "status": "capture_complete",
        "backend": "Mitsuba llvm_ad_rgb CPU with measured D3D12 sample offsets",
        "source_sha256": digest(source_path), "geometry_sha256": digest(geometry_path),
        "prior_receipt_sha256": digest(prior_path),
        "protocol_sha256": digest(args.protocol),
        "pattern_receipt_sha256": digest(args.pattern_receipt),
        "pattern_script_sha256": pattern["script_sha256"],
        "capture_archive_sha256": digest(archive),
        "capture_archive_bytes": archive.stat().st_size,
        "script_sha256": digest(Path(__file__)),
        "base_runner_sha256": digest(ROOT / "tools/mmtrain/probe_cpu_msaa_surrogate_fidelity.py"),
        "view_indices": [0, 4, 8, 12, 16, 20],
        "resolution": [SIZE, SIZE], "source_reference_resolution": [HIGH_SIZE, HIGH_SIZE],
        "sample_mode": "four fixed 1-spp captures averaged at the measured D3D12 4x pattern",
        "sample_positions_px": [{"sample_index": sample,
                                 "x": offsets[("x", sample)],
                                 "y": offsets[("y", sample)]}
                                for sample in range(4)],
        "ambient_emitter_sampling_weight": 0.0,
        "direct_projective_sppp_sppc_per_camera_sample": 1,
        "package_versions": {name: importlib.metadata.version(name)
                             for name in ("mitsuba", "drjit", "numpy")},
        "captures": sorted(captures),
        "limits": ["post-hoc renderer parity diagnostic", "reuses six development views",
                   "not gradient validation", "not quality, generalization, or performance evidence"],
    }
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "views": len(bases),
                      "sample_positions_px": result["sample_positions_px"],
                      "archive_bytes": result["capture_archive_bytes"],
                      "out": str(args.out)}))


if __name__ == "__main__":
    main()

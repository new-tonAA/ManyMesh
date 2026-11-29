#!/usr/bin/env python3
"""Check flat-plane radiance for one-spp direct_projective CPU captures."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from probe_cpu_msaa_surrogate_fidelity import LIGHT, _write_flat_ply


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    import mitsuba as mi
    mi.set_variant("llvm_ad_rgb")

    expected = float(0.20 + 0.75 * LIGHT[2])
    vertices = np.asarray([[-10, -10, 0], [10, -10, 0], [10, 10, 0],
                           [-10, 10, 0]], dtype=np.float32)
    faces = np.asarray([[0, 1, 2], [0, 2, 3]], dtype=np.uint32)
    rows = []
    with tempfile.TemporaryDirectory(prefix="mm-one-spp-smoke-") as temp:
        path = Path(temp) / "plane.ply"
        _write_flat_ply(path, vertices, faces)
        for sppp, sppc, sampler_count in ((1, 1, 1), (4, 4, 1), (4, 4, 4)):
            scene = mi.load_dict({
                "type": "scene",
                "integrator": {"type": "direct_projective", "sppp": sppp,
                               "sppc": sppc, "sppi": 0},
                "key_light": {"type": "directional", "direction": (-LIGHT).tolist(),
                              "irradiance": {"type": "rgb", "value":
                                             [float(0.75 * np.pi)] * 3}},
                "shape": {"type": "ply", "filename": str(path),
                          "face_normals": True,
                          "bsdf": {"type": "diffuse", "reflectance": {
                              "type": "rgb", "value": [1.0, 1.0, 1.0]}},
                          "emitter": {"type": "area", "radiance": {
                              "type": "rgb", "value": [0.20, 0.20, 0.20]},
                                      "sampling_weight": 0.0}},
                "sensor": {"type": "perspective",
                           "to_world": mi.ScalarTransform4f.look_at(
                               origin=[0, 0, 3.2], target=[0, 0, 0], up=[0, 1, 0]),
                           "fov": 38.3,
                           "film": {"type": "hdrfilm", "width": 128,
                                    "height": 128, "pixel_format": "rgb",
                                    "rfilter": {"type": "box"}},
                           "sampler": {"type": "stratified",
                                       "sample_count": sampler_count,
                                       "jitter": False}},
            })
            image = mi.render(scene, seed=123).numpy()[..., 0]
            interior = image[16:-16, 16:-16]
            rows.append({
                "integrator_sppp": sppp, "integrator_sppc": sppc,
                "sampler_count": sampler_count,
                "mean": float(interior.mean()), "stddev": float(interior.std()),
                "min": float(interior.min()), "max": float(interior.max()),
                "expected_mean": expected,
            })
    result = {"status": "smoke_complete", "rows": rows,
              "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))


if __name__ == "__main__":
    main()

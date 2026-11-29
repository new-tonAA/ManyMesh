#!/usr/bin/env python3
"""Post-hoc synthetic check of CPU and GPU sidedness semantics."""

import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_ply(path):
    with Path(path).open("w", encoding="ascii", newline="\n") as stream:
        stream.write("ply\nformat ascii 1.0\nelement vertex 4\n"
                     "property float x\nproperty float y\nproperty float z\n"
                     "element face 2\nproperty list uchar int vertex_indices\nend_header\n"
                     "-10 -10 0\n10 -10 0\n10 10 0\n-10 10 0\n"
                     "3 0 1 2\n3 0 2 3\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    import mitsuba as mi

    mi.set_variant("llvm_ad_rgb")
    light = np.asarray([0.36, 0.80, 0.48], dtype=np.float64)
    rows = []
    with tempfile.TemporaryDirectory(prefix="mm-sidedness-") as temp:
        mesh_path = Path(temp) / "plane.ply"
        write_ply(mesh_path)
        diffuse = {"type": "diffuse", "reflectance": {
            "type": "rgb", "value": [1, 1, 1]}}
        for view_side in ("front", "back"):
            origin_z = 3.2 if view_side == "front" else -3.2
            for bsdf_two_sided in (False, True):
                bsdf = ({"type": "twosided", "material": diffuse}
                        if bsdf_two_sided else diffuse)
                scene = mi.load_dict({
                    "type": "scene",
                    "integrator": {"type": "direct_projective", "sppp": 4,
                                   "sppc": 4, "sppi": 0},
                    "key_light": {"type": "directional",
                                  "direction": (-light).tolist(),
                                  "irradiance": {"type": "rgb", "value":
                                                 [float(0.75 * np.pi)] * 3}},
                    "shape": {"type": "ply", "filename": str(mesh_path),
                              "face_normals": True, "bsdf": bsdf,
                              "emitter": {"type": "area", "radiance": {
                                  "type": "rgb", "value": [0.20] * 3},
                                          "sampling_weight": 0.0}},
                    "sensor": {"type": "perspective",
                               "to_world": mi.ScalarTransform4f.look_at(
                                   origin=[0, 0, origin_z], target=[0, 0, 0],
                                   up=[0, 1, 0]),
                               "fov": 38.3,
                               "film": {"type": "hdrfilm", "width": 128,
                                        "height": 128, "pixel_format": "rgb",
                                        "rfilter": {"type": "box"}},
                               "sampler": {"type": "independent",
                                           "sample_count": 4}},
                })
                image = mi.render(scene, seed=20261127).numpy()[..., 0]
                interior = image[16:-16, 16:-16]
                rows.append({
                    "view_side": view_side,
                    "bsdf_two_sided": bsdf_two_sided,
                    "mean": float(interior.mean()),
                    "stddev": float(interior.std()),
                    "min": float(interior.min()),
                    "max": float(interior.max()),
                    "gpu_expected": float(0.20 + 0.75 * light[2]),
                })
    result = {"status": "synthetic_sidedness_complete",
              "protocol_sha256": digest(args.protocol),
              "script_sha256": digest(Path(__file__)),
              "mitsuba_version": __import__("importlib.metadata", fromlist=["version"]).version("mitsuba"),
              "rows": rows,
              "limits": ["synthetic scene only", "post-hoc diagnostic",
                         "not a parity or gradient validation"]}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "rows": rows,
                      "out": str(args.out)}))


if __name__ == "__main__":
    main()

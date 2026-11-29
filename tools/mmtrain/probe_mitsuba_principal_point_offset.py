#!/usr/bin/env python3
"""Calibrate Mitsuba principal-point offsets against synthetic hard edges."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    import mitsuba as mi

    mi.set_variant("llvm_ad_rgb")
    size = 64
    offsets = [-0.1, -0.02, -0.01, 0.0, 0.01, 0.02, 0.1]
    rows = []
    for axis in ("x", "y"):
        for offset in offsets:
            if axis == "x":
                transform = (mi.ScalarTransform4f().translate([-2.0, 0.0, 2.0]) @
                             mi.ScalarTransform4f().scale([2.0, 100.0, 1.0]))
                pp = {"principal_point_offset_x": offset}
            else:
                transform = (mi.ScalarTransform4f().translate([0.0, -2.0, 2.0]) @
                             mi.ScalarTransform4f().scale([100.0, 2.0, 1.0]))
                pp = {"principal_point_offset_y": offset}
            scene = mi.load_dict({
                "type": "scene",
                "integrator": {"type": "path", "max_depth": 1},
                "emitter": {"type": "constant", "radiance": {
                    "type": "rgb", "value": [1.0, 1.0, 1.0]}},
                "shape": {"type": "rectangle", "to_world": transform,
                          "bsdf": {"type": "twosided", "nested": {
                              "type": "diffuse", "reflectance": {
                                  "type": "rgb", "value": [0.0, 0.0, 0.0]}}}},
                "sensor": {"type": "perspective", "fov_axis": "x", "fov": 90.0,
                           **pp,
                           "film": {"type": "hdrfilm", "width": size,
                                    "height": size, "pixel_format": "rgb",
                                    "rfilter": {"type": "box"}},
                           "sampler": {"type": "stratified", "sample_count": 1,
                                       "jitter": False}},
            })
            image = np.asarray(mi.render(scene, seed=17).numpy()[..., 0], dtype=np.float64)
            profile = image[size // 2] if axis == "x" else image[:, size // 2]
            transitions = np.flatnonzero(np.abs(np.diff(profile)) > 0.5)
            rows.append({"axis": axis, "principal_point_offset": offset,
                         "central_axis_transition_pixels": transitions.tolist(),
                         "central_profile_pixels_28_to_36": profile[28:37].tolist(),
                         "image_sha256": hashlib.sha256(image.astype("<f4").tobytes()).hexdigest()})

    result = {
        "status": "calibration_complete",
        "mitsuba_version": __import__("importlib.metadata", fromlist=["version"]).version("mitsuba"),
        "variant": "llvm_ad_rgb", "resolution": [size, size],
        "fov_degrees": 90.0, "sampler": "stratified, 1 spp, jitter=false",
        "tested_offsets": offsets, "rows": rows,
        "interpretation": "Use measured edge displacement to derive parameter units and sign; do not assume the parameter is in pixels.",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "rows": rows,
                      "out": str(args.out)}))


if __name__ == "__main__":
    main()

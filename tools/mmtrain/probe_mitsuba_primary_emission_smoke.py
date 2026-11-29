#!/usr/bin/env python3
"""Check primary-ray visibility for constant and vertex-colored area emission."""

import importlib.metadata
import json
from pathlib import Path
import tempfile

import mitsuba as mi
import numpy as np


def write_triangle(path):
    path = Path(path)
    with path.open("w", encoding="ascii", newline="\n") as stream:
        stream.write(
            "ply\nformat ascii 1.0\nelement vertex 3\n"
            "property float x\nproperty float y\nproperty float z\n"
            "property float red\nproperty float green\n"
            "property float blue\nelement face 1\n"
            "property list uchar int vertex_indices\nend_header\n"
            "-1 -1 0 0.56 0.56 0.56\n"
            "1 -1 0 0.56 0.56 0.56\n"
            "0 1 0 0.56 0.56 0.56\n3 0 1 2\n"
        )


def sensor():
    return {
        "type": "perspective",
        "to_world": mi.ScalarTransform4f().look_at(
            origin=[0, 0, 3], target=[0, 0, 0], up=[0, 1, 0]),
        "fov": 35,
        "film": {"type": "hdrfilm", "width": 64, "height": 64,
                 "pixel_format": "rgb", "rfilter": {"type": "box"}},
        "sampler": {"type": "independent", "sample_count": 16},
    }


def render(emitter):
    scene = mi.load_dict({
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 1},
        "shape": {"type": "ply", "filename": emitter["filename"],
                  "face_normals": True,
                  "emitter": emitter["emitter"]},
    })
    image = np.asarray(mi.render(scene, sensor=mi.load_dict(sensor()), spp=16))
    gray = image.mean(axis=2)
    return {"min": float(gray.min()), "max": float(gray.max()),
            "mean": float(gray.mean()), "center": float(gray[32, 32]),
            "nonzero_fraction": float(np.count_nonzero(gray) / gray.size),
            "finite": bool(np.all(np.isfinite(gray)))}, image


def render_attribute_as_bsdf(mesh):
    scene = mi.load_dict({
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 2},
        "emitter": {"type": "constant", "radiance": {
            "type": "rgb", "value": 1.0}},
        "shape": {"type": "ply", "filename": str(mesh),
                  "face_normals": True,
                  "bsdf": {"type": "diffuse", "reflectance": {
                      "type": "mesh_attribute", "name": "vertex_color"}}},
    })
    image = np.asarray(mi.render(scene, sensor=mi.load_dict(sensor()), spp=256))
    gray = image.mean(axis=2)
    params = mi.traverse(scene)
    attr_keys = [key for key in params.keys() if "vertex_color" in key]
    return ({"min": float(gray.min()), "max": float(gray.max()),
             "mean": float(gray.mean()), "center": float(gray[32, 32]),
             "nonzero_fraction": float(np.count_nonzero(gray) / gray.size),
             "finite": bool(np.all(np.isfinite(gray))),
             "loaded_attribute_keys": attr_keys}, image)


def main():
    mi.set_variant("llvm_ad_rgb")
    with tempfile.TemporaryDirectory(prefix="mm-primary-emitter-smoke-") as temp:
        mesh = Path(temp) / "triangle.ply"
        write_triangle(mesh)
        constant, _ = render({"filename": str(mesh), "emitter": {
            "type": "area", "radiance": {"type": "rgb", "value": 0.56},
            "sampling_weight": 1.0}})
        attribute, _ = render({"filename": str(mesh), "emitter": {
            "type": "area", "radiance": {"type": "mesh_attribute",
                                            "name": "vertex_color"},
            "sampling_weight": 1.0}})
        bsdf_attribute, _ = render_attribute_as_bsdf(mesh)
    receipt = {
        "status": "smoke_complete",
        "backend": "Mitsuba llvm_ad_rgb path integrator, max_depth=1",
        "mitsuba_version": importlib.metadata.version("mitsuba"),
        "expected_face_value": 0.56,
        "constant_emitter": constant,
        "vertex_attribute_emitter": attribute,
        "vertex_attribute_diffuse_bsdf": bsdf_attribute,
        "decision": ("constant_emission_and_bsdf_attribute_pass_emitter_texture_failed"
                     if constant["center"] > 0.5 and
                     bsdf_attribute["center"] > 0.4 and
                     attribute["center"] < 1e-6 else
                     "primary_emission_smoke_pass" if
                     constant["center"] > 0.5 and attribute["center"] > 0.5 and
                     bsdf_attribute["center"] > 0.4 else
                     "primary_emission_smoke_failed"),
        "limits": ["synthetic one-triangle diagnostic", "not renderer parity",
                   "not geometry quality or optimization evidence"],
    }
    out = Path(__file__).with_name("MITSUBA_PRIMARY_EMISSION_SMOKE_20261127.json")
    out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"decision": receipt["decision"],
                      "constant_center": constant["center"],
                      "attribute_center": attribute["center"],
                      "bsdf_attribute_center": bsdf_attribute["center"],
                      "constant_nonzero": constant["nonzero_fraction"],
                      "attribute_nonzero": attribute["nonzero_fraction"]}))


if __name__ == "__main__":
    main()

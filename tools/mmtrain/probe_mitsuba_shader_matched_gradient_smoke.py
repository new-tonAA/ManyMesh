#!/usr/bin/env python3
"""Compare projective-integrator AD with same-renderer finite differences."""

import importlib.metadata
import json
from pathlib import Path
import tempfile

import drjit as dr
import mitsuba as mi
import numpy as np


BASE_VERTICES = np.asarray(((-1.0, -0.8, 0.0), (1.0, -0.8, 0.0),
                            (0.0, 1.0, 0.0)), dtype=np.float32)
FACES = np.asarray(((0, 1, 2),), dtype=np.int32)
LIGHT = np.asarray((0.36, 0.80, 0.48), dtype=np.float32)
DIRECTION = np.asarray(((-0.2, 0.1, 0.0), (0.3, -0.1, 0.0),
                         (-0.1, -0.2, 0.0)), dtype=np.float32)
EPSILON = 0.002
TARGET_SHIFT = 0.02
SEEDS = (2711, 2712, 2713)


def write_mesh(path, vertices):
    triangle = vertices[FACES[0]]
    normal = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])
    normal /= np.linalg.norm(normal)
    face_value = 0.20 + 0.75 * max(float(np.dot(normal, LIGHT)), 0.0)
    with Path(path).open("w", encoding="ascii", newline="\n") as stream:
        stream.write(
            "ply\nformat ascii 1.0\nelement vertex 3\n"
            "property float x\nproperty float y\nproperty float z\n"
            "property float red\nproperty float green\nproperty float blue\n"
            "element face 1\nproperty list uchar int vertex_indices\nend_header\n"
        )
        rgb = np.full((3, 3), face_value, dtype=np.float32)
        np.savetxt(stream, np.column_stack((vertices, rgb)), fmt="%.9g")
        np.savetxt(stream, np.column_stack((np.full(1, 3), FACES)), fmt="%d")


def make_sensor():
    return mi.load_dict({
        "type": "perspective",
        "to_world": mi.ScalarTransform4f().look_at(
            origin=[0, 0, 3], target=[0, 0, 0], up=[0, 1, 0]),
        "fov": 35,
        "film": {"type": "hdrfilm", "width": 64, "height": 64,
                 "pixel_format": "rgb", "sample_border": True,
                 "rfilter": {"type": "box"}},
        "sampler": {"type": "independent", "sample_count": 4},
    })


def load_scene(mesh_path):
    return mi.load_dict({
        "type": "scene",
        "integrator": {"type": "direct_projective", "sppp": 4,
                       "sppc": 4, "sppi": 0},
        "shape": {"type": "ply", "filename": str(mesh_path),
                  "face_normals": True,
                  "emitter": {"type": "area",
                              "radiance": {"type": "mesh_attribute",
                                           "name": "vertex_color"},
                              "sampling_weight": 1.0}},
    })


def render(mesh_path, seed):
    scene = load_scene(mesh_path)
    image = mi.render(scene, sensor=make_sensor(), seed=seed).numpy()
    return image.astype(np.float32)


def differentiable_face_colors(position_parameter):
    points = mi.Point3f(position_parameter[0::3], position_parameter[1::3],
                        position_parameter[2::3])
    p0 = dr.gather(mi.Point3f, points, mi.UInt(FACES[:, 0]))
    p1 = dr.gather(mi.Point3f, points, mi.UInt(FACES[:, 1]))
    p2 = dr.gather(mi.Point3f, points, mi.UInt(FACES[:, 2]))
    normal = dr.normalize(dr.cross(p1 - p0, p2 - p0))
    light = mi.Vector3f(*(float(component) for component in LIGHT))
    value = 0.20 + 0.75 * dr.maximum(dr.dot(normal, light), 0.0)
    return dr.repeat(value, 9)


def main():
    mi.set_variant("llvm_ad_rgb")
    rows = []
    with tempfile.TemporaryDirectory(prefix="mm-gradient-smoke-") as temp:
        temp = Path(temp)
        target_vertices = BASE_VERTICES + TARGET_SHIFT * DIRECTION
        target_path = temp / "target.ply"
        write_mesh(target_path, target_vertices)

        for seed in SEEDS:
            base_path = temp / f"base-{seed}.ply"
            write_mesh(base_path, BASE_VERTICES)
            scene = load_scene(base_path)
            params = mi.traverse(scene)
            params.keep(["shape.vertex_positions", "shape.vertex_color"])
            positions = mi.Float(BASE_VERTICES.ravel())
            dr.enable_grad(positions)
            params["shape.vertex_positions"] = positions
            params["shape.vertex_color"] = differentiable_face_colors(positions)
            params.update()
            reference = mi.TensorXf(render(target_path, seed))
            image = mi.render(scene, params=params, sensor=make_sensor(),
                              seed=seed)
            loss = dr.mean(dr.square(image - reference))
            dr.backward(loss)
            grad = np.asarray(dr.grad(positions).numpy()).reshape(3, 3)
            autodiff = float(np.sum(grad * DIRECTION))

            plus = BASE_VERTICES + EPSILON * DIRECTION
            minus = BASE_VERTICES - EPSILON * DIRECTION
            plus_path, minus_path = temp / f"plus-{seed}.ply", temp / f"minus-{seed}.ply"
            write_mesh(plus_path, plus)
            write_mesh(minus_path, minus)
            plus_image, minus_image = render(plus_path, seed), render(minus_path, seed)
            plus_loss = float(np.mean((plus_image - reference.numpy()) ** 2))
            minus_loss = float(np.mean((minus_image - reference.numpy()) ** 2))
            finite_difference = (plus_loss - minus_loss) / (2 * EPSILON)
            rows.append({"seed": seed, "autodiff_directional_derivative": autodiff,
                         "central_difference_directional_derivative": finite_difference,
                         "autodiff_sign": int(np.sign(autodiff)),
                         "finite_difference_sign": int(np.sign(finite_difference)),
                         "sign_agrees": bool(np.sign(autodiff) == np.sign(finite_difference)),
                         "base_loss": float(np.asarray(loss.numpy()).item()),
                         "plus_loss": plus_loss,
                         "minus_loss": minus_loss})

    all_finite = all(np.isfinite(row["autodiff_directional_derivative"]) and
                     np.isfinite(row["central_difference_directional_derivative"])
                     for row in rows)
    result = {
        "status": "smoke_complete",
        "decision": ("projective_emission_gradient_smoke_pass" if
                     all_finite and all(row["sign_agrees"] for row in rows) else
                     "projective_emission_gradient_smoke_failed"),
        "backend": "Mitsuba llvm_ad_rgb direct_projective, 64x64 synthetic triangle",
        "mitsuba_version": importlib.metadata.version("mitsuba"),
        "drjit_version": importlib.metadata.version("drjit"),
        "epsilon": EPSILON, "target_direction_scale": TARGET_SHIFT,
        "direction": DIRECTION.tolist(),
        "shading": {"ambient": 0.20, "diffuse_scale": 0.75,
                    "light_direction": LIGHT.tolist(), "flat_face_normals": True},
        "seed_count": len(SEEDS), "sign_agreement_count": sum(r["sign_agrees"] for r in rows),
        "per_seed": rows,
        "limits": ["one synthetic triangle", "same-renderer derivative smoke only",
                   "not D3D12 gradient fidelity", "not geometry-quality evidence"],
    }
    out = Path(__file__).with_name("MITSUBA_SHADER_MATCHED_GRADIENT_SMOKE_20261127.json")
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"decision": result["decision"],
                      "sign_agreement": result["sign_agreement_count"],
                      "seeds": len(rows),
                      "autodiff": [r["autodiff_directional_derivative"] for r in rows],
                      "finite_difference": [r["central_difference_directional_derivative"] for r in rows]}))


if __name__ == "__main__":
    main()

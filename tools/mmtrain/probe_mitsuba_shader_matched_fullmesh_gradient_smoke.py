#!/usr/bin/env python3
"""Check Dr.Jit gradients on the pinned 2,286-face triangle mesh."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from probe_cpu_msaa_surrogate_fidelity import (FACE_FLOOR, HIGH_SIZE, LIGHT,
    SIZE, digest, face_ratio, load_inputs)

SEED = 20261128
VIEW_INDEX = 0
STEP_CAP = 0.001
NORMAL_FLOOR = FACE_FLOOR


def write_colored_triangle_soup(path, positions, faces):
    triangles = positions[faces].astype(np.float64)
    normals = np.cross(triangles[:, 1] - triangles[:, 0],
                       triangles[:, 2] - triangles[:, 0])
    norms = np.linalg.norm(normals, axis=1, keepdims=True)
    if np.any(norms <= 0):
        raise ValueError("Degenerate face in colored mesh")
    normals /= norms
    value = 0.20 + 0.75 * np.maximum(normals @ LIGHT, 0.0)
    corners = triangles.reshape(-1, 3)
    rgb = np.repeat(value, 3).reshape(-1, 1)
    colors = np.repeat(rgb, 3, axis=1)
    soup_faces = np.arange(len(corners), dtype=np.int32).reshape(-1, 3)
    with Path(path).open("w", encoding="ascii", newline="\n") as stream:
        stream.write(f"ply\nformat ascii 1.0\nelement vertex {len(corners)}\n"
                     "property float x\nproperty float y\nproperty float z\n"
                     "property float red\nproperty float green\nproperty float blue\n"
                     f"element face {len(soup_faces)}\n"
                     "property list uchar int vertex_indices\nend_header\n")
        np.savetxt(stream, np.column_stack((corners, colors)), fmt="%.9g")
        np.savetxt(stream, soup_faces, fmt="3 %d %d %d")


def sensor(mi, basis, width, height, offset_x, offset_y):
    basis = np.asarray(basis, dtype=np.float64)
    scale = np.linalg.norm(basis[:, 0])
    distance = 3.2
    transform = mi.ScalarTransform4f().look_at(
        origin=(-distance * basis[:, 2] / scale**2).tolist(),
        target=[0., 0., 0.], up=(-basis[:, 1] / scale).tolist())
    return mi.load_dict({
        "type": "perspective", "to_world": transform, "fov_axis": "x",
        "fov": float(np.degrees(2 * np.arctan(1 / (0.9 * distance)))),
        "near_clip": 0.05, "far_clip": 25.0,
        "principal_point_offset_x": float(offset_x),
        "principal_point_offset_y": float(offset_y),
        "film": {"type": "hdrfilm", "width": width, "height": height,
                 "pixel_format": "rgb", "sample_border": True,
                 "rfilter": {"type": "box"}},
        "sampler": {"type": "independent", "sample_count": 1},
    })


def scene(mi, path, integrator):
    return mi.load_dict({
        "type": "scene",
        "integrator": integrator,
        "shape": {"type": "ply", "filename": str(path),
                  "face_normals": True,
                  "emitter": {"type": "area",
                              "radiance": {"type": "mesh_attribute",
                                           "name": "vertex_color"},
                              "sampling_weight": 1.0}},
    })


def source_capture(mi, path, positions, faces, basis, offsets, work):
    mesh_path = work / "source.ply"
    write_colored_triangle_soup(mesh_path, positions, faces)
    source_scene = scene(mi, mesh_path, {"type": "path", "max_depth": 1})
    high = np.zeros((HIGH_SIZE, HIGH_SIZE, 3), dtype=np.float64)
    for sample in range(4):
        sx, sy = offsets[("x", sample)], offsets[("y", sample)]
        camera = sensor(mi, basis, HIGH_SIZE, HIGH_SIZE,
                        (sx - 0.5) / HIGH_SIZE, (sy - 0.5) / HIGH_SIZE)
        high += mi.render(source_scene, sensor=camera,
                          seed=SEED + sample).numpy() / 4.0
    return high.reshape(SIZE, 2, SIZE, 2, 3).mean(axis=(1, 3)).astype(np.float32)


def make_cpu_ad_params(mi, dr, scene_obj, positions, faces):
    params = mi.traverse(scene_obj)
    params.keep(["shape.vertex_positions", "shape.vertex_color"])
    parameter = mi.Float(positions.astype(np.float32).ravel())
    dr.enable_grad(parameter)
    points = mi.Point3f(parameter[0::3], parameter[1::3], parameter[2::3])
    p0 = dr.gather(mi.Point3f, points,
                   mi.UInt(np.ascontiguousarray(faces[:, 0], dtype=np.uint32)))
    p1 = dr.gather(mi.Point3f, points,
                   mi.UInt(np.ascontiguousarray(faces[:, 1], dtype=np.uint32)))
    p2 = dr.gather(mi.Point3f, points,
                   mi.UInt(np.ascontiguousarray(faces[:, 2], dtype=np.uint32)))
    normals = dr.normalize(dr.cross(p1 - p0, p2 - p0))
    light = mi.Vector3f(*(float(component) for component in LIGHT))
    values = 0.20 + 0.75 * dr.maximum(dr.dot(normals, light), 0.0)
    colors = dr.repeat(values, 9)
    position_indices = (faces.reshape(-1, 1) * 3 +
                        np.arange(3, dtype=np.int32)).reshape(-1)
    triangle_positions = dr.gather(mi.Float, parameter,
                                   mi.UInt(position_indices.astype(np.uint32)))
    params["shape.vertex_positions"] = triangle_positions
    params["shape.vertex_color"] = colors
    params.update()
    return params, parameter


def evaluate_loss(mi, path, positions, faces, basis, offsets, reference, work):
    mesh_path = work / "candidate.ply"
    write_colored_triangle_soup(mesh_path, positions, faces)
    render_scene = scene(mi, mesh_path, {"type": "direct_projective",
                                        "sppp": 1, "sppc": 1, "sppi": 0})
    total = 0.0
    for sample in range(4):
        sx, sy = offsets[("x", sample)], offsets[("y", sample)]
        camera = sensor(mi, basis, SIZE, SIZE,
                        (sx - 0.5) / SIZE, (sy - 0.5) / SIZE)
        image = mi.render(render_scene, sensor=camera,
                          seed=SEED + sample).numpy()
        total += float(np.mean((image - reference) ** 2)) / 4.0
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--pattern-receipt", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    import drjit as dr
    import mitsuba as mi
    mi.set_variant("llvm_ad_rgb")
    common = load_inputs(args.source, args.geometry, args.prior_receipt)
    positions, faces, source_positions, source_faces, bases, source_path, geometry_path, prior_path = common
    pattern = json.loads(args.pattern_receipt.read_text(encoding="utf-8"))
    if pattern.get("status") != "sample_positions_measured":
        raise ValueError("Measured D3D12 sample positions are required")
    offsets = {(row["axis"], row["sample_index"]): row["subpixel_coordinate_px"]
               for row in pattern["rows"]}

    rng = np.random.default_rng(SEED)
    direction = (rng.integers(0, 2, size=positions.shape, dtype=np.int8) *
                 2 - 1).astype(np.float32)
    direction /= np.linalg.norm(direction, axis=1).max()
    low, high = 0.0, STEP_CAP
    for _ in range(40):
        midpoint = (low + high) * 0.5
        if min(face_ratio(positions, positions + midpoint * direction, faces),
               face_ratio(positions, positions - midpoint * direction, faces)) >= NORMAL_FLOOR:
            low = midpoint
        else:
            high = midpoint
    epsilon = low
    min_ratio = min(face_ratio(positions, positions + epsilon * direction, faces),
                    face_ratio(positions, positions - epsilon * direction, faces))
    eligible = epsilon >= 1e-5 and min_ratio >= NORMAL_FLOOR

    view_row = json.loads(args.prior_receipt.read_text(encoding="utf-8"))["cuts"]
    view_row = next(row for row in view_row if row["face_count"] == len(faces))
    basis = np.asarray(view_row["means_and_per_view"]["views"][VIEW_INDEX]["basis"],
                       dtype=np.float64)
    with tempfile.TemporaryDirectory(prefix="mm-fullmesh-gradient-smoke-") as temp:
        work = Path(temp)
        reference = source_capture(mi, source_path, source_positions, source_faces,
                                   basis, offsets, work)
        plus_loss = evaluate_loss(mi, Path("candidate.ply"),
                                  positions + epsilon * direction, faces,
                                  basis, offsets, reference, work)
        minus_loss = evaluate_loss(mi, Path("candidate.ply"),
                                   positions - epsilon * direction, faces,
                                   basis, offsets, reference, work)

        base_path = work / "candidate.ply"
        write_colored_triangle_soup(base_path, positions, faces)
        ad_scene = scene(mi, base_path, {"type": "direct_projective",
                                        "sppp": 1, "sppc": 1, "sppi": 0})
        params, parameter = make_cpu_ad_params(mi, dr, ad_scene, positions, faces)
        loss_terms = []
        for sample in range(4):
            sx, sy = offsets[("x", sample)], offsets[("y", sample)]
            camera = sensor(mi, basis, SIZE, SIZE,
                            (sx - 0.5) / SIZE, (sy - 0.5) / SIZE)
            image = mi.render(ad_scene, params=params, sensor=camera,
                              seed=SEED + sample)
            loss = dr.mean(dr.square(image - mi.TensorXf(reference))) / 4.0
            loss_terms.append(loss)
        aggregate_loss = loss_terms[0] + loss_terms[1] + loss_terms[2] + loss_terms[3]
        dr.backward(aggregate_loss)
        total_loss = float(np.asarray(aggregate_loss.numpy()).item())
        gradient = np.asarray(dr.grad(parameter).numpy()).reshape(-1, 3)
        autodiff = float(np.sum(gradient * direction))

    finite_difference = (plus_loss - minus_loss) / (2.0 * epsilon)
    sign_agrees = bool(np.sign(autodiff) == np.sign(finite_difference))
    finite = bool(np.isfinite(autodiff) and np.isfinite(finite_difference))
    passed = bool(eligible and finite and autodiff != 0 and
                  finite_difference != 0 and sign_agrees)
    result = {
        "status": "smoke_complete",
        "decision": "fullmesh_gradient_plumbing_smoke_pass" if passed else
                    "fullmesh_gradient_plumbing_smoke_failed",
        "source_sha256": digest(source_path), "geometry_sha256": digest(geometry_path),
        "prior_receipt_sha256": digest(prior_path),
        "pattern_receipt_sha256": digest(args.pattern_receipt),
        "protocol_sha256": digest(args.protocol),
        "runner_sha256": digest(Path(__file__)),
        "direction_sha256": hashlib.sha256(direction.astype("<f4").tobytes()).hexdigest(),
        "direction_seed": SEED, "direction_index": 0, "view_index": VIEW_INDEX,
        "face_count": int(len(faces)), "vertex_count": int(len(positions)),
        "step_cap": STEP_CAP, "epsilon": float(epsilon),
        "minimum_signed_normal_ratio": float(min_ratio),
        "normal_floor": NORMAL_FLOOR, "geometry_eligible": bool(eligible),
        "autodiff_directional_derivative": autodiff,
        "centered_finite_difference": finite_difference,
        "autodiff_sign": int(np.sign(autodiff)),
        "finite_difference_sign": int(np.sign(finite_difference)),
        "sign_agrees": sign_agrees, "finite": finite,
        "base_loss": total_loss, "plus_loss": plus_loss,
        "minus_loss": minus_loss,
        "backend": "Mitsuba llvm_ad_rgb direct_projective primary-ray emission",
        "versions": {key: __import__("importlib.metadata", fromlist=["version"]).version(key)
                     for key in ("mitsuba", "drjit", "numpy")},
        "limits": ["one reused asset and view", "one feasible direction",
                   "same CPU renderer finite difference only",
                   "not D3D12 gradient fidelity or quality evidence"],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"decision": result["decision"], "epsilon": epsilon,
                      "normal_ratio": min_ratio, "autodiff": autodiff,
                      "finite_difference": finite_difference,
                      "sign_agrees": sign_agrees}))


if __name__ == "__main__":
    main()

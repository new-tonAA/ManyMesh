#!/usr/bin/env python3
"""Run the existing CPU projective fitter on one fixed-topology PLY cut."""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import resource
import tempfile
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0, str(ROOT / "tools/mmgeo"))
sys.path.insert(0, str(ROOT / "tools/mmtrain"))

from bench_quality_curve_gpu import load_ply  # noqa: E402
from fit_projective_rgb_cpu import (  # noqa: E402
    MAX_DISPLACEMENT,
    ITERATIONS,
    SCORE_SPP,
    TRAIN_SPP,
    camera_sets,
    fit,
    score,
)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def write_renderer_ply(path, positions, faces):
    """Write the six float fields consumed by the GPU quality harness."""
    positions = np.asarray(positions, dtype=np.float32)
    faces = np.asarray(faces, dtype=np.uint32)
    normals = np.zeros_like(positions, dtype=np.float64)
    a, b, c = positions[faces].astype(np.float64).transpose(1, 0, 2)
    face_normals = np.cross(b - a, c - a)
    for corner in range(3):
        np.add.at(normals, faces[:, corner], face_normals)
    lengths = np.linalg.norm(normals, axis=1)
    valid = lengths > 1e-12
    normals[valid] /= lengths[valid, None]
    vertices = np.zeros((len(positions), 8), dtype="<f4")
    vertices[:, :3] = positions
    vertices[:, 3:6] = normals.astype(np.float32)
    records = np.empty(len(faces), dtype=np.dtype([
        ("count", "u1"), ("index", "<u4", (3,)),
        ("material", "<u4"), ("submesh", "<u4"),
    ]))
    records["count"] = 3
    records["index"] = faces
    records["material"] = 0
    records["submesh"] = 0
    header = ("ply\nformat binary_little_endian 1.0\n"
              f"element vertex {len(vertices)}\n"
              "property float x\nproperty float y\nproperty float z\n"
              "property float nx\nproperty float ny\nproperty float nz\n"
              "property float s\nproperty float t\n"
              f"element face {len(faces)}\n"
              "property list uchar int vertex_indices\n"
              "property uint material_id\nproperty uint submesh_id\n"
              "end_header\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header.encode("ascii") + vertices.tobytes() + records.tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-ply", type=Path, required=True)
    parser.add_argument("--initial-ply", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--asset", required=True)
    args = parser.parse_args()

    source_positions, source_faces = load_ply(args.source_ply)
    initial_positions, initial_faces = load_ply(args.initial_ply)
    if len(initial_faces) == 0:
        raise ValueError("initial mesh has no faces")
    if len(initial_faces) % 3:
        raise ValueError("initial indices are not triangular")

    # The cabinet source is not centered at the origin. Translate both meshes by the
    # source bounds center so the frozen fitter's look-at target covers the object.
    center = (source_positions[:, :3].min(axis=0) + source_positions[:, :3].max(axis=0)) * 0.5
    source = (source_positions[:, :3].astype(np.float64) - center, source_faces.reshape(-1, 3))
    initial = initial_positions[:, :3].astype(np.float64) - center
    faces = initial_faces.reshape(-1, 3)
    if len(faces) == 0:
        raise ValueError("initial mesh has no triangles")

    import drjit as dr
    import mitsuba as mi

    mi.set_variant("llvm_ad_rgb")
    dr.set_thread_count(2)
    training_views, heldout_views = camera_sets()
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="mm-fixed-lod-fit-") as temporary:
        fitted, history = fit(mi, dr, source, initial, faces, training_views, Path(temporary))
        fit_seconds = time.perf_counter() - started
        scored = score(mi, {
            "source": source,
            "meshoptimizer": (initial, faces),
            "fitted": (fitted, faces),
        }, heldout_views, args.output.parent / (args.output.stem + "-score"))

    base = scored["means"]["meshoptimizer"]
    candidate = scored["means"]["fitted"]
    delta = {
        "pooled_psnr_db": candidate["pooled_psnr_db"] - base["pooled_psnr_db"],
        "mean_ssim": candidate["mean_ssim"] - base["mean_ssim"],
        "mean_flip": candidate["mean_flip"] - base["mean_flip"],
    }
    accepted = sum(row["halvings"] is not None for row in history)
    fitted_ply = args.output.with_suffix(".fitted.ply")
    write_renderer_ply(fitted_ply, fitted + center, faces)
    result = {
        "asset": args.asset,
        "scope": "one development asset; fixed topology; CPU projective RGB feasibility probe",
        "source_ply": str(args.source_ply),
        "source_ply_sha256": sha256(args.source_ply),
        "initial_ply": str(args.initial_ply),
        "initial_ply_sha256": sha256(args.initial_ply),
        "fitted_ply": str(fitted_ply),
        "fitted_ply_sha256": sha256(fitted_ply),
        "source_faces": int(len(source_faces) // 3),
        "initial_faces": int(len(initial_faces) // 3),
        "fit_script_sha256": sha256(ROOT / "tools/mmtrain/fit_projective_rgb_cpu.py"),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "normalization_center": center.tolist(),
        "optimizer": {
            "iterations_max": ITERATIONS,
            "accepted_steps": accepted,
            "train_spp": TRAIN_SPP,
            "heldout_spp": SCORE_SPP,
            "max_displacement": MAX_DISPLACEMENT,
            "wall_seconds": fit_seconds,
            "history": history,
        },
        "means": scored["means"],
        "fitted_minus_meshoptimizer": delta,
        "gate": {
            "accepted_step": accepted > 0,
            "flip_improves": delta["mean_flip"] < 0,
            "psnr_within_0_1_db": delta["pooled_psnr_db"] >= -0.1,
            "ssim_within_0_001": delta["mean_ssim"] >= -0.001,
        },
        "views": scored["views"],
        "python": platform.python_version(),
        "platform": platform.platform(),
        "peak_rss_bytes": int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024),
        "limitations": [
            "one reused development asset; no held-out generalization",
            "CPU Mitsuba only; no CUDA, GPU, mobile, MSAA, or upscaler result",
            "fixed topology and positions only; no self-intersection audit",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "asset": args.asset,
        "faces": result["initial_faces"],
        "accepted_steps": accepted,
        "delta": delta,
        "wall_seconds": fit_seconds,
    }, separators=(",", ":")))


if __name__ == "__main__":
    main()

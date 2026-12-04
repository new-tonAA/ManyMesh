#!/usr/bin/env python3
"""Score a static sidecar against the original imported source mesh."""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys

import numpy as np


sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench_stream_rate_distortion_pilot import load_binary_xyz_ply  # noqa: E402
from bench_geometry_codecs import checked_mesh  # noqa: E402
from cluster_decoder_quality import render  # noqa: E402
from compare_qem_meshopt_validation_70pct import (  # noqa: E402
    image_metrics,
    meshopt_simplify_raw,
)
from make_refinement_pairs import view_basis  # noqa: E402


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def summarize(rows):
    keys = ("mse", "ssim", "flip", "coverage_mae", "silhouette_xor_fraction")
    mean = {key: float(np.mean([row[key] for row in rows])) for key in keys}
    mean["psnr_db"] = (-10.0 * float(np.log10(mean["mse"]))
                        if mean["mse"] > 0 else None)
    return {
        "mean": mean,
        "worst_psnr_db": min(row["psnr_db"] for row in rows
                              if row["psnr_db"] is not None),
        "worst_ssim": min(row["ssim"] for row in rows),
        "worst_flip": max(row["flip"] for row in rows),
        "worst_silhouette_xor_fraction": max(
            row["silhouette_xor_fraction"] for row in rows),
    }


def score_geometry(geometry, captured, bases, size, samples, flip_ppd):
    rows = []
    for basis, (reference, reference_coverage) in zip(bases, captured):
        image, coverage = render(*geometry, basis, size, samples)
        rows.append(image_metrics(reference, image, reference_coverage, coverage,
                                  flip_ppd))
    return {"summary": summarize(rows), "per_view": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--views", type=int, default=8)
    parser.add_argument("--size", type=int, default=192)
    parser.add_argument("--samples", type=int, default=2)
    parser.add_argument("--flip-ppd", type=float, default=67.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.views < 1 or args.size < 1 or args.samples < 1:
        parser.error("views, size, and samples must be positive")

    source = load_binary_xyz_ply(args.source)
    candidate = load_binary_xyz_ply(args.candidate)
    _source_mesh, source_boundary = checked_mesh(*source)
    _candidate_mesh, candidate_boundary = checked_mesh(*candidate)
    bases = [view_basis(view, args.views) for view in range(args.views)]
    captured = [render(*source, basis, args.size, args.samples) for basis in bases]
    sidecar_quality = score_geometry(candidate, captured, bases, args.size,
                                     args.samples, args.flip_ppd)
    meshopt_positions, meshopt_triangles, meshopt_info = meshopt_simplify_raw(
        source[0], source[1], len(candidate[1]), args.output.parent)
    _meshopt_mesh, meshopt_boundary = checked_mesh(
        meshopt_positions, meshopt_triangles)
    meshopt_quality = score_geometry(
        (meshopt_positions, meshopt_triangles), captured, bases, args.size,
        args.samples, args.flip_ppd)
    sidecar_mean = sidecar_quality["summary"]["mean"]
    meshopt_mean = meshopt_quality["summary"]["mean"]
    quality_delta = {
        "sidecar_minus_meshoptimizer_psnr_db": (
            sidecar_mean["psnr_db"] - meshopt_mean["psnr_db"]),
        "sidecar_minus_meshoptimizer_ssim": (
            sidecar_mean["ssim"] - meshopt_mean["ssim"]),
        "sidecar_minus_meshoptimizer_flip": (
            sidecar_mean["flip"] - meshopt_mean["flip"]),
        "sidecar_minus_meshoptimizer_silhouette_xor_fraction": (
            sidecar_mean["silhouette_xor_fraction"] -
            meshopt_mean["silhouette_xor_fraction"]),
    }
    report = {
        "status": "static_sidecar_source_quality",
        "protocol": {"views": args.views, "size": args.size,
                      "samples_per_pixel": args.samples,
                      "flip_ppd": args.flip_ppd,
                      "renderer": "cluster_decoder_quality CPU diagnostic"},
        "source": {"path": str(args.source), "sha256": sha256(args.source),
                   "vertices": int(len(source[0])), "faces": int(len(source[1]))},
        "candidate": {"path": str(args.candidate), "sha256": sha256(args.candidate),
                      "vertices": int(len(candidate[0])), "faces": int(len(candidate[1]))},
        "quality": sidecar_mean,
        "methods": {
            "sidecar": {"vertices": int(len(candidate[0])),
                         "faces": int(len(candidate[1])),
                         **sidecar_quality},
            "meshoptimizer": {"vertices": int(len(meshopt_positions)),
                              "faces": int(len(meshopt_triangles)),
                              "simplifier": meshopt_info,
                              **meshopt_quality},
        },
        "quality_delta": quality_delta,
        "topology": {
            "source_boundary_edges": len(source_boundary),
            "sidecar_boundary_edges": len(candidate_boundary),
            "meshoptimizer_boundary_edges": len(meshopt_boundary),
            "sidecar_boundary_matches_source": candidate_boundary == source_boundary,
            "meshoptimizer_boundary_matches_source": meshopt_boundary == source_boundary,
        },
        "environment": {"python": platform.python_version(),
                        "platform": platform.platform()},
        "limitations": [
            "CPU grayscale diagnostic, not Filament hardware or a phone measurement",
            "the sidecar does not provide progressive refinement",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8")
    print(json.dumps(report["quality"], indent=2))


if __name__ == "__main__":
    main()

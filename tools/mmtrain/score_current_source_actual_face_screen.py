#!/usr/bin/env python3
"""Rescore all frozen current-source cuts against controls at their realized face counts.

This is an eligibility correction to the 2026-12-15 development screen. It does
not change a ManyMesh cut, select assets by quality, or tune a simplifier.
"""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))

from bench_stream_rate_distortion_pilot import load_binary_xyz_ply
from cluster_decoder_quality import render
from compare_qem_meshopt_validation_70pct import meshopt_simplify_raw, qem_simplify
from make_refinement_pairs import view_basis
from preflight_appearance_meshes import boundary, same_boundary
from score_current_source_mmgeo_screen import topology_eligible
from score_polyhaven_14_asset_quality_prescreen import (
    aggregate, bootstrap_ci, image_metrics, load_obj,
)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def affine_source_to_reference(source, reference):
    if len(source) != len(reference):
        raise ValueError("source/reference vertex counts differ")
    design = np.column_stack((source, np.ones(len(source))))
    transform, _, _, _ = np.linalg.lstsq(design, reference, rcond=None)
    mapped = design @ transform
    residual = np.linalg.norm(mapped - reference, axis=1)
    radius = float(np.linalg.norm(np.ptp(reference, axis=0)))
    singular = np.linalg.svd(transform[:3, :], compute_uv=False)
    scale = float(np.mean(singular))
    spread = float(np.ptp(singular) / max(scale, 1e-30))
    if float(residual.max()) > 1e-6 * max(radius, 1e-30) or spread > 1e-6:
        raise ValueError("source/reference affine correspondence failed")
    return transform, float(residual.max()), spread


def score_with_flip(reference, candidate, ref_coverage, candidate_coverage):
    values = image_metrics(reference, candidate, ref_coverage, candidate_coverage)
    import flip_evaluator
    _, mean_flip, _ = flip_evaluator.evaluate(
        reference.astype(np.float32) / 255.0,
        candidate.astype(np.float32) / 255.0,
        "LDR", inputsRGB=True, applyMagma=False, parameters={"ppd": 67})
    values["flip"] = float(mean_flip)
    return values


def geometry_boundary_ok(vertices, faces, source_boundary):
    candidate_boundary = boundary(vertices, faces)
    return same_boundary(source_boundary, candidate_boundary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True,
                        help="frozen Poly Haven pool root")
    parser.add_argument("--screen", type=Path, required=True,
                        help="frozen 14-asset matched-input screen")
    parser.add_argument("--build-receipt", type=Path, required=True,
                        help="receipt for current-source mmgeo cuts")
    parser.add_argument("--current-cut-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True,
                        help="new output directory; must not already exist")
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"refusing to reuse output directory: {output}")
    screen = json.loads(args.screen.read_text(encoding="utf-8"))
    build = json.loads(args.build_receipt.read_text(encoding="utf-8"))
    rows = [r for r in screen["assets"] if r.get("status") == "matched_inputs_ready"]
    if len(rows) != 14:
        raise ValueError(f"expected all 14 frozen eligible inputs, found {len(rows)}")
    build_rows = {r["asset"]: r for r in build["assets"]}
    if set(build_rows) != {r["asset"] for r in rows}:
        raise ValueError("build receipt does not contain the same 14 frozen assets")

    output.mkdir(parents=True)
    report = {
        "status": "current_source_actual_face_quality_screen",
        "scope": "eligibility correction; all 14 pre-frozen assets; no quality-based exclusions",
        "protocol": {
            "reference": "the byte-pinned normalized full-source OBJ from the frozen screen",
            "candidate": "the current-source mmgeo 50% DAG cut at its realized face count",
            "controls": "fresh preserve-border QEM and meshoptimizer LockBorder at that exact count",
            "views": 12, "resolution": [256, 256], "box_samples_per_pixel": 4,
            "metrics": ["PSNR", "SSIM", "LDR-FLIP", "silhouette XOR", "coverage MAE"],
            "flip_pixels_per_degree": 67,
            "boundary_tolerance": "one-to-one oriented boundary-vertex map within one float32 ULP",
            "statistics": "paired per-asset differences; 10,000 asset-bootstrap draws, seed 20261213",
        },
        "inputs": {
            "screen_sha256": digest(args.screen),
            "build_receipt_sha256": digest(args.build_receipt),
            "scorer_sha256": digest(Path(__file__)),
            "meshopt_helper_sha256": digest(ROOT / "tools/mmtrain/meshopt_simplify.cjs"),
            "meshopt_module_sha256": digest(ROOT / "third_party/meshoptimizer/js/meshopt_simplifier.js"),
            "python": platform.python_version(),
            "fast_simplification": importlib.metadata.version("fast-simplification"),
            "numpy": np.__version__,
        },
        "assets": [],
    }

    for index, row in enumerate(rows, 1):
        slug = row["asset"]
        source_path = root / "assets" / slug / "geometry.obj"
        matched = root / "matched" / slug
        current_dir = args.current_cut_root / slug
        current_ply = current_dir / "selected_ratio_0.5.ply"
        log_path = current_dir / "stdout.log"
        record = {"asset": slug, "source_sha256": row["source_sha256"]}
        try:
            if digest(source_path) != row["source_sha256"]:
                raise ValueError("source hash differs from frozen screen")
            if digest(source_path) != build_rows[slug]["source_sha256"]:
                raise ValueError("source hash differs from current build receipt")
            if not current_ply.is_file() or not log_path.is_file():
                raise FileNotFoundError("current cut or build log is missing")
            legal, topology_line, boundary_line = topology_eligible(
                log_path.read_text(encoding="utf-8"))
            record.update({"topology_line": topology_line,
                           "boundary_line": boundary_line})
            if not legal:
                raise ValueError("current cut failed strict topology/boundary gate")

            source_positions, _ = load_obj(source_path)
            reference_path = matched / "controls/reference.obj"
            if digest(reference_path) != row["eligibility"]["obj_exports_sha256"]["reference.obj"]:
                raise ValueError("reference OBJ hash differs from frozen screen")
            reference_positions, reference_faces = load_obj(reference_path)
            transform, max_residual, scale_spread = affine_source_to_reference(
                source_positions, reference_positions)
            source_boundary = boundary(reference_positions, reference_faces)

            current_positions, current_faces = load_binary_xyz_ply(current_ply)
            current_positions = current_positions @ transform[:3, :] + transform[3, :]
            face_count = int(len(current_faces))
            record.update({"current_ply_sha256": digest(current_ply),
                           "faces": face_count,
                           "retention": face_count / len(reference_faces),
                           "source_reference_max_residual": max_residual,
                           "source_reference_relative_scale_spread": scale_spread})
            if not geometry_boundary_ok(current_positions, current_faces, source_boundary):
                raise ValueError("transformed current cut failed source boundary audit")

            try:
                qem = qem_simplify(reference_positions, reference_faces, face_count)
                qem_geometry = (qem.positions, qem.triangles)
                record["qem_faces"] = int(len(qem.triangles))
                if len(qem.triangles) != face_count or not geometry_boundary_ok(
                        *qem_geometry, source_boundary):
                    raise ValueError("QEM exact-face/topology/boundary control failed")
            except Exception as error:
                raise ValueError(f"QEM control ineligible: {type(error).__name__}: {error}") from error

            try:
                meshopt_vertices, meshopt_faces, meshopt_info = meshopt_simplify_raw(
                    reference_positions, reference_faces, face_count, output)
                meshopt_geometry = (meshopt_vertices, meshopt_faces)
                record["meshoptimizer_faces"] = int(len(meshopt_faces))
                record["meshoptimizer"] = meshopt_info
                if len(meshopt_faces) != face_count or not geometry_boundary_ok(
                        *meshopt_geometry, source_boundary):
                    raise ValueError("meshoptimizer exact-face/topology/boundary control failed")
            except Exception as error:
                raise ValueError(
                    f"meshoptimizer control ineligible: {type(error).__name__}: {error}") from error

            save_dir = output / slug
            save_dir.mkdir()
            for name, geometry in (("current", (current_positions, current_faces)),
                                   ("qem", qem_geometry),
                                   ("meshoptimizer", meshopt_geometry)):
                archive = save_dir / f"{name}.npz"
                np.savez_compressed(archive,
                                    positions=np.asarray(geometry[0], dtype=np.float64),
                                    faces=np.asarray(geometry[1], dtype=np.int64))
                record.setdefault("geometry_sha256", {})[name] = digest(archive)

            methods = {"current_source_mmgeo": (current_positions, current_faces),
                       "qem_preserve_border": qem_geometry,
                       "meshoptimizer_lock_border": meshopt_geometry}
            by_method = {name: [] for name in methods}
            for view in range(12):
                basis = view_basis(view, 12)
                ref_image, ref_coverage = render(
                    reference_positions, reference_faces, basis, 256, 2)
                Image.fromarray(ref_image).save(save_dir / f"reference-v{view:02}.png")
                for name, geometry in methods.items():
                    image, coverage = render(*geometry, basis, 256, 2)
                    row_metrics = image_metrics(ref_image, image, ref_coverage, coverage)
                    import flip_evaluator
                    _, mean_flip, _ = flip_evaluator.evaluate(
                        ref_image.astype(np.float32) / 255.0,
                        image.astype(np.float32) / 255.0,
                        "LDR", inputsRGB=True, applyMagma=False,
                        parameters={"ppd": 67})
                    row_metrics["flip"] = float(mean_flip)
                    by_method[name].append(row_metrics)
                    Image.fromarray(image).save(save_dir / f"{name}-v{view:02}.png")

            summaries = {name: aggregate(values) for name, values in by_method.items()}
            deltas = {}
            for control in ("qem_preserve_border", "meshoptimizer_lock_border"):
                deltas[control] = {
                    key: summaries["current_source_mmgeo"][key] - summaries[control][key]
                    for key in ("psnr_db", "ssim", "flip", "silhouette_xor_fraction", "coverage_mae")
                }
            record.update({"status": "scored", "methods": summaries,
                           "current_minus_control": deltas,
                           "per_view": by_method})
            print(f"{index}/14 {slug}: {face_count} faces scored", flush=True)
        except Exception as error:
            record["status"] = "ineligible_or_error"
            record["error"] = f"{type(error).__name__}: {error}"
            print(f"{index}/14 {slug}: {record['error']}", flush=True)
        report["assets"].append(record)
        (output / "report.partial.json").write_text(
            json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")

    eligible = [r for r in report["assets"] if r.get("status") == "scored"]
    report["summary"] = {}
    for control in ("qem_preserve_border", "meshoptimizer_lock_border"):
        report["summary"][control] = {}
        for metric in ("psnr_db", "ssim", "flip", "silhouette_xor_fraction", "coverage_mae"):
            values = [r["current_minus_control"][control][metric] for r in eligible]
            report["summary"][control][metric] = {
                "mean_delta": float(np.mean(values)) if values else None,
                "asset_bootstrap_95pct_ci": bootstrap_ci(values) if values else None,
                "assets_current_better": int(sum(
                    v > 0 if metric in ("psnr_db", "ssim") else v < 0 for v in values)),
            }
    report["eligible_assets"] = [r["asset"] for r in eligible]
    report["ineligible_assets"] = [r for r in report["assets"]
                                    if r.get("status") != "scored"]
    report["complete"] = len(report["assets"]) == 14
    (output / "report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"eligible": len(eligible),
                      "ineligible": report["ineligible_assets"],
                      "summary": report["summary"],
                      "report": str(output / "report.json")}, indent=2))


if __name__ == "__main__":
    main()

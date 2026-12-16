#!/usr/bin/env python3
"""Score a pinned wild-mesh simplification implementation on frozen assets."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import statistics
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))

from cluster_decoder_quality import render  # noqa: E402
from make_refinement_pairs import view_basis  # noqa: E402
from score_current_source_actual_face_screen import load_obj  # noqa: E402
from score_polyhaven_14_asset_quality_prescreen import image_metrics  # noqa: E402

RESOLUTIONS = (256, 512, 1024)
VIEWS = 12
SAMPLES = 2
METHODS = ("wild_mesh", "current_source_mmgeo", "qem_preserve_border",
           "meshoptimizer_lock_border")
CONTROLS = METHODS[1:]
METRICS = ("psnr_db", "ssim", "flip", "silhouette_xor_fraction", "coverage_mae")
WELD_TOLERANCE = 1e-9


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_geometry(path, expected_hash):
    if digest(path) != expected_hash:
        raise ValueError(f"geometry archive hash mismatch: {path}")
    with np.load(path, allow_pickle=False) as archive:
        return archive["positions"], archive["faces"]


def welded_position_ids(positions):
    inverse = 1.0 / WELD_TOLERANCE
    keys = np.rint(np.asarray(positions, dtype=np.float64) * inverse).astype(np.int64)
    unique_keys, ids = np.unique(keys, axis=0, return_inverse=True)
    return ids, unique_keys


def boundary_signature(positions, faces):
    ids, unique_keys = welded_position_ids(positions)
    incidence = {}
    for a, b, c in np.asarray(faces, dtype=np.int64):
        tri = (int(ids[a]), int(ids[b]), int(ids[c]))
        for x, y in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            edge = (min(x, y), max(x, y))
            incidence[edge] = incidence.get(edge, 0) + 1
    signature = set()
    for (a, b), count in incidence.items():
        if count == 1:
            pa = tuple(int(value) for value in unique_keys[a])
            pb = tuple(int(value) for value in unique_keys[b])
            signature.add(tuple(sorted((pa, pb))))
    return signature


def topology_audit(positions, faces, source_boundary):
    positions = np.asarray(positions, dtype=np.float64)
    faces = np.asarray(faces, dtype=np.int64)
    if positions.ndim != 2 or positions.shape[1] != 3 or not np.isfinite(positions).all():
        return {"eligible": False, "reason": "non-finite or malformed positions"}
    if faces.ndim != 2 or faces.shape[1] != 3 or len(faces) == 0:
        return {"eligible": False, "reason": "malformed or empty triangle list"}
    if faces.min() < 0 or faces.max() >= len(positions):
        return {"eligible": False, "reason": "index out of range"}
    ids, _ = welded_position_ids(positions)

    area2 = np.linalg.norm(np.cross(positions[faces[:, 1]] - positions[faces[:, 0]],
                                    positions[faces[:, 2]] - positions[faces[:, 0]]), axis=1)
    diagonal = float(np.linalg.norm(np.ptp(positions, axis=0)))
    degenerate = int(np.count_nonzero(area2 <= 1e-12 * max(diagonal * diagonal, 1e-30)))
    welded_faces = ids[faces]
    repeated = int(np.count_nonzero(
        (welded_faces[:, 0] == welded_faces[:, 1])
        | (welded_faces[:, 1] == welded_faces[:, 2])
        | (welded_faces[:, 2] == welded_faces[:, 0])))

    face_keys = np.sort(welded_faces, axis=1)
    duplicate_faces = int(len(face_keys) - len(np.unique(face_keys, axis=0)))
    incidence = {}
    for a, b, c in welded_faces:
        for x, y in ((int(a), int(b)), (int(b), int(c)), (int(c), int(a))):
            edge = (min(x, y), max(x, y))
            direction = 1 if x < y else -1
            count, orientation = incidence.get(edge, (0, 0))
            incidence[edge] = (count + 1, orientation + direction)
    nonmanifold = sum(count > 2 for count, _ in incidence.values())
    flipped_pairs = sum(count == 2 and orientation != 0
                        for count, orientation in incidence.values())
    boundary = boundary_signature(positions, faces)
    boundary_preserved = boundary == source_boundary
    eligible = (degenerate == 0 and repeated == 0 and duplicate_faces == 0
                and nonmanifold == 0 and flipped_pairs == 0 and boundary_preserved)
    return {
        "eligible": bool(eligible),
        "degenerate_faces": degenerate,
        "welded_degenerate_faces": repeated,
        "duplicate_faces": duplicate_faces,
        "nonmanifold_edges": int(nonmanifold),
        "inconsistently_oriented_edges": int(flipped_pairs),
        "boundary_edges": int(sum(count == 1 for count, _ in incidence.values())),
        "boundary_preserved": bool(boundary_preserved),
    }


def source_to_reference(source_positions, reference_positions):
    design = np.column_stack((source_positions, np.ones(len(source_positions))))
    transform, _, _, _ = np.linalg.lstsq(design, reference_positions, rcond=None)
    mapped = design @ transform
    residual = np.linalg.norm(mapped - reference_positions, axis=1)
    radius = float(np.linalg.norm(np.ptp(reference_positions, axis=0)))
    singular = np.linalg.svd(transform[:3, :], compute_uv=False)
    mean_scale = float(np.mean(singular))
    spread = float(np.ptp(singular) / max(mean_scale, 1e-30))
    max_residual = float(np.max(residual))
    if max_residual > 1e-6 * max(radius, 1e-30) or spread > 1e-6:
        raise ValueError("source-to-reference normalization map failed")
    return transform, max_residual, spread


def aggregate(rows):
    mse = float(np.mean([row["mse"] for row in rows]))
    return {
        "mse": mse,
        "psnr_db": None if mse == 0 else float(-10 * math.log10(mse)),
        "ssim": float(np.mean([row["ssim"] for row in rows])),
        "flip": float(np.mean([row["flip"] for row in rows])),
        "silhouette_xor_fraction": float(np.mean(
            [row["silhouette_xor_fraction"] for row in rows])),
        "coverage_mae": float(np.mean([row["coverage_mae"] for row in rows])),
    }


def bootstrap(values, seed=20261217, repeats=10000):
    values = np.asarray(values, dtype=np.float64)
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(values), size=(repeats, len(values)))
    return [float(value) for value in np.quantile(values[indices].mean(axis=1),
                                                   [0.025, 0.975])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-root", type=Path, required=True)
    parser.add_argument("--screen", type=Path, required=True)
    parser.add_argument("--geometry-report", type=Path, required=True)
    parser.add_argument("--baseline-root", type=Path, required=True,
                        help="directory containing one JSON output per asset")
    parser.add_argument("--baseline-receipt", type=Path, required=True)
    parser.add_argument("--baseline-repository", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite {args.output}")

    screen = json.loads(args.screen.read_text(encoding="utf-8"))
    geometry_report = json.loads(args.geometry_report.read_text(encoding="utf-8"))
    baseline_receipt = json.loads(args.baseline_receipt.read_text(encoding="utf-8"))
    if baseline_receipt.get("status") != "complete":
        raise ValueError("baseline batch is not complete")
    baseline_records = {row["asset"]: row for row in baseline_receipt["assets"]}
    if digest(args.screen) != geometry_report["inputs"]["screen_sha256"]:
        raise ValueError("screen hash mismatch")
    if len(geometry_report.get("eligible_assets", [])) != 14 or geometry_report.get("ineligible_assets"):
        raise ValueError("expected the independently verified 14-asset geometry report")
    screen_assets = {row["asset"]: row for row in screen["assets"]
                     if row.get("status") == "matched_inputs_ready"}
    geometry_assets = {row["asset"]: row for row in geometry_report["assets"]}
    if len(screen_assets) != 14 or set(screen_assets) != set(geometry_assets):
        raise ValueError("the frozen 14-asset identities do not match")

    import subprocess
    revision = subprocess.run(["git", "-C", str(args.baseline_repository),
                               "rev-parse", "HEAD"], check=True, text=True,
                              capture_output=True).stdout.strip()
    required_revision = "3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9"
    if revision != required_revision:
        raise ValueError(f"baseline revision {revision} != frozen {required_revision}")

    import flip_evaluator
    output_root = args.output.parent / f"{args.output.stem}-frames"
    output_root.mkdir(parents=True, exist_ok=False)
    report = {
        "status": "wild_mesh_baseline_development_screen",
        "method": "third-party TypeScript implementation of Liu et al. 2025",
        "baseline_revision": revision,
        "baseline_repository": str(args.baseline_repository),
        "baseline_license": "MIT",
        "baseline_receipt_sha256": digest(args.baseline_receipt),
        "baseline_typecheck_or_full_test_status": "see dated result report",
        "protocol_sha256": digest(args.protocol),
        "source_screen_sha256": digest(args.screen),
        "geometry_report_sha256": digest(args.geometry_report),
        "runner_sha256": digest(Path(__file__).with_name("run_wild_mesh_baseline.ts")),
        "batch_runner_sha256": digest(Path(__file__).with_name(
            "build_wild_mesh_baseline_batch.py")),
        "renderer_sha256": digest(ROOT / "tools/mmtrain/cluster_decoder_quality.py"),
        "scorer_sha256": digest(Path(__file__)),
        "resolutions": list(RESOLUTIONS),
        "views": VIEWS,
        "samples_per_pixel": SAMPLES * SAMPLES,
        "flip_ppd": {str(resolution): 67.0 * resolution / 256.0
                     for resolution in RESOLUTIONS},
        "asset_pool": "14 exposed Poly Haven assets; not held-out confirmation",
        "quality_domain": "flat-normal grayscale geometry only",
        "assets": [],
    }

    for asset_index, name in enumerate(sorted(screen_assets), 1):
        screen_row = screen_assets[name]
        geometry_row = geometry_assets[name]
        source_path = args.asset_root / "assets" / name / "geometry.obj"
        reference_path = args.asset_root / "matched" / name / "controls" / "reference.obj"
        baseline_path = args.baseline_root / f"{name}.json"
        if digest(source_path) != screen_row["source_sha256"]:
            raise ValueError(f"source hash mismatch: {name}")
        expected_reference = screen_row["eligibility"]["obj_exports_sha256"]["reference.obj"]
        if digest(reference_path) != expected_reference:
            raise ValueError(f"reference hash mismatch: {name}")

        source_positions, source_faces = load_obj(source_path)
        reference_positions, reference_faces = load_obj(reference_path)
        transform, map_residual, scale_spread = source_to_reference(
            source_positions, reference_positions)
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        if baseline["inputSha256"] != digest(source_path):
            raise ValueError(f"baseline input hash mismatch: {name}")
        baseline_record = baseline_records.get(name)
        if (baseline_record is None
                or baseline_record.get("returncode") != 0
                or baseline_record.get("output_sha256") != digest(baseline_path)):
            raise ValueError(f"baseline batch receipt mismatch: {name}")
        budget = int(geometry_row["faces"])
        candidate_positions = np.asarray(baseline["outputPositions"], dtype=np.float64)
        candidate_faces = np.asarray(baseline["outputFaces"], dtype=np.int64)
        raw_candidate_boundary = boundary_signature(source_positions, source_faces)
        audit = topology_audit(candidate_positions, candidate_faces,
                               raw_candidate_boundary)
        exact_budget = int(len(candidate_faces)) == budget
        diagnostic_only = not (exact_budget and audit["eligible"])
        normalized_positions = (candidate_positions @ transform[:3, :]
                                + transform[3, :])

        control_meshes = {}
        for method in ("current_source_mmgeo", "qem_preserve_border",
                       "meshoptimizer_lock_border"):
            archive_name = {"current_source_mmgeo": "current",
                            "qem_preserve_border": "qem",
                            "meshoptimizer_lock_border": "meshoptimizer"}[method]
            archive_path = args.geometry_report.parent / name / f"{archive_name}.npz"
            expected = geometry_row["geometry_sha256"][archive_name]
            control_meshes[method] = load_geometry(archive_path, expected)
            if len(control_meshes[method][1]) != budget:
                raise ValueError(f"control budget mismatch: {name}/{method}")

        methods = {"wild_mesh": (normalized_positions, candidate_faces),
                   **control_meshes}
        per_method = {method: [] for method in METHODS}
        for resolution in RESOLUTIONS:
            per_method_resolution = {method: [] for method in METHODS}
            for view in range(VIEWS):
                basis = view_basis(view, VIEWS)
                reference = render(reference_positions, reference_faces, basis,
                                   resolution, SAMPLES)
                ref_image, ref_coverage = reference
                for method, mesh in methods.items():
                    image, coverage = render(*mesh, basis, resolution, SAMPLES)
                    values = image_metrics(ref_image, image, ref_coverage, coverage)
                    ppd = 67.0 * resolution / 256.0
                    _, flip, _ = flip_evaluator.evaluate(
                        ref_image.astype(np.float32) / 255.0,
                        image.astype(np.float32) / 255.0,
                        "LDR", inputsRGB=True, applyMagma=False,
                        parameters={"ppd": ppd})
                    values["flip"] = float(flip)
                    per_method_resolution[method].append(values)
                    if resolution == 256:
                        Image.fromarray(image).save(
                            output_root / f"{name}-{method}-{resolution}-v{view:02}.png")
                if resolution == 256:
                    Image.fromarray(ref_image).save(
                        output_root / f"{name}-reference-{resolution}-v{view:02}.png")
            for method in METHODS:
                per_method[method].append({
                    "resolution": resolution,
                    "summary": aggregate(per_method_resolution[method]),
                    "per_view": per_method_resolution[method],
                })

        asset = {
            "asset": name,
            "source_sha256": digest(source_path),
            "reference_sha256": digest(reference_path),
            "baseline_output_sha256": digest(baseline_path),
            "target_faces": budget,
            "actual_faces": int(len(candidate_faces)),
            "exact_budget": exact_budget,
            "eligibility": audit,
            "diagnostic_only": diagnostic_only,
            "source_to_reference_max_residual": map_residual,
            "source_to_reference_scale_spread": scale_spread,
            "baseline_elapsed_ms": float(baseline["elapsedMs"]),
            "baseline_stats": baseline["stats"],
            "methods": per_method,
        }
        report["assets"].append(asset)
        state = "diagnostic-only" if diagnostic_only else "eligible"
        print(f"{asset_index}/14 {name}: {state}; faces={len(candidate_faces)}/{budget}; "
              f"boundary={audit.get('boundary_preserved')}; "
              f"nonmanifold={audit.get('nonmanifold_edges')}", flush=True)

    report["summary"] = {}
    for resolution_index, resolution in enumerate(RESOLUTIONS):
        report["summary"][str(resolution)] = {}
        for subset_name, subset in (
                ("all_diagnostic_assets", report["assets"]),
                ("strictly_eligible_assets", [asset for asset in report["assets"]
                                                if not asset["diagnostic_only"]])):
            report["summary"][str(resolution)][subset_name] = {}
            for control in CONTROLS:
                metric_rows = {}
                for metric in METRICS:
                    values = [asset["methods"]["wild_mesh"][resolution_index]["summary"][metric]
                              - asset["methods"][control][resolution_index]["summary"][metric]
                              for asset in subset]
                    metric_rows[metric] = {
                        "mean_asset_delta": float(np.mean(values)) if values else None,
                        "median_asset_delta": float(statistics.median(values)) if values else None,
                        "asset_bootstrap_95pct_ci": bootstrap(values) if values else None,
                        "wild_mesh_better_assets": int(sum(
                            value > 0 if metric in ("psnr_db", "ssim") else value < 0
                            for value in values)),
                        "n_assets": len(values),
                    }
                report["summary"][str(resolution)][subset_name][control] = metric_rows

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps({"report": str(args.output), "frames": str(output_root),
                      "eligible_assets": sum(not asset["diagnostic_only"]
                                             for asset in report["assets"]),
                      "summary": report["summary"]}, indent=2))


if __name__ == "__main__":
    main()

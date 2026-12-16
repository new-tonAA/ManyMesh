#!/usr/bin/env python3
"""Independently audit actual-face screen counts, geometry eligibility, and summaries."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess

import numpy as np

from preflight_appearance_meshes import boundary, load_obj, same_boundary
from score_polyhaven_14_asset_quality_prescreen import aggregate, bootstrap_ci


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def close(a, b, tol=1e-12):
    return abs(float(a) - float(b)) <= tol * max(1.0, abs(float(a)), abs(float(b)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--screen", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    report = json.loads(args.report.read_text(encoding="utf-8"))
    screen = json.loads(args.screen.read_text(encoding="utf-8"))
    expected = {r["asset"]: r for r in screen["assets"]
                if r.get("status") == "matched_inputs_ready"}
    rows = report.get("assets", [])
    if not report.get("complete") or len(rows) != 14 or len(expected) != 14:
        raise ValueError("report/screen is not the complete frozen 14-asset set")
    if {r["asset"] for r in rows} != set(expected):
        raise ValueError("report assets differ from the frozen screen")
    if any(r.get("status") != "scored" for r in rows):
        raise ValueError("an asset was excluded or failed scoring")

    current_by_control = {"qem_preserve_border": [],
                          "meshoptimizer_lock_border": []}
    for row in rows:
        slug = row["asset"]
        frozen = expected[slug]
        source = root / "assets" / slug / "geometry.obj"
        reference_path = root / "matched" / slug / "controls/reference.obj"
        if digest(source) != frozen["source_sha256"]:
            raise ValueError(f"source hash mismatch: {slug}")
        if digest(reference_path) != frozen["eligibility"]["obj_exports_sha256"]["reference.obj"]:
            raise ValueError(f"reference hash mismatch: {slug}")
        source_positions, _ = load_obj(source)
        reference_positions, reference_faces = load_obj(reference_path)
        design = np.column_stack((source_positions, np.ones(len(source_positions))))
        transform, _, _, _ = np.linalg.lstsq(design, reference_positions, rcond=None)
        singular = np.linalg.svd(transform[:3, :], compute_uv=False)
        radius = float(np.linalg.norm(np.ptp(reference_positions, axis=0)))
        residual = np.linalg.norm(design @ transform - reference_positions, axis=1)
        if (len(source_positions) != len(reference_positions)
                or float(residual.max()) > 1e-6 * max(radius, 1e-30)
                or float(np.ptp(singular) / max(float(np.mean(singular)), 1e-30)) > 1e-6):
            raise ValueError(f"source/reference mapping failed: {slug}")
        source_boundary = boundary(reference_positions, reference_faces)

        asset_dir = args.report.parent / slug
        geometries = {}
        for method, key in (("current", "current_source_mmgeo"),
                            ("qem", "qem_preserve_border"),
                            ("meshoptimizer", "meshoptimizer_lock_border")):
            archive = asset_dir / f"{method}.npz"
            expected_hash = row["geometry_sha256"][method]
            if digest(archive) != expected_hash:
                raise ValueError(f"geometry archive hash mismatch: {slug}/{method}")
            with np.load(archive, allow_pickle=False) as data:
                vertices = data["positions"]
                faces = data["faces"]
            if len(faces) != int(row["faces"]):
                raise ValueError(f"face budget mismatch: {slug}/{method}")
            if not same_boundary(source_boundary, boundary(vertices, faces)):
                raise ValueError(f"source boundary mismatch: {slug}/{method}")
            geometries[key] = (vertices, faces)
            summary = aggregate(row["per_view"][key])
            for metric, value in summary.items():
                if not close(value, row["methods"][key][metric]):
                    raise ValueError(f"per-view aggregate mismatch: {slug}/{key}/{metric}")

        for control in current_by_control:
            control_name = control
            for metric in ("psnr_db", "ssim", "flip", "silhouette_xor_fraction", "coverage_mae"):
                delta = (row["methods"]["current_source_mmgeo"][metric]
                         - row["methods"][control_name][metric])
                if not close(delta, row["current_minus_control"][control_name][metric]):
                    raise ValueError(f"paired delta mismatch: {slug}/{control}/{metric}")
                current_by_control[control].append((metric, delta))

    for control, pairs in current_by_control.items():
        for metric in ("psnr_db", "ssim", "flip", "silhouette_xor_fraction", "coverage_mae"):
            values = [value for name, value in pairs if name == metric]
            observed = report["summary"][control][metric]
            if not close(float(np.mean(values)), observed["mean_delta"]):
                raise ValueError(f"aggregate mean mismatch: {control}/{metric}")
            if not np.allclose(bootstrap_ci(values), observed["asset_bootstrap_95pct_ci"],
                               rtol=1e-12, atol=1e-12):
                raise ValueError(f"bootstrap interval mismatch: {control}/{metric}")
    print(json.dumps({"verified_assets": len(rows), "same_face_controls": True,
                      "source_boundary_and_topology_archives": "pass",
                      "per_view_aggregates_and_asset_bootstrap": "pass",
                      "environment": {
                          name: importlib.metadata.version(name)
                          for name in ("numpy", "scipy", "scikit-image", "Pillow",
                                       "flip-evaluator", "fast-simplification")
                      } | {"node": subprocess.check_output(
                          ["node", "--version"], text=True).strip()}}, indent=2))


if __name__ == "__main__":
    main()

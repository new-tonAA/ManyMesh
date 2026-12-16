#!/usr/bin/env python3
"""Re-render the frozen exact-face screen with area-weighted vertex normals."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))

from make_refinement_pairs import raster, view_basis
from score_polyhaven_14_asset_quality_prescreen import image_metrics
from score_current_source_actual_face_screen import score_with_flip


METHODS = ("current_source_mmgeo", "qem_preserve_border", "meshoptimizer_lock_border")


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def smooth_render(positions, faces, basis, size=256, samples=2):
    positions = np.asarray(positions, dtype=np.float64)
    faces = np.asarray(faces, dtype=np.int64)
    tri = positions[faces]
    area_normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    normals = np.zeros_like(positions)
    for corner in range(3):
        np.add.at(normals, faces[:, corner], area_normals)
    lengths = np.linalg.norm(normals, axis=1)
    if np.any(lengths <= 1e-20):
        raise ValueError("mesh has an unnormalizable vertex normal")
    normals /= lengths[:, None]
    light = np.array((.36, .80, .48), dtype=np.float64)
    light /= np.linalg.norm(light)
    brightness = .15 + .85 * np.maximum(0, normals @ light)

    resolution = size * samples
    vertices = positions.astype(np.float32) @ basis
    vertices[:, :2] = (vertices[:, :2] * .45 + .5) * resolution
    colors, depth = raster(vertices, faces.astype(np.int32),
                           brightness.astype(np.float32), resolution)
    coverage = np.isfinite(depth).astype(np.float32)
    colors[coverage == 0] = .02
    colors = colors.reshape(size, samples, size, samples).mean(axis=(1, 3))
    coverage = coverage.reshape(size, samples, size, samples).mean(axis=(1, 3))
    srgb = np.where(colors <= .0031308, colors * 12.92,
                    1.055 * colors ** (1 / 2.4) - .055)
    rgb = np.repeat(np.clip(np.rint(srgb * 255), 0, 255).astype(np.uint8)[..., None], 3, axis=2)
    return rgb, coverage


def bootstrap(values, seed=20261216, repeats=10000):
    values = np.asarray(values, dtype=np.float64)
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(values), size=(repeats, len(values)))
    return [float(v) for v in np.quantile(values[indices].mean(axis=1), [.025, .975])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screen-report", type=Path, required=True)
    parser.add_argument("--asset-screen", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    frozen = json.loads(args.screen_report.read_text(encoding="utf-8"))
    if frozen.get("status") != "current_source_actual_face_quality_screen" or len(frozen.get("assets", [])) != 14:
        raise ValueError("expected the frozen, complete 14-asset screen report")
    if digest(args.asset_screen) != frozen["inputs"]["screen_sha256"]:
        raise ValueError("source asset-screen hash differs from the frozen result")
    screen = json.loads(args.asset_screen.read_text(encoding="utf-8"))
    screen_rows = {row["asset"]: row for row in screen["assets"]}
    args.out.mkdir(parents=True, exist_ok=True)
    asset_rows = []
    start = time.perf_counter()
    for asset in frozen["assets"]:
        if asset.get("status") != "scored":
            raise ValueError(f"frozen asset is not scored: {asset['asset']}")
        slug = asset["asset"]
        folder = args.screen_report.parent / slug
        source_row = screen_rows.get(slug)
        if source_row is None or source_row.get("status") != "matched_inputs_ready":
            raise ValueError(f"asset is absent from the frozen input screen: {slug}")
        if source_row["source_sha256"] != asset["source_sha256"]:
            raise ValueError(f"frozen source hash mismatch: {slug}")
        reference_obj = (args.screen_report.parents[1] /
            "polyhaven-fresh-asset-pool-20261125" / "matched" / slug /
            "controls/reference.obj")
        expected_reference_hash = source_row["eligibility"]["obj_exports_sha256"]["reference.obj"]
        if digest(reference_obj) != expected_reference_hash:
            raise ValueError(f"reference OBJ hash mismatch: {slug}")
        loaded = {}
        for method in METHODS:
            archive_name = {METHODS[0]: "current", METHODS[1]: "qem", METHODS[2]: "meshoptimizer"}[method]
            path = folder / f"{archive_name}.npz"
            if digest(path) != asset["geometry_sha256"][archive_name]:
                raise ValueError(f"frozen geometry hash mismatch: {slug}/{archive_name}")
            with np.load(path, allow_pickle=False) as arrays:
                loaded[method] = (arrays["positions"], arrays["faces"])
        if any(len(loaded[m][1]) != asset["faces"] for m in METHODS):
            raise ValueError(f"face budget mismatch: {slug}")

        per_method = {method: [] for method in METHODS}
        frame_dir = args.out / slug
        frame_dir.mkdir(exist_ok=True)
        for view in range(12):
            basis = view_basis(view, 12)
            # The source is re-rendered from its exact geometry archive. The
            # saved flat-normal PNG is not used as a smooth-normal reference.
            # Recover the source geometry from the frozen asset pool's match.
            if view == 0:
                from score_polyhaven_14_asset_quality_prescreen import load_obj
                source_geometry = load_obj(reference_obj)
            ref_image, ref_coverage = smooth_render(*source_geometry, basis)
            Image.fromarray(ref_image).save(frame_dir / f"reference-v{view:02}.png")
            for method, (positions, faces) in loaded.items():
                image, coverage = smooth_render(positions, faces, basis)
                values = score_with_flip(ref_image, image, ref_coverage, coverage)
                per_method[method].append(values)
                Image.fromarray(image).save(frame_dir / f"{method}-v{view:02}.png")
        summaries = {}
        for method, rows in per_method.items():
            mse = float(np.mean([r["mse"] for r in rows]))
            summaries[method] = {
                "mse": mse,
                "psnr_db": None if mse == 0 else float(-10 * np.log10(mse)),
                "ssim": float(np.mean([r["ssim"] for r in rows])),
                "flip": float(np.mean([r["flip"] for r in rows])),
                "silhouette_xor_fraction": float(np.mean([r["silhouette_xor_fraction"] for r in rows])),
                "coverage_mae": float(np.mean([r["coverage_mae"] for r in rows])),
            }
        asset_rows.append({"asset": slug, "faces": asset["faces"],
                           "methods": summaries, "per_view": per_method})

    metrics = ("psnr_db", "ssim", "flip", "silhouette_xor_fraction", "coverage_mae")
    contrasts = {}
    for control in ("qem_preserve_border", "meshoptimizer_lock_border"):
        contrasts[control] = {}
        for metric in metrics:
            deltas = [r["methods"]["current_source_mmgeo"][metric] -
                      r["methods"][control][metric] for r in asset_rows]
            contrasts[control][metric] = {
                "mean_asset_delta": float(np.mean(deltas)),
                "asset_bootstrap_95pct_ci": bootstrap(deltas),
                "current_better_assets": int(sum(d > 0 if metric in ("psnr_db", "ssim") else d < 0 for d in deltas)),
                "current_worse_assets": int(sum(d < 0 if metric in ("psnr_db", "ssim") else d > 0 for d in deltas)),
            }
    report = {
        "status": "smooth_normal_robustness_diagnostic",
        "scope": "re-render of the frozen 14-asset exact-face development screen; no tuning",
        "protocol": {
            "screen_report_sha256": digest(args.screen_report),
            "asset_screen_sha256": digest(args.asset_screen),
            "script_sha256": digest(Path(__file__)),
            "assets": 14, "views_per_asset": 12, "resolution": [256, 256],
            "box_samples_per_pixel": 4,
            "source_reference_re_rendered": True,
            "shading": "area-weighted vertex normals recomputed independently per mesh; fixed diffuse light; no authored normals/materials",
            "metrics": list(metrics),
            "statistics": "paired per-asset deltas; 10,000 bootstrap draws, seed 20261216",
        },
        "contrasts_current_minus_control": contrasts,
        "assets": asset_rows,
        "elapsed_seconds": time.perf_counter() - start,
    }
    report_path = args.out / "report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(report_path), "contrasts": contrasts,
                      "elapsed_seconds": report["elapsed_seconds"]}, indent=2))


if __name__ == "__main__":
    main()

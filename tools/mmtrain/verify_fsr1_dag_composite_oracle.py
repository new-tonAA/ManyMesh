#!/usr/bin/env python3
"""Independently audit the frozen joint-swap oracle receipt from raw PNGs."""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
import run_fsr1_dag_swap_oracle as metric_impl  # noqa: E402

PROTOCOL = "FILAMENT_FSR1_DAG_COMPOSITE_ORACLE_PROTOCOL_20261129"
PROTOCOL_PATH = ROOT / "tools/mmtrain/FILAMENT_FSR1_DAG_COMPOSITE_ORACLE_PROTOCOL_20261129.md"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def close(actual: float, expected: float, label: str, tolerance: float = 1e-12) -> None:
    if not math.isclose(actual, expected, rel_tol=tolerance, abs_tol=tolerance):
        raise ValueError(f"{label} differs: {actual} != {expected}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, required=True)
    parser.add_argument("--preflight", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    capture_root = args.capture.resolve()
    result = json.loads(args.result.read_text(encoding="utf-8"))
    preflight = json.loads(args.preflight.read_text(encoding="utf-8"))
    geometry = json.loads((capture_root / "geometry.json").read_text(encoding="utf-8"))
    capture = json.loads((capture_root / "fsr1_capture.json").read_text(encoding="utf-8"))
    analysis = result["composite_oracle_analysis"]
    source_root = Path(capture["source_checkout"])
    require(preflight["status"] == "pass", "Geometry preflight did not pass")
    require(preflight["protocol"] == PROTOCOL and analysis["protocol"] == PROTOCOL,
            "Protocol identifier mismatch")
    require(preflight["protocol_sha256"] == digest(PROTOCOL_PATH), "Protocol hash mismatch")
    require(capture["protocol_sha256"] == digest(PROTOCOL_PATH), "Capture protocol hash mismatch")
    require(analysis["preflight_sha256"] == digest(args.preflight.resolve()),
            "Score/preflight hash mismatch")
    require(preflight["geometry_sha256"] == digest(capture_root / "geometry.json"),
            "Geometry manifest hash mismatch")
    require(capture["bench_sha256"] == digest(Path(capture["bench_path"])),
            "Renderer binary hash mismatch")
    require(capture["mmgeo_sha256"] == geometry["mmgeo_sha256"], "mmgeo hash mismatch")
    require(preflight["mmgeo_sha256"] == digest(Path(preflight["mmgeo_path"])),
            "mmgeo binary hash mismatch")
    require(capture["source_commit"] == preflight["source_commit"], "Source commit mismatch")
    require(capture["mmgeo_source_sha256"] == preflight["source_main_cpp_sha256"],
            "mmgeo source hash mismatch")
    require(capture["mm_bench_source_sha256"] == digest(source_root / "samples/mm_bench.cpp"),
            "mm_bench source hash mismatch")
    require(len(geometry["views"]) == len(capture["views"]) == len(result["views"]) == 32,
            "Expected 32 captured and scored views")

    analysis_views = {row["directory"]: row for row in analysis["views"]}
    capture_views = {row["directory"]: row for row in capture["views"]}
    result_views = {row["directory"]: row for row in result["views"]}
    view_checks = []
    asset_rows: dict[str, list[dict]] = {}
    for view in geometry["views"]:
        name = view["directory"]
        directory = capture_root / name
        analysis_view = analysis_views[name]
        capture_view = capture_views[name]
        result_view = result_views[name]
        rows = list(csv.DictReader((directory / "oracle.csv").open(
            newline="", encoding="utf-8")))
        by_stem = {row["stem"]: row for row in rows}
        baseline_faces = int(by_stem["oracle_baseline"]["triangles"])
        single_rows = [row for row in rows if row["stem"].startswith("oracle_swap_")]
        composite_rows = [row for row in rows if row["stem"].startswith("oracle_composite_")]
        require(len(single_rows) == len(composite_rows) == 16,
                f"Unexpected candidate count for {name}")
        require(all(int(row["triangles"]) == baseline_faces for row in rows[1:]),
                f"Unequal face count for candidates in {name}")
        rendered = {row["stem"]: row for row in capture_view["renders"]}
        require(set(rendered) == set(by_stem), f"Render manifest differs from geometry in {name}")

        reference_path = directory / "oracle_reference.png"
        reference = metric_impl.load_rgb(reference_path, geometry["width"], geometry["height"])
        rescored: dict[str, dict] = {}
        for stem, render in rendered.items():
            image_path = directory / f"{stem}.png"
            require(digest(image_path) == render["png_sha256"], f"PNG hash mismatch: {image_path}")
            camera_path = directory / f"{stem}_camera.txt"
            require(digest(camera_path) == render["camera_sha256"], f"Camera hash mismatch: {camera_path}")
            image = metric_impl.load_rgb(image_path, geometry["width"], geometry["height"])
            if stem == "oracle_reference":
                continue
            mse = float(np.mean(np.square(reference - image)))
            scored_row = next(row for row in result_view["candidates"] if row["stem"] == stem)
            close(mse, float(scored_row["mse"]), f"MSE {name}/{stem}")
            rescored[stem] = scored_row

        baseline = rescored["oracle_baseline"]
        single_choice = min([baseline] + [rescored[row["stem"]] for row in single_rows],
                            key=lambda row: row["mse"])
        composite_choice = min([baseline] + [rescored[row["stem"]] for row in composite_rows],
                               key=lambda row: row["mse"])
        union_choice = min([baseline] + [rescored[row["stem"]] for row in single_rows]
                           + [rescored[row["stem"]] for row in composite_rows],
                           key=lambda row: row["mse"])
        require(single_choice["stem"] == analysis_view["single_choice"],
                f"Single oracle choice mismatch for {name}")
        require(composite_choice["stem"] == analysis_view["composite_choice"],
                f"Composite oracle choice mismatch for {name}")
        require(union_choice["stem"] == analysis_view["union_choice"],
                f"Union oracle choice mismatch for {name}")

        fresh = {}
        for method, chosen in (("single", single_choice), ("composite", composite_choice),
                               ("union", union_choice)):
            fresh[method] = metric_impl.metric_pair(
                reference_path, directory / f"{chosen['stem']}.png",
                geometry["width"], geometry["height"])
            for key, value in fresh[method].items():
                close(float(value), float(analysis_view[f"{method}_metrics"][key]),
                      f"{key} {name}/{method}", tolerance=1e-10)
        delta = {key: fresh["composite"][key] - fresh["single"][key] for key in
                 ("psnr_db", "ssim", "ldr_flip", "silhouette_xor_fraction")}
        for key, value in delta.items():
            close(float(value), float(analysis_view["composite_minus_single"][key]),
                  f"delta {name}/{key}", tolerance=1e-10)
        asset_rows.setdefault(view["asset"], []).append({
            "single": fresh["single"], "composite": fresh["composite"],
            "union": fresh["union"], "delta": delta,
        })
        activation = capture_view["fsr_activation_control"]
        if activation is not None:
            require(not activation["byte_identical"], f"FSR inactive for {name}")
            require(digest(directory / "oracle_baseline_fullres_msaa4.png")
                    == activation["fullres_msaa_png_sha256"],
                    f"Full-resolution activation image hash mismatch for {name}")
        view_checks.append({"directory": name, "candidate_count": len(rows) - 2,
                            "png_hashes_checked": len(rendered),
                            "mse_values_recomputed": len(rendered) - 1,
                            "selected_metrics_recomputed": 3})

    asset_deltas = []
    for asset, rows in sorted(asset_rows.items()):
        delta_mean = {
            key: float(np.mean([row["delta"][key] for row in rows]))
            for key in ("psnr_db", "ssim", "ldr_flip", "silhouette_xor_fraction")}
        asset_deltas.append(delta_mean["psnr_db"])
        reported = next(item for item in analysis["assets"] if item["asset"] == asset)
        for key, value in delta_mean.items():
            close(value, float(reported["mean_composite_minus_single"][key]),
                  f"asset mean {asset}/{key}", tolerance=1e-10)
    mean_delta = {key: float(np.mean([row["mean_composite_minus_single"][key]
                                     for row in analysis["assets"]]))
                  for key in ("psnr_db", "ssim", "ldr_flip", "silhouette_xor_fraction")}
    for key, value in mean_delta.items():
        close(value, float(analysis["equal_asset_mean_composite_minus_single"][key]),
              f"overall mean {key}", tolerance=1e-10)
    rng = np.random.default_rng(20261129)
    samples = np.asarray(asset_deltas)[rng.integers(0, 4, size=(20_000, 4))].mean(axis=1)
    interval = [float(np.quantile(samples, 0.025)), float(np.quantile(samples, 0.975))]
    close(interval[0], float(analysis["psnr_asset_bootstrap_95_interval"][0]),
          "bootstrap lower", tolerance=1e-10)
    close(interval[1], float(analysis["psnr_asset_bootstrap_95_interval"][1]),
          "bootstrap upper", tolerance=1e-10)
    require(analysis["gate"] == "fail" and mean_delta["psnr_db"] < 0.25
            and interval[0] <= 0.0, "Frozen primary gate should fail")

    audit = {
        "protocol": PROTOCOL, "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "result_sha256": digest(args.result.resolve()),
        "capture_manifest_sha256": digest(capture_root / "fsr1_capture.json"),
        "preflight_sha256": digest(args.preflight.resolve()),
        "views_audited": len(view_checks), "rendered_png_hashes_checked":
            sum(item["png_hashes_checked"] for item in view_checks),
        "candidate_mse_recomputed": sum(item["mse_values_recomputed"] for item in view_checks),
        "selected_metric_triplets_recomputed": sum(item["selected_metrics_recomputed"]
                                                    for item in view_checks),
        "equal_asset_mean_composite_minus_single": mean_delta,
        "psnr_asset_bootstrap_95_interval": interval,
        "gate": analysis["gate"], "status": "pass_independent_receipt_audit",
        "views": view_checks,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(audit, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({key: audit[key] for key in (
        "status", "views_audited", "rendered_png_hashes_checked",
        "candidate_mse_recomputed", "equal_asset_mean_composite_minus_single",
        "psnr_asset_bootstrap_95_interval", "gate")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

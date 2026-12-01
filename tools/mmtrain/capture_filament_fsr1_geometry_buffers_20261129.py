#!/usr/bin/env python3
"""Capture source and matched-face diagnostic buffers with pinned Filament inputs."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

from PIL import Image


EXPECTED_BENCH_SHA256 = "0f3cd1ff20675da579899218efbcdf751b419a6fe4ae6cae457d50e02f676668"
EXPECTED_BENCH_SOURCE_SHA256 = "19bcb6d99ecc9de3ef5e03853e784aa4a4def587a760bbc79c229488f5a8414f"
EXPECTED_DEVICE = "D3D12 (Intel(R) Iris(R) Xe Graphics)"
DIAGNOSTICS = (
    "depth_shading_normal",
)
SMOKE_CALIBRATION = "constant_half"
GEOMETRY_ARMS = {
    "reference": ("reference_msaa4", "reference_msaa4"),
    "manymesh": ("manymesh_msaa4", "manymesh_fsr1"),
    "qem": ("qem_msaa4", "qem_fsr1"),
    "meshoptimizer": ("meshoptimizer_msaa4", "meshoptimizer_fsr1"),
}
OPERATORS = ("fullres_msaa4", "halfres_fsr1")
DISTANCES = (3.3, 5.2)
VIEW_COUNT = 12
IMAGE_SIZE = (640, 360)


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def find_value(command: list[str], flag: str) -> int:
    try:
        return command.index(flag) + 1
    except ValueError as exc:
        raise ValueError(f"Frozen renderer command lacks {flag}: {command}") from exc


def set_value(command: list[str], flag: str, value: str) -> None:
    command[find_value(command, flag)] = value


def run_index(asset: dict) -> dict[tuple[float, str], dict]:
    rows = {}
    for row in asset["runs"]:
        if row.get("status") != "complete":
            raise ValueError(f"Incomplete source run: {row}")
        key = (float(row["distance"]), row["arm"])
        if key in rows:
            raise ValueError(f"Duplicate source run: {key}")
        rows[key] = row
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--bench", type=Path, required=True)
    parser.add_argument("--bench-source", type=Path, required=True)
    parser.add_argument("--matc", type=Path, required=True)
    parser.add_argument("--materials", type=Path, required=True,
                        help="Directory containing the diagnostic .mat sources")
    parser.add_argument("--compiled-materials", type=Path, required=True,
                        help="Directory containing the compiled .filamat packages")
    parser.add_argument("--expected-device", default=EXPECTED_DEVICE)
    parser.add_argument("--smoke", action="store_true",
                        help="Capture one reference asset at both operators, including calibration")
    args = parser.parse_args()

    receipt_path = args.receipt.resolve()
    out_root = args.output_root.resolve()
    bench = args.bench.resolve()
    source_path = args.bench_source.resolve()
    matc_path = args.matc.resolve()
    material_root = args.materials.resolve()
    compiled_root = args.compiled_materials.resolve()
    if out_root.exists() and any(out_root.iterdir()):
        raise FileExistsError(f"Refusing to overwrite nonempty output: {out_root}")
    out_root.mkdir(parents=True, exist_ok=True)
    if digest(bench) != EXPECTED_BENCH_SHA256:
        raise ValueError("Benchmark executable hash differs from frozen protocol")
    if digest(source_path) != EXPECTED_BENCH_SOURCE_SHA256:
        raise ValueError("Benchmark source hash differs from frozen protocol")
    if not matc_path.is_file():
        raise FileNotFoundError(matc_path)

    materials = {}
    material_names = DIAGNOSTICS + ((SMOKE_CALIBRATION,) if args.smoke else ())
    for name in material_names:
        source = material_root / f"{name}.mat"
        compiled = compiled_root / f"{name}.filamat"
        if not source.is_file() or not compiled.is_file():
            raise FileNotFoundError(f"Missing diagnostic material: {name}")
        materials[name] = {
            "source": str(source),
            "source_sha256": digest(source),
            "compiled": str(compiled),
            "compiled_sha256": digest(compiled),
        }

    source_receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    audit_path = args.audit.resolve()
    source_audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if source_receipt.get("status") != "complete":
        raise ValueError("The pinned Iris Xe source receipt is not complete")
    if len(source_receipt.get("assets", [])) != 21:
        raise ValueError("Expected the frozen 21-asset cohort")
    if (source_audit.get("status") != "pass_independent_hash_and_psnr_audit"
            or source_audit.get("receipt_sha256") != digest(receipt_path)
            or source_audit.get("image_count") != 3528):
        raise ValueError("The bound independent source image audit did not pass")

    run_receipt = {
        "schema": 1,
        "status": "capturing",
        "source_receipt": str(receipt_path),
        "source_receipt_sha256": digest(receipt_path),
        "source_audit": str(audit_path),
        "source_audit_sha256": digest(audit_path),
        "bench": str(bench),
        "bench_sha256": digest(bench),
        "bench_source": str(source_path),
        "bench_source_sha256": digest(source_path),
        "matc": str(matc_path),
        "matc_sha256": digest(matc_path),
        "expected_device": args.expected_device,
        "environment": {
            "GALLIUM_DRIVER": "d3d12",
            "LD_PRELOAD": "/usr/lib/wsl/lib/libd3d12core.so",
        },
        "materials": materials,
        "scope": "smoke" if args.smoke else "full-cohort",
        "runs": [],
    }
    receipt_out = out_root / "capture_receipt.json"
    progress_path = out_root / "capture_progress.jsonl"
    if progress_path.exists():
        raise FileExistsError(f"Refusing to append to existing progress: {progress_path}")
    receipt_out.write_text(json.dumps(run_receipt, indent=2) + "\n", encoding="utf-8")

    env = os.environ.copy()
    env.update(run_receipt["environment"])
    selected_assets = source_receipt["assets"][:1] if args.smoke else source_receipt["assets"]
    selected_distances = DISTANCES[:1] if args.smoke else DISTANCES
    selected_operators = OPERATORS
    selected_geometries = {"reference": GEOMETRY_ARMS["reference"]} if args.smoke else GEOMETRY_ARMS
    selected_diagnostics = material_names
    total_runs = (len(selected_assets) * len(selected_distances) * len(selected_geometries)
                  * len(selected_operators) * len(selected_diagnostics))
    run_receipt["expected_images"] = total_runs * VIEW_COUNT
    run_number = 0
    progress_file = progress_path.open("x", encoding="utf-8", newline="\n")
    for asset in selected_assets:
        slug = asset["asset"]
        for geometry_key in ("reference_msaa4", "manymesh_msaa4", "qem_msaa4",
                             "meshoptimizer_msaa4"):
            geometry = asset["geometry_inputs"][geometry_key]
            geometry_path = Path(geometry["path"])
            if digest(geometry_path) != geometry["sha256"]:
                raise ValueError(f"Pinned geometry hash mismatch: {slug}/{geometry_key}")
        rows = run_index(asset)
        for distance in selected_distances:
            reference_row = rows[(distance, "reference_msaa4")]
            frozen_camera_sha = reference_row["camera_sha256"]
            for operator in selected_operators:
                for geometry, arm_names in selected_geometries.items():
                    arm_name = arm_names[0] if operator == "fullres_msaa4" else arm_names[1]
                    if geometry == "reference" and operator == "halfres_fsr1":
                        base_row = reference_row
                    else:
                        base_row = rows[(distance, arm_name)]
                    frozen_command = list(base_row["command"])
                    if geometry == "reference" and operator == "halfres_fsr1":
                        if "--fsr-upscale" not in frozen_command:
                            frozen_command.insert(len(frozen_command) - 1, "--fsr-upscale")
                    for diagnostic in selected_diagnostics:
                        run_number += 1
                        run_dir = (out_root / "captures" / slug /
                                   f"distance_{distance:.1f}r" / operator /
                                   geometry / diagnostic)
                        run_dir.mkdir(parents=True, exist_ok=False)
                        command = list(frozen_command)
                        set_value(command, "--out", str(run_dir / "frame.png"))
                        set_value(command, "--camera-out", str(run_dir / "cameras.txt"))
                        command.insert(len(command) - 1, "--linear-output")
                        command.insert(len(command) - 1, "--material")
                        command.insert(len(command) - 1,
                                       str(compiled_root / f"{diagnostic}.filamat"))
                        started = time.perf_counter()
                        result = subprocess.run(
                            command, cwd=Path("/root/ManyMesh-current"), env=env,
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            timeout=1800,
                        )
                        elapsed = time.perf_counter() - started
                        log_path = run_dir / "run.log"
                        log_path.write_text(result.stdout, encoding="utf-8", newline="\n")
                        if result.returncode != 0:
                            raise RuntimeError(
                                f"Renderer failed ({result.returncode}) for {slug}/"
                                f"{distance}/{operator}/{geometry}/{diagnostic}:\n"
                                f"{result.stdout[-4000:]}"
                            )
                        if args.expected_device not in result.stdout:
                            raise RuntimeError(
                                f"Expected device missing for {slug}/{distance}/{operator}/"
                                f"{geometry}/{diagnostic}:\n{result.stdout[-3000:]}"
                            )
                        camera_path = run_dir / "cameras.txt"
                        camera_sha = digest(camera_path)
                        if camera_sha != frozen_camera_sha:
                            raise RuntimeError(
                                f"Camera mismatch for {slug}/{distance}/{operator}/"
                                f"{geometry}/{diagnostic}: {camera_sha} != {frozen_camera_sha}"
                            )
                        images = []
                        for view in range(VIEW_COUNT):
                            image_path = run_dir / f"frame_v{view:02d}.png"
                            if not image_path.is_file():
                                raise FileNotFoundError(image_path)
                            with Image.open(image_path) as image:
                                if image.size != IMAGE_SIZE or image.mode not in ("RGB", "RGBA"):
                                    raise ValueError(
                                        f"Invalid diagnostic image {image_path}: "
                                        f"{image.size} {image.mode}"
                                    )
                                image.verify()
                            images.append({"path": str(image_path), "sha256": digest(image_path)})
                        run_record = {
                            "asset": slug,
                            "group": asset["group"],
                            "distance": distance,
                            "operator": operator,
                            "geometry": geometry,
                            "diagnostic": diagnostic,
                            "input_geometry_sha256": asset["geometry_inputs"][arm_name]["sha256"],
                            "material_sha256": materials[diagnostic]["compiled_sha256"],
                            "device": args.expected_device,
                            "camera_sha256": camera_sha,
                            "command": command,
                            "elapsed_seconds_not_a_performance_measure": elapsed,
                            "log_sha256": digest(log_path),
                            "images": images,
                        }
                        run_receipt["runs"].append(run_record)
                        progress_file.write(json.dumps(run_record, separators=(",", ":")) + "\n")
                        progress_file.flush()
                        if run_number % 8 == 0 or run_number == total_runs:
                            print(f"[{run_number}/{total_runs}] {slug} {distance} "
                                  f"{operator} {geometry} {diagnostic}", flush=True)
                        receipt_out.write_text(json.dumps({
                            key: value for key, value in run_receipt.items() if key != "runs"
                        } | {"completed_runs": run_number}, indent=2) + "\n", encoding="utf-8")

    progress_file.close()

    if len(run_receipt["runs"]) != total_runs:
        raise RuntimeError(f"Run count mismatch: {len(run_receipt['runs'])} != {total_runs}")
    actual_images = sum(len(row["images"]) for row in run_receipt["runs"])
    if actual_images != run_receipt["expected_images"]:
        raise RuntimeError(f"Image count mismatch: {actual_images}")
    run_receipt["status"] = "complete"
    run_receipt["actual_images"] = actual_images
    receipt_out.write_text(json.dumps(run_receipt, indent=2) + "\n", encoding="utf-8")
    print(f"Completed {total_runs} renderer runs and {actual_images} diagnostic images")


if __name__ == "__main__":
    main()

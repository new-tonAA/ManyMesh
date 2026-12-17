#!/usr/bin/env python3
"""Run the frozen Iris Xe/D3D12 image and timing screen for prepared Thingi10K assets."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def host_path(value: str, repo_root: Path) -> Path:
    prefix = "/mnt/e/ManyMesh/"
    if value.startswith(prefix):
        return repo_root / value[len(prefix):]
    path = Path(value)
    if path.is_absolute():
        return path
    return repo_root / path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path, required=True)
    args = parser.parse_args()

    manifest_bytes = args.manifest.read_bytes()
    manifest = json.loads(manifest_bytes)
    if manifest.get("status") != "prepared_before_rendering" or manifest.get("quality_scored"):
        raise ValueError("input manifest is not an unscored frozen preparation")
    benchmark = args.repo_root / "tools/mmgeo/bench_multiview_quality_floor_gpu.py"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    summaries = []
    for asset in manifest["assets"]:
        if not all(asset["outputs"][label]["strict_pair_eligible"]
                   for label in ("wild_mesh", "meshoptimizer")):
            raise ValueError(f"{asset['file_id']}: candidate pair is ineligible")
        asset_id = int(asset["file_id"])
        output = args.output_dir / f"{asset_id}.json"
        log_path = args.output_dir / f"{asset_id}.log"
        command = [
            sys.executable, str(benchmark),
            "--candidate", f"source={host_path(asset['outputs']['source']['ply'], args.repo_root)}",
            "--candidate", f"wild_mesh={host_path(asset['outputs']['wild_mesh']['ply'], args.repo_root)}",
            "--candidate", f"meshoptimizer={host_path(asset['outputs']['meshoptimizer']['ply'], args.repo_root)}",
            "--output", str(output),
            "--asset", f"thingi10k-{asset_id}",
            "--device", "Iris(R) Xe", "--backend", "D3D12",
            "--size", "256", "--frames", "16", "--batches", "3",
        ]
        for eye in manifest["eyes"]:
            command.extend(("--eye", *(format(float(value), ".17g") for value in eye)))
        result = subprocess.run(
            command, cwd=args.repo_root, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, check=False,
        )
        log_path.write_text(result.stdout, encoding="utf-8")
        if result.returncode:
            raise RuntimeError(
                f"{asset_id}: hardware capture failed with {result.returncode}; see {log_path}\n"
                f"{result.stdout[-3000:]}"
            )
        receipt = json.loads(output.read_text(encoding="utf-8"))
        if receipt["eyes"] != manifest["eyes"]:
            raise ValueError(f"{asset_id}: camera manifest mismatch")
        if "Iris" not in receipt["adapter"].get("device", ""):
            raise ValueError(f"{asset_id}: unexpected GPU adapter")
        if receipt["reference"] != "source":
            raise ValueError(f"{asset_id}: reference is not the full source")
        by_label = {row["label"]: row for row in receipt["summaries"]}
        wild, meshopt = by_label["wild_mesh"], by_label["meshoptimizer"]
        summary = {
            "file_id": asset_id,
            "wild_mesh_minus_meshoptimizer": {
                "mean_psnr_db": wild["mean_psnr_db"] - meshopt["mean_psnr_db"],
                "mean_ssim": wild["mean_ssim"] - meshopt["mean_ssim"],
                "mean_ldr_flip": wild["mean_ldr_flip"] - meshopt["mean_ldr_flip"],
                "mean_silhouette_xor_fraction": (
                    wild["mean_silhouette_xor_fraction"]
                    - meshopt["mean_silhouette_xor_fraction"]
                ),
                "p50_gpu_ms_ratio": wild["p50_gpu_ms"] / meshopt["p50_gpu_ms"],
            },
        }
        summaries.append(summary)
        print(json.dumps(summary), flush=True)

    receipt = {
        "status": "exploratory_hardware_quality_cost_screen",
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "benchmark_sha256": sha(benchmark),
        "python": sys.version,
        "assets": summaries,
    }
    report = args.output_dir / "summary.json"
    report.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"summary": str(report), "assets": len(summaries)}))


if __name__ == "__main__":
    main()

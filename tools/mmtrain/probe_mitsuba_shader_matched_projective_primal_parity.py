#!/usr/bin/env python3
"""Compare one direct-projective primal image against local D3D12 MSAA."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from probe_cpu_msaa_surrogate_fidelity import digest, load_inputs
from probe_mitsuba_shader_matched_fullmesh_gradient_smoke import (
    SEED, sensor, scene, write_colored_triangle_soup)

VIEW_INDEX = 0
SIZE = 640


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--pattern-receipt", type=Path, required=True)
    parser.add_argument("--gpu-receipt", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    import mitsuba as mi
    mi.set_variant("llvm_ad_rgb")
    common = load_inputs(args.source, args.geometry, args.prior_receipt)
    positions, faces, _, _, bases, source_path, geometry_path, prior_path = common
    pattern = json.loads(args.pattern_receipt.read_text(encoding="utf-8"))
    gpu = json.loads(args.gpu_receipt.read_text(encoding="utf-8"))
    if pattern.get("status") != "sample_positions_measured" or gpu.get("status") != "capture_complete":
        raise ValueError("The measured sample pattern and completed D3D12 capture are required")
    offsets = {(row["axis"], row["sample_index"]): row["subpixel_coordinate_px"]
               for row in pattern["rows"]}
    with tempfile.TemporaryDirectory(prefix="mm-projective-primal-parity-") as temp:
        mesh = Path(temp) / "candidate.ply"
        write_colored_triangle_soup(mesh, positions, faces)
        render_scene = scene(mi, mesh, {"type": "direct_projective",
                                        "sppp": 1, "sppc": 1, "sppi": 0})
        image = np.zeros((SIZE, SIZE), dtype=np.float64)
        for sample in range(4):
            sx, sy = offsets[("x", sample)], offsets[("y", sample)]
            camera = sensor(mi, bases[VIEW_INDEX], SIZE, SIZE,
                            (sx - 0.5) / SIZE, (sy - 0.5) / SIZE)
            sample_image = mi.render(render_scene, sensor=camera,
                                     seed=SEED + sample).numpy()
            image += sample_image.mean(axis=2) / 4.0
    gpu_archive = args.gpu_receipt.with_suffix(".npz")
    if digest(gpu_archive) != gpu["capture_archive_sha256"]:
        raise ValueError("D3D12 capture archive hash mismatch")
    with np.load(gpu_archive, allow_pickle=False) as data:
        gpu_image = np.mean(np.stack([
            data[f"gpu_candidate_sample_{sample}"][VIEW_INDEX]
            for sample in range(4)]), axis=0).astype(np.float64)
    correlation = float(np.corrcoef(image.ravel(), gpu_image.ravel())[0, 1])
    rmse = float(np.sqrt(np.mean((image - gpu_image) ** 2)))
    passed = correlation >= 0.99 and rmse <= 0.02
    result = {
        "status": "scored",
        "decision": "direct_projective_primal_parity_pass" if passed else
                    "direct_projective_primal_parity_failed_gradient_ineligible",
        "source_sha256": digest(source_path), "geometry_sha256": digest(geometry_path),
        "prior_receipt_sha256": digest(prior_path),
        "pattern_receipt_sha256": digest(args.pattern_receipt),
        "gpu_receipt_sha256": digest(args.gpu_receipt),
        "protocol_sha256": digest(args.protocol),
        "runner_sha256": digest(Path(__file__)),
        "view_index": VIEW_INDEX, "face_count": int(len(faces)),
        "pearson_correlation": correlation, "rmse": rmse,
        "direct_projective_mean": float(image.mean()),
        "d3d12_mean": float(gpu_image.mean()),
        "pass_thresholds": {"pearson_min": 0.99, "rmse_max": 0.02},
        "limits": ["one reused view", "primal image only",
                   "not derivative or geometry-quality evidence"],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"decision": result["decision"],
                      "correlation": correlation, "rmse": rmse,
                      "direct_projective_mean": result["direct_projective_mean"],
                      "d3d12_mean": result["d3d12_mean"]}))


if __name__ == "__main__":
    main()

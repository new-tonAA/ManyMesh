#!/usr/bin/env python3
"""Score CPU images captured at measured D3D12 sample positions."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

SIZE = 640
VIEW_INDICES = (0, 4, 8, 12, 16, 20)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--pattern-receipt", type=Path, required=True)
    parser.add_argument("--cpu-receipt", type=Path, required=True)
    parser.add_argument("--gpu-receipt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    pattern = json.loads(args.pattern_receipt.read_text(encoding="utf-8"))
    cpu = json.loads(args.cpu_receipt.read_text(encoding="utf-8"))
    gpu = json.loads(args.gpu_receipt.read_text(encoding="utf-8"))
    if pattern.get("status") != "sample_positions_measured":
        raise ValueError("Sample-position measurement did not pass")
    if cpu.get("pattern_receipt_sha256") != digest(args.pattern_receipt):
        raise ValueError("CPU capture does not identify this sample-pattern receipt")
    if cpu["status"] not in ("capture_complete", "capture_invalid") or gpu["status"] != "capture_complete":
        raise ValueError("CPU must have a recognized capture status and D3D12 capture must complete")
    for key in ("source_sha256", "geometry_sha256", "prior_receipt_sha256", "view_indices"):
        if cpu[key] != gpu[key]:
            raise ValueError(f"Capture receipts disagree on {key}")
    if cpu["view_indices"] != list(VIEW_INDICES):
        raise ValueError("View indices differ from the frozen diagnostic protocol")
    cpu_npz, gpu_npz = args.cpu_receipt.with_suffix(".npz"), args.gpu_receipt.with_suffix(".npz")
    for receipt, path in ((cpu, cpu_npz), (gpu, gpu_npz)):
        if digest(path) != receipt["capture_archive_sha256"]:
            raise ValueError(f"Capture archive hash mismatch: {path}")
    with np.load(cpu_npz, allow_pickle=False) as c, np.load(gpu_npz, allow_pickle=False) as g:
        rows = []
        for arm, ck, gk in (("source", "cpu_source", "gpu_source"),
                            ("candidate", "cpu_candidate", "gpu_candidate")):
            if gk in g.files:
                gpu_images = g[gk]
                gpu_sample_mode = "pre-averaged capture"
            else:
                sample_keys = [f"{gk}_sample_{sample}" for sample in range(4)]
                if not all(key in g.files for key in sample_keys):
                    raise ValueError(f"GPU archive lacks {gk} and its four per-sample captures")
                gpu_images = np.mean(np.stack([g[key] for key in sample_keys]), axis=0)
                gpu_sample_mode = "arithmetic mean of four saved per-sample captures"
            if c[ck].shape != (6, SIZE, SIZE) or gpu_images.shape != (6, SIZE, SIZE):
                raise ValueError(f"Unexpected {arm} capture shape")
            for i, view_index in enumerate(VIEW_INDICES):
                x = c[ck][i].astype(np.float64)
                y = gpu_images[i].astype(np.float64)
                correlation = (float(np.corrcoef(x.ravel(), y.ravel())[0, 1])
                               if np.std(x) > 0 and np.std(y) > 0 else None)
                rows.append({
                    "arm": arm, "view_index": view_index,
                    "pearson_correlation": correlation,
                    "normalized_rmse": float(np.sqrt(np.mean((x - y) ** 2))),
                    "cpu_mean": float(x.mean()), "d3d12_mean": float(y.mean()),
                })
    passed = all(row["pearson_correlation"] is not None and
                 row["pearson_correlation"] >= 0.99 and
                 row["normalized_rmse"] <= 0.02 for row in rows)
    capture_valid = cpu["status"] == "capture_complete" and all(
                        row["cpu_mean"] > 0 and row["d3d12_mean"] > 0 and
                        row["pearson_correlation"] is not None for row in rows)
    decision = ("renderer_parity_pass" if passed else
                "renderer_parity_failed_gradient_result_ineligible" if capture_valid else
                "invalid_capture_no_parity_conclusion")
    result = {
        "status": "scored" if capture_valid else "capture_invalid",
        "decision": decision,
        "capture_valid": capture_valid,
        "script_sha256": digest(Path(__file__)),
        "protocol_sha256": digest(args.protocol),
        "pattern_receipt_sha256": digest(args.pattern_receipt),
        "cpu_receipt_sha256": digest(args.cpu_receipt),
        "gpu_receipt_sha256": digest(args.gpu_receipt),
        "source_sha256": cpu["source_sha256"],
        "geometry_sha256": cpu["geometry_sha256"],
        "comparison_count": len(rows),
        "gpu_sample_mode": gpu_sample_mode,
        "pass_thresholds": {"pearson_correlation_min": 0.99,
                             "normalized_rmse_max": 0.02},
        "all_pairs_pass": passed, "per_view": rows,
        "limits": ["post-hoc renderer parity diagnostic only",
                   "reused development views", "not gradient validation",
                   "not quality, generalization, or performance evidence"],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "decision": result["decision"],
                      "pairs": len(rows), "capture_valid": capture_valid,
                      "minimum_correlation": min((r["pearson_correlation"] for r in rows
                                                   if r["pearson_correlation"] is not None),
                                                  default=None),
                      "maximum_nrmse": max(r["normalized_rmse"] for r in rows)}))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Compare matched baseline images from CPU spp and hardware 4x MSAA."""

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
    parser.add_argument("--cpu-receipt", type=Path, required=True)
    parser.add_argument("--gpu-receipt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    cpu = json.loads(args.cpu_receipt.read_text(encoding="utf-8"))
    gpu = json.loads(args.gpu_receipt.read_text(encoding="utf-8"))
    if cpu["status"] != "capture_complete" or gpu["status"] != "capture_complete":
        raise ValueError("Both capture backends must complete")
    for key in ("source_sha256", "geometry_sha256", "prior_receipt_sha256", "view_indices"):
        if cpu[key] != gpu[key]:
            raise ValueError(f"Capture receipts disagree on {key}")
    if cpu["view_indices"] != list(VIEW_INDICES):
        raise ValueError("View indices differ from the frozen protocol")
    cpu_npz = args.cpu_receipt.with_suffix(".npz")
    gpu_npz = args.gpu_receipt.with_suffix(".npz")
    for receipt, path in ((cpu, cpu_npz), (gpu, gpu_npz)):
        if digest(path) != receipt["capture_archive_sha256"]:
            raise ValueError(f"Capture archive hash mismatch: {path}")
    with np.load(cpu_npz, allow_pickle=False) as c, np.load(gpu_npz, allow_pickle=False) as g:
        rows = []
        for arm, ck, gk in (("source", "cpu_source", "gpu_source"),
                            ("candidate", "cpu_candidate", "gpu_candidate")):
            if c[ck].shape != (6, SIZE, SIZE) or g[gk].shape != (6, SIZE, SIZE):
                raise ValueError(f"Unexpected {arm} capture shape")
            for i, view_index in enumerate(VIEW_INDICES):
                x, y = c[ck][i].astype(np.float64), g[gk][i].astype(np.float64)
                corr = float(np.corrcoef(x.ravel(), y.ravel())[0, 1])
                rmse = float(np.sqrt(np.mean((x - y) ** 2)))
                rows.append({"arm": arm, "view_index": view_index,
                             "pearson_correlation": corr, "normalized_rmse": rmse,
                             "cpu_mean": float(x.mean()), "d3d12_mean": float(y.mean())})
    passed = all(row["pearson_correlation"] >= 0.99 and
                 row["normalized_rmse"] <= 0.02 for row in rows)
    result = {
        "status": "scored",
        "decision": "renderer_parity_pass" if passed else "renderer_parity_failed_gradient_result_ineligible",
        "script_sha256": digest(Path(__file__)),
        "protocol": str(args.protocol), "protocol_sha256": digest(args.protocol),
        "cpu_receipt_sha256": digest(args.cpu_receipt),
        "gpu_receipt_sha256": digest(args.gpu_receipt),
        "source_sha256": cpu["source_sha256"], "geometry_sha256": cpu["geometry_sha256"],
        "comparison_count": len(rows), "pass_thresholds": {
            "pearson_correlation_min": 0.99, "normalized_rmse_max": 0.02},
        "all_pairs_pass": passed, "per_view": rows,
        "limits": ["renderer implementation check only", "not a quality comparison",
                   "sample patterns differ", "not asset-generalization evidence"],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "decision": result["decision"],
                      "pairs": len(rows),
                      "minimum_correlation": min(r["pearson_correlation"] for r in rows),
                      "maximum_nrmse": max(r["normalized_rmse"] for r in rows)}))


if __name__ == "__main__":
    main()

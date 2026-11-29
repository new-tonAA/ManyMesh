#!/usr/bin/env python3
"""Post-hoc intensity histogram audit on common CPU/D3D12 interiors."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_erosion
from scipy.stats import wasserstein_distance


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def summarize(values):
    quantiles = np.quantile(values, [0.1, 0.25, 0.5, 0.75, 0.9])
    return {"mean": float(values.mean()), "stddev": float(values.std()),
            "quantiles_10_25_50_75_90": quantiles.tolist()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--cpu-receipt", type=Path, required=True)
    parser.add_argument("--gpu-receipt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    receipts = [json.loads(path.read_text(encoding="utf-8"))
                for path in (args.cpu_receipt, args.gpu_receipt)]
    archives = [path.with_suffix(".npz")
                for path in (args.cpu_receipt, args.gpu_receipt)]
    arrays = []
    for receipt, archive in zip(receipts, archives, strict=True):
        if digest(archive) != receipt["capture_archive_sha256"]:
            raise ValueError(f"Archive hash mismatch: {archive}")
        arrays.append(np.load(archive, allow_pickle=False))
    cpu_receipt, gpu_receipt = receipts
    if cpu_receipt["view_indices"] != gpu_receipt["view_indices"]:
        raise ValueError("View lists differ")
    cpu, gpu = arrays
    rows = []
    structure = np.ones((5, 5), dtype=bool)
    for arm in ("source", "candidate"):
        for i, view in enumerate(cpu_receipt["view_indices"]):
            c = cpu[f"cpu_{arm}"][i].astype(np.float64)
            g = gpu[f"gpu_{arm}"][i].astype(np.float64)
            common = binary_erosion((c > 0.01) & (g > 0.01),
                                    structure=structure, border_value=0)
            cv, gv = c[common], g[common]
            if not len(cv):
                raise ValueError(f"No common interior pixels for {arm}, view {view}")
            rows.append({
                "arm": arm,
                "view_index": view,
                "pixel_count": int(len(cv)),
                "cpu": summarize(cv),
                "d3d12": summarize(gv),
                "wasserstein_1d": float(wasserstein_distance(cv, gv)),
                "paired_pearson": float(np.corrcoef(cv, gv)[0, 1]),
                "paired_rmse": float(np.sqrt(np.mean((cv - gv) ** 2))),
            })
    result = {"status": "posthoc_intensity_distribution_audit_complete",
              "protocol_sha256": digest(args.protocol),
              "script_sha256": digest(Path(__file__)),
              "cpu_receipt_sha256": digest(args.cpu_receipt),
              "gpu_receipt_sha256": digest(args.gpu_receipt),
              "threshold": 0.01,
              "common_interior_erosion": "5x5 square; one binary erosion",
              "rows": rows,
              "limits": ["post-hoc diagnostic", "not a quality metric",
                         "views and pixels are correlated",
                         "does not validate gradients"]}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "rows": len(rows),
                      "median_wasserstein": float(np.median(
                          [row["wasserstein_1d"] for row in rows])),
                      "median_paired_pearson": float(np.median(
                          [row["paired_pearson"] for row in rows])),
                      "median_paired_rmse": float(np.median(
                          [row["paired_rmse"] for row in rows])),
                      "out": str(args.out)}))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Post-hoc test of whether internal flat-shading edges drive CPU/MSAA mismatch."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_dilation, binary_erosion, sobel


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def paired(x, y):
    delta = x - y
    return {"pixels": int(x.size),
            "pearson": float(np.corrcoef(x, y)[0, 1]) if x.size > 1 else None,
            "rmse": float(np.sqrt(np.mean(delta * delta))),
            "mean_signed_difference": float(np.mean(delta))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--cpu-receipt", type=Path, required=True)
    parser.add_argument("--gpu-receipt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    cpu_receipt = json.loads(args.cpu_receipt.read_text(encoding="utf-8"))
    gpu_receipt = json.loads(args.gpu_receipt.read_text(encoding="utf-8"))
    cpu_archive = args.cpu_receipt.with_suffix(".npz")
    gpu_archive = args.gpu_receipt.with_suffix(".npz")
    if digest(cpu_archive) != cpu_receipt["capture_archive_sha256"]:
        raise ValueError("CPU capture archive hash mismatch")
    if digest(gpu_archive) != gpu_receipt["capture_archive_sha256"]:
        raise ValueError("GPU capture archive hash mismatch")
    if cpu_receipt["view_indices"] != gpu_receipt["view_indices"]:
        raise ValueError("Camera view lists differ")
    thresholds = (0.01, 0.02, 0.04)
    border = np.ones((5, 5), dtype=bool)
    rows = []
    with np.load(cpu_archive, allow_pickle=False) as cpu, \
            np.load(gpu_archive, allow_pickle=False) as gpu:
        for arm in ("source", "candidate"):
            for index, view in enumerate(cpu_receipt["view_indices"]):
                c = cpu[f"cpu_{arm}"][index].astype(np.float64)
                g = gpu[f"gpu_{arm}"][index].astype(np.float64)
                common = binary_erosion((c > 0.01) & (g > 0.01),
                                        structure=border, border_value=0)
                cgx, cgy = sobel(c, axis=1) / 8.0, sobel(c, axis=0) / 8.0
                ggx, ggy = sobel(g, axis=1) / 8.0, sobel(g, axis=0) / 8.0
                cedge = np.hypot(cgx, cgy)
                gedge = np.hypot(ggx, ggy)
                for threshold in thresholds:
                    edge = (cedge > threshold) | (gedge > threshold)
                    edge = binary_dilation(edge, structure=border)
                    keep = common & ~edge
                    rows.append({
                        "arm": arm,
                        "view_index": view,
                        "edge_threshold": threshold,
                        "common_interior_pixels": int(np.count_nonzero(common)),
                        "retained_pixels": int(np.count_nonzero(keep)),
                        "retained_fraction": float(np.count_nonzero(keep) /
                                                    max(np.count_nonzero(common), 1)),
                        "all_common_interior": paired(c[common], g[common]),
                        "away_from_detected_edges": paired(c[keep], g[keep]),
                    })
    result = {
        "status": "posthoc_triangle_edge_audit_complete",
        "protocol_sha256": digest(args.protocol),
        "script_sha256": digest(Path(__file__)),
        "cpu_receipt_sha256": digest(args.cpu_receipt),
        "gpu_receipt_sha256": digest(args.gpu_receipt),
        "common_foreground_threshold": 0.01,
        "common_foreground_erosion": "5x5 square; one iteration",
        "sobel_kernel": "3x3, magnitude of x/y gradients divided by 8",
        "edge_dilation": "5x5 square; one iteration",
        "thresholds": list(thresholds),
        "rows": rows,
        "limits": ["post-hoc diagnostic", "thresholds are descriptive only",
                   "not a perceptual metric", "does not validate gradients"]}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    summaries = []
    for threshold in thresholds:
        subset = [r for r in rows if r["edge_threshold"] == threshold]
        summaries.append({
            "threshold": threshold,
            "median_retained_fraction": float(np.median(
                [r["retained_fraction"] for r in subset])),
            "median_all_interior_rmse": float(np.median(
                [r["all_common_interior"]["rmse"] for r in subset])),
            "median_edge_free_rmse": float(np.median(
                [r["away_from_detected_edges"]["rmse"] for r in subset])),
            "median_edge_free_pearson": float(np.median(
                [r["away_from_detected_edges"]["pearson"] for r in subset])),
        })
    print(json.dumps({"status": result["status"], "summaries": summaries,
                      "out": str(args.out)}))


if __name__ == "__main__":
    main()

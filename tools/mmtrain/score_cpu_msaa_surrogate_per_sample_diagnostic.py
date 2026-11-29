#!/usr/bin/env python3
"""Compare each fixed CPU sample with its D3D12 sample-mask capture."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

VIEW_INDICES = (0, 4, 8, 12, 16, 20)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def summarize(x, y):
    x, y = x.astype(np.float64), y.astype(np.float64)
    sx, sy = float(x.std()), float(y.std())
    corr = None if sx == 0 or sy == 0 else float(np.corrcoef(x.ravel(), y.ravel())[0, 1])
    mx, my = x > 0, y > 0
    union = int(np.count_nonzero(mx | my))
    intersection = int(np.count_nonzero(mx & my))
    return {
        "pearson_correlation": corr,
        "rmse": float(np.sqrt(np.mean((x - y) ** 2))),
        "mae": float(np.mean(np.abs(x - y))),
        "cpu_mean": float(x.mean()), "gpu_mean": float(y.mean()),
        "cpu_nonzero_fraction": float(mx.mean()),
        "gpu_nonzero_fraction": float(my.mean()),
        "nonzero_mask_iou": 1.0 if union == 0 else intersection / union,
        "one_sided_nonzero_fraction": float(np.mean(mx != my)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--pattern-receipt", type=Path, required=True)
    parser.add_argument("--cpu-receipt", type=Path, required=True)
    parser.add_argument("--gpu-sample-receipt", type=Path, required=True)
    parser.add_argument("--gpu-full-receipt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    pattern = json.loads(args.pattern_receipt.read_text(encoding="utf-8"))
    cpu = json.loads(args.cpu_receipt.read_text(encoding="utf-8"))
    gpu = json.loads(args.gpu_sample_receipt.read_text(encoding="utf-8"))
    full = json.loads(args.gpu_full_receipt.read_text(encoding="utf-8"))
    if cpu.get("pattern_receipt_sha256") != digest(args.pattern_receipt):
        raise ValueError("CPU capture does not identify the measured pattern")
    if gpu.get("pattern_receipt_sha256") != digest(args.pattern_receipt):
        raise ValueError("GPU capture does not identify the measured pattern")
    for row in (cpu, gpu, full):
        if row.get("status") != "capture_complete":
            raise ValueError("All capture receipts must be complete")
        for key in ("source_sha256", "geometry_sha256", "prior_receipt_sha256"):
            if row[key] != cpu[key]:
                raise ValueError(f"Capture receipts disagree on {key}")

    arrays = []
    for receipt_path, receipt in ((args.cpu_receipt, cpu),
                                  (args.gpu_sample_receipt, gpu),
                                  (args.gpu_full_receipt, full)):
        archive = receipt_path.with_suffix(".npz")
        if digest(archive) != receipt["capture_archive_sha256"]:
            raise ValueError(f"Archive hash mismatch: {archive}")
        arrays.append(np.load(archive, allow_pickle=False))
    c, g, f = arrays
    rows = []
    for arm in ("source", "candidate"):
        for sample in range(4):
            ck, gk = f"cpu_{arm}_sample_{sample}", f"gpu_{arm}_sample_{sample}"
            if c[ck].shape != (6, 640, 640) or g[gk].shape != (6, 640, 640):
                raise ValueError(f"Unexpected per-sample shapes for {arm} sample {sample}")
            for index, view in enumerate(VIEW_INDICES):
                rows.append({"arm": arm, "sample_index": sample,
                             "view_index": view,
                             **summarize(c[ck][index], g[gk][index])})

        cpu_average = np.mean(np.stack([c[f"cpu_{arm}_sample_{s}"] for s in range(4)]), axis=0)
        gpu_average = np.mean(np.stack([g[f"gpu_{arm}_sample_{s}"] for s in range(4)]), axis=0)
        full_key = f"gpu_{arm}"
        if f[full_key].shape != (6, 640, 640):
            raise ValueError(f"Unexpected full-mask D3D12 shape for {arm}")
        for index, view in enumerate(VIEW_INDICES):
            rows.append({"arm": arm, "sample_index": "average_vs_full_mask",
                         "view_index": view,
                         "cpu_vs_gpu_sample_average": summarize(cpu_average[index], gpu_average[index]),
                         "gpu_sample_average_vs_full_mask": summarize(gpu_average[index], f[full_key][index])})

    result = {
        "status": "scored",
        "decision": "diagnostic_only",
        "script_sha256": digest(Path(__file__)),
        "protocol_sha256": digest(args.protocol),
        "pattern_receipt_sha256": digest(args.pattern_receipt),
        "cpu_receipt_sha256": digest(args.cpu_receipt),
        "gpu_sample_receipt_sha256": digest(args.gpu_sample_receipt),
        "gpu_full_receipt_sha256": digest(args.gpu_full_receipt),
        "source_sha256": cpu["source_sha256"], "geometry_sha256": cpu["geometry_sha256"],
        "per_sample_comparison_count": 48,
        "per_sample": rows,
        "limits": ["post-hoc development views", "not a quality ranking",
                   "not gradient or generalization evidence"],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": "scored", "per_sample_pairs": 48,
                      "cpu_capture_sha256": digest(args.cpu_receipt),
                      "gpu_capture_sha256": digest(args.gpu_sample_receipt),
                      "out": str(args.out)}))


if __name__ == "__main__":
    main()

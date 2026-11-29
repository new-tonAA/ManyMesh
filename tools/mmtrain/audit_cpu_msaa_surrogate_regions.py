#!/usr/bin/env python3
"""Post-hoc split of CPU/D3D12 pixel mismatch into interior and edge regions."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_erosion


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def metrics(x, y):
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    corr = float(np.corrcoef(x, y)[0, 1]) if x.size > 1 else None
    delta = x - y
    return {"pixels": int(x.size), "pearson": corr,
            "rmse": float(np.sqrt(np.mean(delta * delta))),
            "mean_signed_difference": float(np.mean(delta))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--cpu-old", type=Path, required=True)
    parser.add_argument("--cpu-fixed", type=Path, required=True)
    parser.add_argument("--gpu", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    paths = {"cpu_old": args.cpu_old, "cpu_fixed": args.cpu_fixed,
             "gpu": args.gpu}
    loaded = {}
    for name, receipt_path in paths.items():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        archive = receipt_path.with_suffix(".npz")
        if receipt.get("status") != "capture_complete":
            raise ValueError(f"Capture incomplete: {receipt_path}")
        if digest(archive) != receipt.get("capture_archive_sha256"):
            raise ValueError(f"Archive hash mismatch: {archive}")
        loaded[name] = (receipt, np.load(archive, allow_pickle=False))

    view_indices = tuple(loaded["gpu"][0]["view_indices"])
    if any(tuple(item[0]["view_indices"]) != view_indices for item in loaded.values()):
        raise ValueError("Capture view manifests differ")
    rows = []
    structure = np.ones((5, 5), dtype=bool)
    for arm in ("source", "candidate"):
        for view_index, view in enumerate(view_indices):
            g = loaded["gpu"][1][f"gpu_{arm}"][view_index].astype(np.float64)
            gmask = g > 0.01
            for version, key in (("old", "cpu_old"), ("emitter_fixed", "cpu_fixed")):
                c = loaded[key][1][f"cpu_{arm}"][view_index].astype(np.float64)
                cmask = c > 0.01
                intersection = cmask & gmask
                union = cmask | gmask
                interior = binary_erosion(intersection, structure=structure,
                                          border_value=0)
                edge = union & ~interior
                rows.append({
                    "arm": arm,
                    "version": version,
                    "view_index": view,
                    "mask_iou": float(np.count_nonzero(intersection) /
                                      max(np.count_nonzero(union), 1)),
                    "xor_fraction": float(np.count_nonzero(cmask ^ gmask) /
                                           max(np.count_nonzero(union), 1)),
                    "edge_fraction_of_union": float(np.count_nonzero(edge) /
                                                     max(np.count_nonzero(union), 1)),
                    "full_frame": metrics(c.ravel(), g.ravel()),
                    "common_interior": metrics(c[interior], g[interior]),
                })
    result = {
        "status": "posthoc_region_audit_complete",
        "protocol_sha256": digest(args.protocol),
        "script_sha256": digest(Path(__file__)),
        "capture_receipts": {name: {"path": str(path),
                                    "sha256": digest(path),
                                    "archive_sha256": item[0]["capture_archive_sha256"]}
                             for (name, path), item in zip(paths.items(), loaded.values())},
        "threshold": 0.01,
        "common_interior_erosion": "5x5 square; one binary erosion",
        "row_count": len(rows),
        "rows": rows,
        "limits": ["post-hoc descriptive partition", "not a quality metric",
                   "views and pixels are correlated", "does not validate gradients"],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    summaries = []
    for version in ("old", "emitter_fixed"):
        subset = [row for row in rows if row["version"] == version]
        summaries.append({
            "version": version,
            "median_iou": float(np.median([row["mask_iou"] for row in subset])),
            "median_full_rmse": float(np.median([row["full_frame"]["rmse"] for row in subset])),
            "median_interior_rmse": float(np.median([row["common_interior"]["rmse"] for row in subset])),
            "median_interior_pearson": float(np.median([row["common_interior"]["pearson"] for row in subset])),
            "median_edge_fraction": float(np.median([row["edge_fraction_of_union"] for row in subset])),
        })
    print(json.dumps({"status": result["status"], "summaries": summaries,
                      "out": str(args.out)}))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Derive a geometry-only coarse-scale policy from a sensitivity receipt.

The policy deliberately does not use asset names or face-count thresholds for
unseen assets.  It measures the fraction of source triangle area absent from
the pinned cluster2 cut, calibrates a conservative FLIP-per-area upper bound on
the declared calibration assets, and applies that bound to every asset in the
stock manifest.  This is a research proxy; it must be checked on held-out
renders before it can support a performance claim.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def load_obj(path):
    positions, faces = [], []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("v "):
            positions.append(tuple(float(value) for value in line.split()[1:4]))
        elif line.startswith("f "):
            tokens = line.split()[1:]
            if len(tokens) != 3:
                raise ValueError(f"non-triangle face at {path}:{line_number}")
            row = []
            for token in tokens:
                value = token.split("/")[0]
                if not value:
                    raise ValueError(f"invalid face at {path}:{line_number}")
                row.append(int(value) - 1)
            faces.append(row)
    positions = np.asarray(positions, dtype=np.float32)
    faces = np.asarray(faces, dtype=np.uint32)
    if positions.ndim != 2 or positions.shape[1] != 3 or not len(faces):
        raise ValueError(f"invalid mesh at {path}")
    center = (positions.min(axis=0) + positions.max(axis=0)) * 0.5
    positions -= center
    radius = float(np.linalg.norm(positions, axis=1).max())
    if not np.isfinite(radius) or radius <= 0:
        raise ValueError(f"invalid mesh radius at {path}")
    return positions / radius, faces


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def triangle_area_sum(vertices, faces):
    tri = vertices[np.asarray(faces, dtype=np.int64)]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    return float(0.5 * np.linalg.norm(cross, axis=1).sum())


def asset_feature(mesh_root, stock_root, asset):
    positions, source_faces = load_obj(mesh_root / asset / "input.obj")
    cluster_faces = np.load(stock_root / asset / "cluster-depth2.npy",
                            allow_pickle=False).reshape(-1, 3)
    source_area = triangle_area_sum(positions, source_faces)
    cluster_area = triangle_area_sum(positions, cluster_faces)
    if source_area <= 0 or cluster_area < 0:
        raise ValueError(f"invalid triangle area for {asset}")
    area_loss = max(0.0, 1.0 - cluster_area / source_area)
    return {
        "source_faces": int(len(source_faces)),
        "cluster2_faces": int(len(cluster_faces)),
        "source_area": source_area,
        "cluster2_area": cluster_area,
        "area_loss_fraction": area_loss,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--mesh-root", type=Path, required=True,
                        help="stock asset directory containing input.obj files")
    parser.add_argument("--stock", type=Path, required=True,
                        help="directory containing cluster-cuts.json and asset cuts")
    parser.add_argument("--calibration-assets", nargs="+", required=True)
    parser.add_argument("--heldout-assets", nargs="+", required=True)
    parser.add_argument("--absolute-threshold", type=float, required=True)
    parser.add_argument("--reference-scale", type=float, default=None)
    parser.add_argument("--scale-exponent", type=float, default=2.0)
    parser.add_argument("--cost-receipt", type=Path,
                        help="optional isolated receipt with measured GPU savings")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.absolute_threshold < 0 or args.scale_exponent <= 0:
        parser.error("threshold must be non-negative and exponent must be positive")

    receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
    rows = receipt["rows"]
    calibration = set(args.calibration_assets)
    heldout = set(args.heldout_assets)
    if calibration & heldout or not calibration <= set(rows):
        parser.error("calibration and held-out assets must be disjoint and present")
    stock = json.loads((args.stock / "cluster-cuts.json").read_text(encoding="utf-8"))
    assets = sorted(stock["assets"])
    features = {asset: asset_feature(args.mesh_root, args.stock, asset)
                for asset in assets}
    calibration_ratios = {}
    for asset in sorted(calibration):
        area_loss = features[asset]["area_loss_fraction"]
        if area_loss <= 0:
            raise ValueError(f"zero area loss prevents calibration for {asset}")
        calibration_ratios[asset] = float(rows[asset]["mean_ldr_flip"]) / area_loss
    # An upper envelope is conservative for unseen assets; it never trusts a
    # below-envelope calibration sample to make an unknown mesh coarser.
    risk_per_area = max(calibration_ratios.values())
    reference_scale = (float(receipt["scale"])
                       if args.reference_scale is None else args.reference_scale)
    predicted = {asset: risk_per_area * item["area_loss_fraction"]
                 for asset, item in features.items()}
    caps = {}
    for asset, risk in predicted.items():
        if risk <= args.absolute_threshold:
            cap = reference_scale
        else:
            cap = reference_scale * (args.absolute_threshold / risk) ** (1.0 / args.scale_exponent)
        caps[asset] = min(reference_scale, cap)
    cost_savings = None
    if args.cost_receipt is not None:
        cost_payload = json.loads(args.cost_receipt.read_text(encoding="utf-8"))
        cost_savings = {asset: float(min(view["estimated_gpu_saving_ms"]
                                         for view in row["views"]))
                        for asset, row in cost_payload["rows"].items()}
        if not set(cost_savings) <= set(assets):
            raise ValueError("cost receipt contains an unknown asset")
        for asset, saving in cost_savings.items():
            if saving <= 0:
                caps[asset] = 0.0
    result = {
        "status": "geometry_proxy_policy_derived",
        "receipt": {"path": str(args.receipt), "sha256": sha(args.receipt)},
        "stock": {"path": str(args.stock / "cluster-cuts.json"),
                   "sha256": sha(args.stock / "cluster-cuts.json")},
        "calibration_assets": sorted(calibration),
        "heldout_assets": sorted(heldout),
        "absolute_threshold": args.absolute_threshold,
        "reference_scale": reference_scale,
        "scale_exponent": args.scale_exponent,
        "calibration_flip_per_area": calibration_ratios,
        "risk_per_area_upper_bound": risk_per_area,
        "predicted_mean_ldr_flip": predicted,
        "features": features,
        "coarse_scale_max_by_asset": caps,
        "rule": "predict mean LDR-FLIP as area-loss fraction times the calibration upper envelope",
        "limitations": [
            "area loss is a geometric proxy, not a perceptual metric",
            "calibration receipt uses isolated fixed views",
            "held-out assets must be rendered before any quality or cost claim",
        ],
    }
    if cost_savings is not None:
        result["mean_estimated_gpu_saving_ms"] = cost_savings
        result["cost_rule"] = "retain coarse cap only when every isolated view has positive cluster2 GPU saving"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"],
                      "risk_per_area_upper_bound": risk_per_area,
                      "predicted_mean_ldr_flip": predicted,
                      "coarse_scale_max_by_asset": caps}, indent=2))


if __name__ == "__main__":
    main()

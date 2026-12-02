#!/usr/bin/env python3
"""Describe source-position reuse on the admitted BC-2 geometry."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from preflight_base_cut_seams import ROOT, digest, load_obj


def measure(path, expected_hash, source):
    if digest(path) != expected_hash:
        raise ValueError(f"Geometry hash mismatch: {path}")
    points, faces = load_obj(path)
    used = np.unique(points[np.unique(faces)], axis=0)
    distances, _ = source.query(used)
    eps = np.finfo(np.float32).eps
    return {"unique_positions": len(used), "within_epsilon": int(np.count_nonzero(distances <= eps)),
            "fraction_within_epsilon": float(np.mean(distances <= eps)),
            "nearest_source_p95": float(np.quantile(distances, 0.95))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry_receipt", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    prior_path = ROOT / "tools/mmtrain/operator_floor_decomposition_20261201.json"
    prior = json.loads(prior_path.read_text(encoding="utf-8"))
    receipt = json.loads(args.geometry_receipt.read_text(encoding="utf-8"))
    published = ROOT / "tools/mmtrain/base_cut_bc2_geometry_20261202.json"
    if receipt["status"] != "complete" or digest(args.geometry_receipt) != digest(published):
        raise ValueError("Expected the published BC-2 admission receipt")
    archived = {row["asset"]: row["geometry_inputs"] for row in prior["assets"]}
    results = []
    for row in receipt["assets"]:
        if row["status"] != "eligible":
            continue
        slug = row["asset"]
        ref = archived[slug]["reference_full"]
        ref_path = Path(ref["path"])
        if digest(ref_path) != ref["sha256"]:
            raise ValueError(f"Reference changed: {slug}")
        vertices, faces = load_obj(ref_path)
        source = cKDTree(vertices[np.unique(faces)])
        old = archived[slug]["manymesh_msaa4"]
        arms = {"manymesh": measure(Path(old["path"]), old["sha256"], source)}
        for arm in ("locked_qem", "quota_qem"):
            path = args.geometry_receipt.parent / slug / f"{arm}.obj"
            arms[arm] = measure(path, row["arms"][arm]["obj_sha256"], source)
        results.append({"asset": slug, "group": row["group"], "arms": arms})
        print(slug, flush=True)
    report = {"status": "complete", "geometry_receipt_sha256": digest(args.geometry_receipt),
              "archive_sha256": digest(prior_path), "script_sha256": digest(Path(__file__)),
              "normalized_distance_epsilon": float(np.finfo(np.float32).eps),
              "scope": "nearest source vertex, independent of collapse history",
              "assets": results}
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()

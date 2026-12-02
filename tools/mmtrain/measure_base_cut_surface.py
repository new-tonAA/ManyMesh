#!/usr/bin/env python3
"""Sample geometry distances for the BC-1 arms as a secondary diagnostic."""

import argparse
import importlib.metadata
import json
from pathlib import Path

from cluster_decoder_surface_quality import surface_metrics
from preflight_base_cut_seams import ROOT, digest, load_obj

SAMPLES = 100_000
SEED = 20261202


def checked_geometry(path, expected_hash, faces):
    if digest(path) != expected_hash:
        raise ValueError(f"Unexpected OBJ hash: {path}")
    geometry = load_obj(path)
    if len(geometry[1]) != faces:
        raise ValueError(f"Unexpected OBJ face count: {path}")
    return geometry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry_receipt", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    archive_path = ROOT / "tools/mmtrain/operator_floor_decomposition_20261201.json"
    archive = json.loads(archive_path.read_text(encoding="utf-8"))
    geometry = json.loads(args.geometry_receipt.read_text(encoding="utf-8"))
    if archive["status"] != "complete" or geometry["status"] != "complete":
        raise ValueError("Expected completed geometry inputs")
    archived_assets = {row["asset"]: row for row in archive["assets"]}
    rows = []
    for row in geometry["assets"]:
        slug = row["asset"]
        if row["status"] != "eligible":
            rows.append({"asset": slug, "status": row["status"]})
            continue
        baseline = archived_assets[slug]
        inputs = baseline["geometry_inputs"]
        if row["target_faces"] != baseline["candidate_faces"] or row["group"] != baseline["group"]:
            raise ValueError(f"Wrong face budget or group: {slug}")
        source = inputs["reference_full"]
        source_geometry = checked_geometry(Path(source["path"]), source["sha256"],
                                           baseline["source_faces"])
        folder = args.geometry_receipt.parent / slug
        arms = {arm: {"path": folder / f"{arm}.obj", "sha256": row["obj_sha256"][f"{arm}.obj"]}
                for arm in ("global_qem", "locked_qem")}
        for arm in ("manymesh", "qem", "meshoptimizer"):
            arms[f"archive_{arm}"] = inputs[f"{arm}_msaa4"]
        scores = {}
        for arm, item in arms.items():
            candidate = checked_geometry(Path(item["path"]), item["sha256"], row["target_faces"])
            scores[arm] = surface_metrics(source_geometry, candidate, SAMPLES, SEED)
        rows.append({"asset": slug, "status": "measured", "group": row["group"], "scores": scores})
        print(slug, flush=True)
    report = {"status": "complete", "geometry_receipt_sha256": digest(args.geometry_receipt),
              "archive_sha256": digest(archive_path), "script_sha256": digest(Path(__file__)),
              "metric_source_sha256": digest(Path(__file__).with_name("cluster_decoder_surface_quality.py")),
              "packages": {name: importlib.metadata.version(name) for name in ("numpy", "scipy")},
              "samples_per_direction": SAMPLES, "seed": SEED,
              "scope": "sample-to-sample distances in normalized source units and absolute normal dot",
              "assets": rows}
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Third-asset footprint distance check on rounded_cube (1,200 faces)."""

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "mmgeo"))

import probe_endpoint_refinement as pe
import probe_endpoint_second_asset as second
import probe_view_sphere_image_l2_exchange as vsie
from probe_footprint_distance_lod import image_metrics
from probe_footprint_distance_lod_monkey import render_smooth_chunked
from probe_refinement_support import require, sha256

ASSET = ROOT / "assets/models/rounded_cube/rounded_cube.obj"
RESULT = ROOT / "out/footprint-distance-lod-rounded-cube-v2-20261224.json"
TARGETS = (900, 750, 600, 450, 300, 225, 150, 112, 75, 56, 38, 28, 19)
LOD_GRID = 32
FRAME_SCALES = (0.25, 0.5, 0.75, 1.0)
LOD_DIRECTIONS = 8
PSNR_FLOOR = 30.0
XOR_FLOOR = 0.05


def main():
    start = time.perf_counter()
    require(not RESULT.exists(), "output receipt is create-only")
    source_pos, source_faces_list = second.read_obj(ASSET)
    source_faces = np.asarray(source_faces_list, dtype=np.int64)
    require(len(source_faces) == 1200 and len(source_pos) == 602, "rounded_cube fixture")
    rim = pe.audit(source_faces.tolist(), source_pos)
    raw = pe.generate(source_pos, source_faces, list(TARGETS))
    lods = {len(source_faces): dict(pos=source_pos, faces=source_faces.tolist())}
    rejected = []
    for target, response in zip(TARGETS, raw, strict=True):
        faces = np.asarray(response["indices"], dtype=np.int64).reshape(-1, 3).tolist()
        if len(faces) != response["outputTriangles"]:
            rejected.append(dict(target=target, reason="quota"))
            continue
        try:
            border = pe.audit(faces, source_pos)
        except AssertionError as exc:
            rejected.append(dict(target=target, reason=str(exc)))
            continue
        if border != rim:
            rejected.append(dict(target=target, reason="boundary"))
            continue
        lods[len(faces)] = dict(pos=source_pos, faces=faces)
        print("meshopt target", target, "actual", len(faces), flush=True)
    directions = vsie.fibonacci_directions(LOD_DIRECTIONS)
    rows = []
    by_scale = {}
    for frame_scale in FRAME_SCALES:
        source_image = render_smooth_chunked(
            source_pos, source_faces, source_pos, directions, LOD_GRID, frame_scale)
        coverage = float(np.mean(source_image > 0.0))
        projected_area = coverage * LOD_GRID * LOD_GRID
        for faces_count, mesh in sorted(lods.items(), reverse=True):
            image = source_image if faces_count == len(source_faces) else render_smooth_chunked(
                mesh["pos"], mesh["faces"], source_pos, directions, LOD_GRID,
                frame_scale)
            metrics = image_metrics(source_image, image)
            row = dict(frameScale=frame_scale, grid=LOD_GRID, faces=faces_count,
                       coverage=coverage, projectedArea=projected_area,
                       faceFootprintPx=projected_area / faces_count, **metrics)
            row["xorRelative"] = row["xor"] / max(coverage, 1e-9)
            rows.append(row)
        feasible = [row["faces"] for row in rows
                    if row["frameScale"] == frame_scale and
                    row["psnr"] >= PSNR_FLOOR and
                    row["xorRelative"] <= XOR_FLOOR and
                    row["faces"] < len(source_faces)]
        by_scale[str(frame_scale)] = min(feasible) if feasible else None
        print("cube scale", frame_scale, "projectedArea", round(projected_area, 1),
              "minBudget", by_scale[str(frame_scale)], flush=True)
    report = dict(
        scope="third asset rounded_cube; footprint distance LOD (smooth CPU proxy)",
        scriptSha256=sha256(Path(__file__)),
        asset=str(ASSET.relative_to(ROOT)),
        assetSha256=sha256(ASSET),
        settings=dict(targets=TARGETS, lodGrid=LOD_GRID,
                      frameScales=FRAME_SCALES, lodDirections=LOD_DIRECTIONS,
                      psnrFloor=PSNR_FLOOR, xorFloor=XOR_FLOOR),
        actualFaces=sorted(lods.keys(), reverse=True),
        rejected=rejected,
        distanceRows=rows,
        minBudgetByFrameScale=by_scale,
        runtimeSeconds=time.perf_counter() - start,
    )
    with RESULT.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps(dict(receipt=str(RESULT), actualFaces=report["actualFaces"],
                          rejected=rejected,
                          minBudgetByFrameScale=by_scale,
                          runtimeSeconds=round(report["runtimeSeconds"], 2)), indent=2))


if __name__ == "__main__":
    main()

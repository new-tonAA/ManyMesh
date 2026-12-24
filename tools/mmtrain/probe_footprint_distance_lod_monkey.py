#!/usr/bin/env python3
"""Second-asset check for footprint distance LOD and local tiny SR (Monkey)."""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "mmgeo"))

import probe_endpoint_refinement as pe
import probe_view_sphere_image_l2_exchange as vsie
from probe_footprint_distance_lod import (
    C0, C1, TinySR2, benchmark_cpu, bilinear_upsample, gradient_l1,
    image_metrics, vertex_normals,
)
from probe_refinement_support import require, sha256

CAPTURE = ROOT / "out/filter-real-candidates/monkey.json"
RESULT = ROOT / "out/footprint-distance-lod-monkey-20261224.json"
CHECKPOINT = ROOT / "out/footprint-distance-sr-monkey-tiny-20261224.pt"
TORUS_CHECKPOINT = ROOT / "out/footprint-distance-sr-tiny-20261224.pt"
SOURCE_FACES = 15744
BUDGETS = (15744, 7872, 3936, 1968, 984, 492)
LOD_GRID = 32
FRAME_SCALES = (0.25, 0.5, 0.75, 1.0)
LOD_DIRECTIONS = 8
SR_HI = 32
SR_LO = 16
SR_DIRECTIONS = 16
SR_BUDGETS = (15744, 3936, 984, 492)
SR_ITERATIONS = 600
SR_BATCH = 16
PSNR_FLOOR = 30.0
XOR_FLOOR = 0.05
SR_GAIN_DB = 0.5
CHUNK = 1024


def render_smooth_chunked(pos, faces, source_pos, directions, grid,
                          frame_scale=1.0, chunk=CHUNK):
    pos = np.asarray(pos, dtype=np.float64)
    faces = np.asarray(faces, dtype=np.int64)
    vn = vertex_normals(pos, faces)
    images = []
    for direction in directions:
        direction = np.asarray(direction, dtype=np.float64)
        right, up = vsie.view_basis(direction)
        ref_uv = np.stack([source_pos @ right, source_pos @ up], axis=1)
        low, high = ref_uv.min(axis=0), ref_uv.max(axis=0)
        center = 0.5 * (low + high)
        span = (high - low) / frame_scale
        span = max(float(span[0]), float(span[1]), 1e-12) * 1.04
        low = center - 0.5 * span
        high = center + 0.5 * span
        span = high - low
        xs = low[0] + (np.arange(grid) + 0.5) * span[0] / grid
        ys = low[1] + (np.arange(grid) + 0.5) * span[1] / grid
        px, py = np.meshgrid(xs, ys)
        px = px.ravel()
        py = py.ravel()
        pix_index = np.arange(len(px))
        uv = np.stack([pos @ right, pos @ up], axis=1)
        depth_v = pos @ direction
        best_depth = np.full(len(px), -np.inf)
        best_intensity = np.zeros(len(px))
        hit = np.zeros(len(px), dtype=bool)
        for start in range(0, len(faces), chunk):
            fc = faces[start:start + chunk]
            tri_uv = uv[fc]
            tri_depth = depth_v[fc]
            tri_normals = vn[fc]
            p0, p1, p2 = tri_uv[:, 0], tri_uv[:, 1], tri_uv[:, 2]
            e1 = p1 - p0
            e2 = p2 - p0
            denom = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
            valid = np.abs(denom) > 1e-14
            safe = np.where(valid, denom, 1.0)
            qx = px[None, :] - p0[:, 0, None]
            qy = py[None, :] - p0[:, 1, None]
            b1 = (qx * e2[:, 1, None] - qy * e2[:, 0, None]) / safe[:, None]
            b2 = (e1[:, 0, None] * qy - e1[:, 1, None] * qx) / safe[:, None]
            b0 = 1.0 - b1 - b2
            inside = (valid[:, None] & (b0 >= -1e-9) & (b1 >= -1e-9) &
                      (b2 >= -1e-9))
            depths = (b0 * tri_depth[:, 0, None] + b1 * tri_depth[:, 1, None] +
                      b2 * tri_depth[:, 2, None])
            masked = np.where(inside, depths, -np.inf)
            chunk_max = masked.max(axis=0)
            better = chunk_max > best_depth
            if not np.any(better):
                continue
            nx = (b0 * tri_normals[:, 0, 0, None] + b1 * tri_normals[:, 1, 0, None] +
                  b2 * tri_normals[:, 2, 0, None])
            ny = (b0 * tri_normals[:, 0, 1, None] + b1 * tri_normals[:, 1, 1, None] +
                  b2 * tri_normals[:, 2, 1, None])
            nz = (b0 * tri_normals[:, 0, 2, None] + b1 * tri_normals[:, 1, 2, None] +
                  b2 * tri_normals[:, 2, 2, None])
            nlength = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-15
            dot = (nx * direction[0] + ny * direction[1] +
                   nz * direction[2]) / nlength
            intensity = C0 + C1 * np.abs(dot)
            front = np.argmax(masked, axis=0)
            values = intensity[front, pix_index]
            best_intensity[better] = values[better]
            best_depth[better] = chunk_max[better]
            hit[better] = True
        images.append(np.where(hit, best_intensity, 0.0).reshape(grid, grid))
    return np.asarray(images, dtype=np.float64)


def build_meshopt_lods(source_pos, source_faces):
    rim = pe.audit(source_faces.tolist(), source_pos)
    raw = pe.generate(source_pos, source_faces, list(BUDGETS[1:]))
    lods = {len(source_faces): dict(pos=source_pos, faces=source_faces.tolist())}
    for target, response in zip(BUDGETS[1:], raw, strict=True):
        faces = np.asarray(response["indices"], dtype=np.int64).reshape(-1, 3).tolist()
        require(len(faces) == target and response["outputTriangles"] == target,
                "meshopt quota")
        require(pe.audit(faces, source_pos) == rim, "meshopt boundary audit")
        lods[len(faces)] = dict(pos=source_pos, faces=faces)
        print("meshopt target", target, "actual", len(faces), flush=True)
    return lods, rim


def distance_study(source_pos, source_faces, lods):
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
                       faceFootprintPx=projected_area / faces_count,
                       **metrics)
            row["xorRelative"] = row["xor"] / max(coverage, 1e-9)
            rows.append(row)
        feasible = [row["faces"] for row in rows
                    if row["frameScale"] == frame_scale and
                    row["psnr"] >= PSNR_FLOOR and
                    row["xorRelative"] <= XOR_FLOOR and
                    row["faces"] < len(source_faces)]
        by_scale[str(frame_scale)] = min(feasible) if feasible else None
        print("monkey scale", frame_scale, "projectedArea", round(projected_area, 1),
              "minBudget", by_scale[str(frame_scale)], flush=True)
    return rows, by_scale


def sr_study(source_pos, source_faces, lods):
    torch.manual_seed(20261224)
    rng = np.random.default_rng(20261224)
    directions = vsie.fibonacci_directions(SR_DIRECTIONS)
    train_indices = [i for i in range(SR_DIRECTIONS) if i % 4 != 0]
    val_indices = [i for i in range(SR_DIRECTIONS) if i % 4 == 0]
    source_hi = render_smooth_chunked(source_pos, source_faces, source_pos,
                                      directions, SR_HI)
    source_lo = render_smooth_chunked(source_pos, source_faces, source_pos,
                                      directions, SR_LO)
    low_by_budget = {}
    high_by_budget = {}
    for budget in SR_BUDGETS:
        mesh = lods[budget]
        low_by_budget[budget] = render_smooth_chunked(
            mesh["pos"], mesh["faces"], source_pos, directions, SR_LO)
        high_by_budget[budget] = render_smooth_chunked(
            mesh["pos"], mesh["faces"], source_pos, directions, SR_HI)

    def evaluate_models(model_list):
        out = {}
        with torch.no_grad():
            for budget in SR_BUDGETS:
                low_val = low_by_budget[budget][val_indices]
                high_val = source_hi[val_indices]
                bicubic = bilinear_upsample(low_val)
                native = high_by_budget[budget][val_indices]
                row = dict(bicubic=image_metrics(high_val, bicubic),
                           native=image_metrics(high_val, native))
                for name, model in model_list.items():
                    tiny = model(torch.from_numpy(low_val[:, None].astype(np.float32)))[:, 0].numpy()
                    row[name] = image_metrics(high_val, tiny)
                    row[name + "GainDb"] = row[name]["psnr"] - row["bicubic"]["psnr"]
                out[str(budget)] = row
        return out

    torus_model = TinySR2()
    torus_model.load_state_dict(torch.load(TORUS_CHECKPOINT, map_location="cpu"))
    torus_model.eval()
    cross = evaluate_models({"torusTiny": torus_model})

    pairs = []
    for budget in SR_BUDGETS:
        for index in train_indices:
            pairs.append((low_by_budget[budget][index], source_hi[index]))
    model = TinySR2()
    parameters = int(sum(p.numel() for p in model.parameters()))
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    train_start = time.perf_counter()
    for iteration in range(SR_ITERATIONS):
        batch = rng.integers(0, len(pairs), size=SR_BATCH)
        x = torch.from_numpy(np.stack([pairs[i][0] for i in batch], axis=0)[:, None].astype(np.float32))
        y = torch.from_numpy(np.stack([pairs[i][1] for i in batch], axis=0)[:, None].astype(np.float32))
        prediction = model(x)
        loss = F.l1_loss(prediction, y) + 0.1 * gradient_l1(prediction, y)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if (iteration + 1) % 100 == 0:
            print("monkey SR iter", iteration + 1, "loss", round(float(loss.detach()), 5),
                  flush=True)
    train_seconds = time.perf_counter() - train_start
    model.eval()
    in_asset = evaluate_models({"monkeyTiny": model})
    torch.save(model.state_dict(), CHECKPOINT)
    pure = {}
    with torch.no_grad():
        low_val = source_lo[val_indices]
        high_val = source_hi[val_indices]
        bicubic = bilinear_upsample(low_val)
        pure["bicubic"] = image_metrics(high_val, bicubic)
        for name, candidate in (("torusTiny", torus_model), ("monkeyTiny", model)):
            tiny = candidate(torch.from_numpy(low_val[:, None].astype(np.float32)))[:, 0].numpy()
            pure[name] = image_metrics(high_val, tiny)
            pure[name + "GainDb"] = pure[name]["psnr"] - pure["bicubic"]["psnr"]
    cpu_bench = dict(
        small=benchmark_cpu(model, SR_LO, SR_LO, threads=4),
        mobile=benchmark_cpu(model, 180, 320, threads=4),
        defaultThreads=benchmark_cpu(model, 180, 320, threads=14),
    )
    return dict(parameters=parameters, trainSeconds=train_seconds,
                trainPairs=len(pairs), validationViews=len(val_indices),
                crossAsset=cross, inAsset=in_asset, pureResolutionSR=pure,
                cpuBenchmark=cpu_bench)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distance-only", action="store_true")
    args = parser.parse_args()
    start = time.perf_counter()
    require(not RESULT.exists(), "output receipt is create-only")
    capture = json.loads(CAPTURE.read_text())
    unit = capture["units"][0]
    source_pos = np.asarray(unit["positions"], dtype=np.float64)
    source_faces = np.asarray(unit["triangles"], dtype=np.int64)
    require(len(source_faces) == SOURCE_FACES and len(source_pos) == 7958, "monkey fixture")
    lods, rim = build_meshopt_lods(source_pos, source_faces)
    rows, by_scale = distance_study(source_pos, source_faces, lods)
    if args.distance_only:
        for row in rows:
            print(row["frameScale"], row["faces"], round(row["psnr"], 3),
                  round(row["xor"], 4), round(row["xorRelative"], 3),
                  round(row["faceFootprintPx"], 2), flush=True)
        print("minBudgetByFrameScale", by_scale)
        return
    require(not CHECKPOINT.exists(), "monkey SR checkpoint is create-only")
    require(TORUS_CHECKPOINT.exists(), "torus SR checkpoint required")
    sr = sr_study(source_pos, source_faces, lods)
    non_none = [v for v in by_scale.values() if v is not None]
    footprint_ok = bool(len(non_none) >= 3 and
                        by_scale[str(FRAME_SCALES[0])] is not None and
                        by_scale[str(FRAME_SCALES[-1])] is not None and
                        by_scale[str(FRAME_SCALES[0])] <=
                        0.5 * by_scale[str(FRAME_SCALES[-1])])
    cross_gains = [row["torusTinyGainDb"] for row in sr["crossAsset"].values()]
    in_gains = [row["monkeyTinyGainDb"] for row in sr["inAsset"].values()]
    sr_ok = bool(sr["parameters"] <= 20000 and
                 sr["inAsset"]["3936"]["monkeyTinyGainDb"] >= SR_GAIN_DB)
    report = dict(
        scope="second asset (Monkey 15,744 faces); footprint distance LOD + tiny SR",
        scriptSha256=sha256(Path(__file__)),
        capture=str(CAPTURE.relative_to(ROOT)),
        captureSha256=sha256(CAPTURE),
        settings=dict(budgets=BUDGETS, lodGrid=LOD_GRID,
                      frameScales=FRAME_SCALES, lodDirections=LOD_DIRECTIONS,
                      srHigh=SR_HI, srLow=SR_LO, srDirections=SR_DIRECTIONS,
                      srBudgets=SR_BUDGETS, srIterations=SR_ITERATIONS,
                      srBatch=SR_BATCH, psnrFloor=PSNR_FLOOR,
                      xorFloor=XOR_FLOOR, srGainDb=SR_GAIN_DB),
        qemActualFaces=sorted(lods.keys(), reverse=True),
        distanceRows=rows,
        minBudgetByFrameScale=by_scale,
        footprintOk=footprint_ok,
        sr=sr,
        srOk=sr_ok,
        crossAssetGains=cross_gains,
        inAssetGains=in_gains,
        runtimeSeconds=time.perf_counter() - start,
    )
    with RESULT.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps(dict(
        receipt=str(RESULT),
        minBudgetByFrameScale=by_scale,
        footprintOk=footprint_ok,
        crossGains={k: round(v["torusTinyGainDb"], 3)
                    for k, v in sr["crossAsset"].items()},
        inAssetGains={k: round(v["monkeyTinyGainDb"], 3)
                      for k, v in sr["inAsset"].items()},
        pureGains={k: round(v, 3) for k, v in sr["pureResolutionSR"].items()
                   if k.endswith("GainDb")},
        parameters=sr["parameters"],
        trainSeconds=round(sr["trainSeconds"], 2),
        cpuBenchmark=sr["cpuBenchmark"],
        srOk=sr_ok,
        runtimeSeconds=round(report["runtimeSeconds"], 2),
    ), indent=2))


if __name__ == "__main__":
    main()

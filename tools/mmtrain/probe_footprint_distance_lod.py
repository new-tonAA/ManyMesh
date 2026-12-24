#!/usr/bin/env python3
"""Distance/footprint LOD and locally runnable tiny-SR prototype."""

import json
import math
import platform
import sys
import time
import argparse
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from skimage.metrics import structural_similarity

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "mmgeo"))

import probe_view_sphere_image_l2_exchange as vsie
from probe_refinement_support import require, sha256
from progressive_geometry_baseline import ProgressiveQEM

CAPTURE = ROOT / "out/filter-real-candidates/torus.json"
RESULT = ROOT / "out/footprint-distance-lod-20261224.json"
CHECKPOINT = ROOT / "out/footprint-distance-sr-tiny-20261224.pt"
LOD_GRID = 48
FRAME_SCALES = (0.25, 0.5, 0.75, 1.0)
BUDGETS = (1152, 576, 288, 144, 72, 36, 18)
LOD_DIRECTIONS = 8
SR_HI = 48
SR_LO = 24
SR_DIRECTIONS = 24
SR_BUDGETS = (1152, 288, 72, 18)
SR_ITERATIONS = 600
SR_BATCH = 16
SR_CHANNELS = 16
PSNR_FLOOR = 30.0
XOR_FLOOR = 0.05
SR_GAIN_DB = 0.5
C0 = 32.0 / 255.0
C1 = 223.0 / 255.0


def vertex_normals(pos, faces):
    faces = np.asarray(faces, dtype=np.int64)
    tri = np.asarray(pos, dtype=np.float64)[faces]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    normals = np.zeros_like(pos, dtype=np.float64)
    for corner in range(3):
        np.add.at(normals, faces[:, corner], cross)
    length = np.linalg.norm(normals, axis=1)
    valid = length > 1e-15
    normals[valid] /= length[valid, None]
    return normals


def render_smooth(pos, faces, source_pos, directions, grid, frame_scale=1.0):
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
        span = max(float(span[0]), float(span[1]), 1e-12)
        span *= 1.04
        low = center - 0.5 * span
        high = center + 0.5 * span
        span = high - low
        xs = low[0] + (np.arange(grid) + 0.5) * span[0] / grid
        ys = low[1] + (np.arange(grid) + 0.5) * span[1] / grid
        px, py = np.meshgrid(xs, ys)
        px = px.ravel()
        py = py.ravel()
        uv = np.stack([pos @ right, pos @ up], axis=1)[faces]
        depths_v = pos @ direction
        tri_depth = depths_v[faces]
        tri_normals = vn[faces]
        p0, p1, p2 = uv[:, 0], uv[:, 1], uv[:, 2]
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
        nx = (b0 * tri_normals[:, 0, 0, None] + b1 * tri_normals[:, 1, 0, None] +
              b2 * tri_normals[:, 2, 0, None])
        ny = (b0 * tri_normals[:, 0, 1, None] + b1 * tri_normals[:, 1, 1, None] +
              b2 * tri_normals[:, 2, 1, None])
        nz = (b0 * tri_normals[:, 0, 2, None] + b1 * tri_normals[:, 1, 2, None] +
              b2 * tri_normals[:, 2, 2, None])
        nlength = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-15
        dot = (nx * direction[0] + ny * direction[1] + nz * direction[2]) / nlength
        intensity = C0 + C1 * np.abs(dot)
        masked = np.where(inside, depths, -np.inf)
        front = np.argmax(masked, axis=0)
        hit = np.any(inside, axis=0)
        values = intensity[front, np.arange(len(px))]
        images.append(np.where(hit, values, 0.0).reshape(grid, grid))
    return np.asarray(images, dtype=np.float64)


def image_metrics(reference, candidate):
    diff = reference - candidate
    mse = float(np.mean(diff ** 2))
    psnr = float("inf") if mse <= 0.0 else float(-10.0 * math.log10(mse))
    xor = float(np.mean((reference > 0.0) != (candidate > 0.0)))
    ssim = float(np.mean([
        structural_similarity(reference[i], candidate[i], data_range=1.0)
        for i in range(len(reference))
    ]))
    return dict(mse=mse, psnr=psnr, xor=xor, ssim=ssim)


def build_lods(source_pos, source_faces):
    lods = {len(source_faces): dict(pos=source_pos, faces=source_faces.tolist())}
    solver = ProgressiveQEM(source_pos, source_faces)
    for target in BUDGETS[1:]:
        count = solver.advance(target)
        faces = [tuple(int(v) for v in tri)
                 for tri, alive in zip(solver.f, solver.alive) if alive]
        lods[count] = dict(pos=solver.p.copy(), faces=faces)
        print("QEM target", target, "actual", count, flush=True)
    return lods


def distance_footprint_study(source_pos, source_faces, lods, directions):
    rows = []
    for frame_scale in FRAME_SCALES:
        source_image = render_smooth(source_pos, source_faces, source_pos,
                                     directions, LOD_GRID, frame_scale)
        coverage = float(np.mean(source_image > 0.0))
        projected_area = coverage * LOD_GRID * LOD_GRID
        for faces_count, mesh in sorted(lods.items(), reverse=True):
            if faces_count == len(source_faces):
                image = source_image
            else:
                image = render_smooth(mesh["pos"], mesh["faces"], source_pos,
                                      directions, LOD_GRID, frame_scale)
            metrics = image_metrics(source_image, image)
            row = dict(frameScale=frame_scale, grid=LOD_GRID,
                       faces=faces_count, coverage=coverage,
                       projectedArea=projected_area,
                       faceFootprintPx=projected_area / faces_count,
                       **metrics)
            row["xorRelative"] = row["xor"] / max(coverage, 1e-9)
            rows.append(row)
        feasible = [row["faces"] for row in rows
                    if row["frameScale"] == frame_scale
                    and row["psnr"] >= PSNR_FLOOR
                    and row["xorRelative"] <= XOR_FLOOR
                    and row["faces"] < len(source_faces)]
        print("scale", frame_scale, "projectedArea", round(projected_area, 1),
              "minBudget", min(feasible) if feasible else None, flush=True)
    return rows


class TinySR2(nn.Module):
    def __init__(self, channels=SR_CHANNELS, scale=2):
        super().__init__()
        self.scale = scale
        self.shuffle = nn.PixelShuffle(scale)
        self.body = nn.Sequential(
            nn.Conv2d(1, channels, 3, padding=1), nn.ReLU(inplace=True),
            nn.Conv2d(channels, channels, 3, padding=1), nn.ReLU(inplace=True),
            nn.Conv2d(channels, scale * scale, 3, padding=1),
        )

    def forward(self, x):
        base = F.interpolate(x, scale_factor=self.scale, mode="bicubic",
                             align_corners=False)
        return (base + self.shuffle(self.body(x))).clamp(0.0, 1.0)


def bilinear_upsample(images):
    tensor = torch.from_numpy(np.asarray(images, dtype=np.float32))[:, None]
    up = F.interpolate(tensor, scale_factor=2, mode="bicubic", align_corners=False)
    return up[:, 0].clamp(0.0, 1.0).numpy()


def gradient_l1(prediction, target):
    dx_p = prediction[:, :, :, 1:] - prediction[:, :, :, :-1]
    dx_t = target[:, :, :, 1:] - target[:, :, :, :-1]
    dy_p = prediction[:, :, 1:, :] - prediction[:, :, :-1, :]
    dy_t = target[:, :, 1:, :] - target[:, :, :-1, :]
    return F.l1_loss(dx_p, dx_t) + F.l1_loss(dy_p, dy_t)


def train_tiny_sr(source_pos, source_faces, lods, source_dirs_hi, source_lo):
    torch.manual_seed(20261224)
    rng = np.random.default_rng(20261224)
    train_indices = [i for i in range(SR_DIRECTIONS) if i % 4 != 0]
    val_indices = [i for i in range(SR_DIRECTIONS) if i % 4 == 0]
    source_hi = render_smooth(source_pos, source_faces, source_pos,
                              source_dirs_hi, SR_HI)
    low_by_budget = {}
    high_by_budget = {}
    for budget in SR_BUDGETS:
        mesh = lods[budget]
        low_by_budget[budget] = render_smooth(
            mesh["pos"], mesh["faces"], source_pos, source_dirs_hi, SR_LO)
        high_by_budget[budget] = render_smooth(
            mesh["pos"], mesh["faces"], source_pos, source_dirs_hi, SR_HI)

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
            print("SR iter", iteration + 1, "loss", round(float(loss.detach()), 5),
                  flush=True)
    train_seconds = time.perf_counter() - train_start
    model.eval()
    results = {}
    with torch.no_grad():
        for budget in SR_BUDGETS:
            low_val = low_by_budget[budget][val_indices]
            high_val = source_hi[val_indices]
            bicubic = bilinear_upsample(low_val)
            tiny = model(torch.from_numpy(low_val[:, None].astype(np.float32)))[:, 0].numpy()
            native = high_by_budget[budget][val_indices]
            results[str(budget)] = dict(
                bicubic=image_metrics(high_val, bicubic),
                tiny=image_metrics(high_val, tiny),
                native=image_metrics(high_val, native),
                tinyGainDb=image_metrics(high_val, tiny)["psnr"] -
                           image_metrics(high_val, bicubic)["psnr"],
            )
    return dict(model=model, parameters=parameters, trainSeconds=train_seconds,
                trainPairs=len(pairs), validationViews=len(val_indices),
                results=results, lowByBudget=low_by_budget,
                highByBudget=high_by_budget, sourceHi=source_hi,
                sourceLo=source_lo)


def benchmark_cpu(model, input_height, input_width, threads, repeats=20):
    previous = torch.get_num_threads()
    torch.set_num_threads(threads)
    tensor = torch.randn(1, 1, input_height, input_width)
    model.eval()
    with torch.no_grad():
        for _ in range(3):
            model(tensor)
        samples = []
        for _ in range(repeats):
            start = time.perf_counter()
            model(tensor)
            samples.append((time.perf_counter() - start) * 1000.0)
    torch.set_num_threads(previous)
    return dict(threads=threads, input=[input_height, input_width],
                medianMs=float(np.median(samples)),
                p95Ms=float(np.percentile(samples, 95)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distance-only", action="store_true")
    args = parser.parse_args()
    start = time.perf_counter()
    require(not RESULT.exists() and not CHECKPOINT.exists(),
            "output receipt and checkpoint are create-only")
    capture = json.loads(CAPTURE.read_text())
    unit = capture["units"][0]
    source_pos = np.asarray(unit["positions"], dtype=np.float64)
    source_faces = np.asarray(unit["triangles"], dtype=np.int64)
    require(len(source_faces) == 1152 and len(source_pos) == 576, "torus fixture")
    lods = build_lods(source_pos, source_faces)
    lod_directions = vsie.fibonacci_directions(LOD_DIRECTIONS)
    distance_rows = distance_footprint_study(source_pos, source_faces, lods,
                                             lod_directions)
    by_grid = {}
    by_frame_scale = {}
    for frame_scale in FRAME_SCALES:
        feasible = [row["faces"] for row in distance_rows
                    if row["frameScale"] == frame_scale
                    and row["psnr"] >= PSNR_FLOOR
                    and row["xorRelative"] <= XOR_FLOOR
                    and row["faces"] < len(source_faces)]
        by_frame_scale[str(frame_scale)] = min(feasible) if feasible else None
    if args.distance_only:
        for row in distance_rows:
            print(row["frameScale"], row["faces"], round(row["psnr"], 3),
                  round(row["xor"], 4), round(row["xorRelative"], 3),
                  round(row["faceFootprintPx"], 2),
                  flush=True)
        print("minBudgetByFrameScale", by_frame_scale)
        return
    sr_directions = vsie.fibonacci_directions(SR_DIRECTIONS)
    # The source reference at the low resolution is only used for the pure operator
    # floor check; SR training targets the high-resolution source render.
    source_lo = render_smooth(source_pos, source_faces, source_pos,
                              sr_directions, SR_LO)
    sr = train_tiny_sr(source_pos, source_faces, lods, sr_directions, source_lo)
    checkpoint = sr["model"].state_dict()
    torch.save(checkpoint, CHECKPOINT)
    model = sr["model"]
    cpu_bench = dict(
        small=benchmark_cpu(model, SR_LO, SR_LO, threads=4),
        mobile=benchmark_cpu(model, 180, 320, threads=4),
        defaultThreads=benchmark_cpu(model, 180, 320, threads=14),
    )
    # Pure 2x resolution operator comparison (source mesh low -> source high).
    with torch.no_grad():
        low_source = source_lo[[i for i in range(SR_DIRECTIONS) if i % 4 == 0]]
        high_source = render_smooth(source_pos, source_faces, source_pos,
                                    sr_directions, SR_HI)[
            [i for i in range(SR_DIRECTIONS) if i % 4 == 0]]
        bicubic_source = bilinear_upsample(low_source)
        tiny_source = model(torch.from_numpy(low_source[:, None].astype(np.float32)))[:, 0].numpy()
        pure_sr = dict(
            bicubic=image_metrics(high_source, bicubic_source),
            tiny=image_metrics(high_source, tiny_source),
            tinyGainDb=image_metrics(high_source, tiny_source)["psnr"] -
                       image_metrics(high_source, bicubic_source)["psnr"],
        )
    sr_gains = [row["tinyGainDb"] for row in sr["results"].values()]
    sr_ok = bool(sr["parameters"] <= 20000 and
                 sr["results"]["1152"]["tinyGainDb"] >= SR_GAIN_DB)
    joint_gains = [sr["results"][str(b)]["tinyGainDb"] for b in SR_BUDGETS if b < 1152]
    joint_ok = bool(max(joint_gains) >= SR_GAIN_DB and
                    min(joint_gains) >= -0.1)
    non_none = [v for v in by_frame_scale.values() if v is not None]
    footprint_ok = bool(len(non_none) >= 3 and
                        by_frame_scale[str(FRAME_SCALES[0])] is not None and
                        by_frame_scale[str(FRAME_SCALES[-1])] is not None and
                        by_frame_scale[str(FRAME_SCALES[0])] <=
                        0.5 * by_frame_scale[str(FRAME_SCALES[-1])])
    report = dict(
        scope="exposed torus; CPU footprint/distance LOD and tiny-SR prototype",
        candidateCard="tools/mmtrain/FOOTPRINT_ADAPTIVE_DISTANCE_SR_CANDIDATE_CARD_20261224.md",
        cardSha256=sha256(HERE / "FOOTPRINT_ADAPTIVE_DISTANCE_SR_CANDIDATE_CARD_20261224.md"),
        scriptSha256=sha256(Path(__file__)),
        capture=str(CAPTURE.relative_to(ROOT)),
        captureSha256=sha256(CAPTURE),
        settings=dict(lodGrid=LOD_GRID, frameScales=FRAME_SCALES, budgets=BUDGETS,
                      lodDirections=LOD_DIRECTIONS, srHigh=SR_HI, srLow=SR_LO,
                      srDirections=SR_DIRECTIONS, srBudgets=SR_BUDGETS,
                      srIterations=SR_ITERATIONS, srBatch=SR_BATCH,
                      srChannels=SR_CHANNELS, psnrFloor=PSNR_FLOOR,
                      xorFloor=XOR_FLOOR, srGainDb=SR_GAIN_DB),
        qemActualFaces=sorted(lods.keys(), reverse=True),
        distanceRows=distance_rows,
        minBudgetByFrameScale=by_frame_scale,
        footprintOk=footprint_ok,
        sr=dict(parameters=sr["parameters"], trainSeconds=sr["trainSeconds"],
                trainPairs=sr["trainPairs"], validationViews=sr["validationViews"],
                results=sr["results"], pureResolutionSR=pure_sr,
                cpuBenchmark=cpu_bench, checkpoint=str(CHECKPOINT.relative_to(ROOT))),
        srOk=sr_ok,
        jointOk=joint_ok,
        runtimeSeconds=time.perf_counter() - start,
        platform=dict(python=platform.python_version(), numpy=np.__version__,
                      torch=torch.__version__, system=platform.platform()),
    )
    with RESULT.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps({
        "receipt": str(RESULT),
        "minBudgetByFrameScale": by_frame_scale,
        "footprintOk": footprint_ok,
        "srParameters": sr["parameters"],
        "srTrainSeconds": round(sr["trainSeconds"], 2),
        "srGains": {k: round(v["tinyGainDb"], 3) for k, v in sr["results"].items()},
        "pureSRGain": round(pure_sr["tinyGainDb"], 3),
        "cpuBenchmark": cpu_bench,
        "srOk": sr_ok,
        "jointOk": joint_ok,
        "runtimeSeconds": round(report["runtimeSeconds"], 2),
    }, indent=2))


if __name__ == "__main__":
    main()

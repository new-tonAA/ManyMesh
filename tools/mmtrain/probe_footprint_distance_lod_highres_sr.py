#!/usr/bin/env python3
"""Higher-resolution near-field SR on torus with FSR1 and bicubic controls."""

import json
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

import fsr1_mobile_torch as fsr1
import probe_view_sphere_image_l2_exchange as vsie
from probe_footprint_distance_lod import (
    TinySR2, benchmark_cpu, bilinear_upsample, build_lods, gradient_l1,
    image_metrics,
)
from probe_footprint_distance_lod_monkey import render_smooth_chunked
from probe_refinement_support import require, sha256

CAPTURE = ROOT / "out/filter-real-candidates/torus.json"
RESULT = ROOT / "out/footprint-distance-highres-sr-20261224.json"
CHECKPOINT = ROOT / "out/footprint-distance-sr-highres-torus-20261224.pt"
SR_HI = 64
SR_LO = 32
SR_DIRECTIONS = 16
SR_BUDGETS = (1152, 288, 72)
SR_ITERATIONS = 600
SR_BATCH = 16
SR_GAIN_DB = 0.5


def fsr1_upsample(images):
    outputs = []
    for image in images:
        rgb = np.repeat(image[..., None], 3, axis=2).astype(np.float32)
        with torch.no_grad():
            up = fsr1.fsr1_mobile(torch.from_numpy(rgb))
        outputs.append(up.clamp(0.0, 1.0).mean(dim=2).numpy())
    return np.asarray(outputs, dtype=np.float64)


def main():
    start = time.perf_counter()
    require(not RESULT.exists() and not CHECKPOINT.exists(),
            "output receipt and checkpoint are create-only")
    capture = json.loads(CAPTURE.read_text())
    unit = capture["units"][0]
    source_pos = np.asarray(unit["positions"], dtype=np.float64)
    source_faces = np.asarray(unit["triangles"], dtype=np.int64)
    require(len(source_faces) == 1152 and len(source_pos) == 576, "torus fixture")
    lods = build_lods(source_pos, source_faces)
    require(all(b in lods for b in SR_BUDGETS), "SR budgets")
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
        print("rendered budget", budget, flush=True)

    rng = np.random.default_rng(20261224)
    torch.manual_seed(20261224)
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
    torch.save(model.state_dict(), CHECKPOINT)
    results = {}
    with torch.no_grad():
        for budget in SR_BUDGETS:
            low_val = low_by_budget[budget][val_indices]
            high_val = source_hi[val_indices]
            bicubic = bilinear_upsample(low_val)
            fsr = fsr1_upsample(low_val)
            tiny = model(torch.from_numpy(low_val[:, None].astype(np.float32)))[:, 0].numpy()
            native = high_by_budget[budget][val_indices]
            results[str(budget)] = dict(
                bicubic=image_metrics(high_val, bicubic),
                fsr1=image_metrics(high_val, fsr),
                tiny=image_metrics(high_val, tiny),
                native=image_metrics(high_val, native),
                tinyGainDb=image_metrics(high_val, tiny)["psnr"] -
                           image_metrics(high_val, bicubic)["psnr"],
                tinyVsFsrDb=image_metrics(high_val, tiny)["psnr"] -
                            image_metrics(high_val, fsr)["psnr"],
            )
    pure = {}
    with torch.no_grad():
        low_val = source_lo[val_indices]
        high_val = source_hi[val_indices]
        bicubic = bilinear_upsample(low_val)
        fsr = fsr1_upsample(low_val)
        tiny = model(torch.from_numpy(low_val[:, None].astype(np.float32)))[:, 0].numpy()
        pure = dict(
            bicubic=image_metrics(high_val, bicubic),
            fsr1=image_metrics(high_val, fsr),
            tiny=image_metrics(high_val, tiny),
            tinyGainDb=image_metrics(high_val, tiny)["psnr"] -
                       image_metrics(high_val, bicubic)["psnr"],
            tinyVsFsrDb=image_metrics(high_val, tiny)["psnr"] -
                        image_metrics(high_val, fsr)["psnr"],
        )
    cpu_bench = dict(
        small=benchmark_cpu(model, SR_LO, SR_LO, threads=4),
        mobile=benchmark_cpu(model, 180, 320, threads=4),
        defaultThreads=benchmark_cpu(model, 180, 320, threads=14),
    )
    fsr_start = time.perf_counter()
    dummy = torch.rand(180, 320, 3)
    with torch.no_grad():
        fsr1.fsr1_mobile(dummy)
    fsr_ms = (time.perf_counter() - fsr_start) * 1000.0
    gains = [row["tinyGainDb"] for row in results.values()]
    sr_ok = bool(parameters <= 20000 and
                 pure["tinyGainDb"] >= SR_GAIN_DB and
                 pure["tinyVsFsrDb"] >= 0.0)
    report = dict(
        scope="exposed torus 32->64 near-field SR with FSR1/bicubic controls",
        scriptSha256=sha256(Path(__file__)),
        capture=str(CAPTURE.relative_to(ROOT)),
        captureSha256=sha256(CAPTURE),
        settings=dict(srHigh=SR_HI, srLow=SR_LO, srDirections=SR_DIRECTIONS,
                      srBudgets=SR_BUDGETS, srIterations=SR_ITERATIONS,
                      srBatch=SR_BATCH, srGainDb=SR_GAIN_DB),
        results=results,
        pureResolutionSR=pure,
        parameters=parameters,
        trainSeconds=train_seconds,
        cpuBenchmark=cpu_bench,
        fsr1Cpu360pMs=fsr_ms,
        srOk=sr_ok,
        runtimeSeconds=time.perf_counter() - start,
    )
    with RESULT.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps(dict(
        receipt=str(RESULT),
        parameters=parameters,
        trainSeconds=round(train_seconds, 2),
        pureGains=dict(tinyGainDb=round(pure["tinyGainDb"], 3),
                       tinyVsFsrDb=round(pure["tinyVsFsrDb"], 3),
                       bicubic=round(pure["bicubic"]["psnr"], 3),
                       fsr1=round(pure["fsr1"]["psnr"], 3),
                       tiny=round(pure["tiny"]["psnr"], 3)),
        budgetGains={k: dict(tinyGainDb=round(v["tinyGainDb"], 3),
                             tinyVsFsrDb=round(v["tinyVsFsrDb"], 3))
                     for k, v in results.items()},
        cpuBenchmark=cpu_bench,
        fsr1Cpu360pMs=round(fsr_ms, 2),
        srOk=sr_ok,
        runtimeSeconds=round(report["runtimeSeconds"], 2),
    ), indent=2))


if __name__ == "__main__":
    main()

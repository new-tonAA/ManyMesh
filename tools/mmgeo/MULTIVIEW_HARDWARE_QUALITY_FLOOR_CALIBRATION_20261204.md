# Multi-view hardware quality-floor calibration — 2026-12-04

## Scope

This is the first hardware receipt for the worst-view quality-floor protocol.
It uses the existing pirate development mesh only to validate the measurement
path; it is not held-out evidence and does not advance the candidate.

- Adapter: Intel(R) Iris(R) Xe Graphics, D3D12, driver `31.0.101.4502`.
- Raster: 256×256 grayscale MSAA4, three batches of 16 timestamped frames.
- Eyes: `(1.3, 0.55, 2.8)`, `(-1.3, 0.55, 2.8)`, and `(0.0, 1.4, 2.8)`.
- Reference: the 5,010-face source PLY, rendered independently at each eye.
- Candidate pair: the existing 2,756-face ManyMesh ratio-0.55 cut and a
  same-face pinned meshoptimizer cut.
- Metrics: PSNR, SSIM, achromatic LDR-FLIP, silhouette XOR, GPU p50 and p95.

## Result

| Mesh | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Worst FLIP | Worst silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| ManyMesh ratio 0.55 | 2,756 | 31.3629 dB | 30.4047 dB | 0.986224 | 0.014755 | 0.3265% | 0.11784 |
| meshoptimizer | 2,756 | **45.6920 dB** | **45.0192 dB** | **0.999033** | **0.002460** | **0.0137%** | 0.11766 |

The current ratio cut is therefore rejected by the multi-view floor: its
quality gap is 14.33 dB in the mean and 14.61 dB at the worst view, while
the median GPU times are effectively equal. This is a stronger, three-view
reconfirmation of the earlier single-view negative control. It closes the
ratio candidate under this protocol; it does not test the new selector with a
new hierarchy or measured per-node receipts.

## Reproduction

```powershell
python tools/mmgeo/bench_multiview_quality_floor_gpu.py `
  --candidate source=out/selector-threshold-cuts-20261204/source.ply `
  --candidate mmgeo=out/selector-threshold-cuts-20261204/selected_ratio_0.55.ply `
  --candidate meshopt=out/selector-threshold-cuts-20261204/meshopt_2756.ply `
  --output out/selector-threshold-cuts-20261204/multiview_hardware.json
```

| Artifact | SHA-256 |
|---|---|
| Multiview benchmark script | `CA747FD3BFF425C0EEBDC07B65BA0C7967BB523934D06C8AE40FAB7DEF14C6A9` |
| WGPU harness after camera-update support | `7C89A665D1DFC19684586518DED7DDF2912096B976E2C80783787BAABE7FDE30` |
| Hardware receipt | `76D4D6EFD3DD02DB4A67BD7171154E62B6C253EB188DB1F8E2E504939F2E9C05` |

## Limits and next gate

The result is one reused asset, three views, and a desktop integrated GPU. It
does not establish a phone result, a complete-frame-time result, or a
SIGGRAPH contribution. The next valid experiment must feed per-view measured
quality and complete-cost receipts from an untouched asset set into the new
worst-view selector. If no legal cut survives that floor with lower cost, the
single active performance line closes.

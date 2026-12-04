# Fixed-topology projective fitting: hardware screen

Date: 2026-12-04

## Decision

This is a development control, not a new active branch. Fitting the vertices of
a stock meshoptimizer cut with the existing CPU projective-RGB optimizer gives a
small same-face image-quality signal, but it does **not** recover the quality of
a higher-face cut at a lower cost. It therefore does not yet support a
SIGGRAPH-ready performance claim. Keep the single active research line as the
quality-constrained cost-aware selector; do not add a fitting branch or change
the renderer/API/`.mmb` format.

## Frozen protocol

- Inputs: the existing `chinese_armchair` and `chinese_cabinet` development
  assets; the source mesh is the reference and the initial candidate is an
  unmodified meshoptimizer cut.
- Topology: fixed during fitting; only vertex positions move, with a 0.012
  displacement limit. The optimizer used 16 training views, 24 held-out views,
  96x96 CPU Mitsuba/LLVM renders, 4 spp for training, 16 spp for scoring, and
  at most eight iterations.
- Hardware check: three fixed views at 256x256 on Intel Iris Xe/D3D12. The
  reported GPU time is the offscreen mesh pass, not complete application frame
  time. Metrics are PSNR, SSIM, LDR-FLIP, and silhouette XOR.
- The fitter and all inputs are hash-pinned in the JSON receipts. The runner is
  [`fit_fixed_lod_asset_probe.py`](fit_fixed_lod_asset_probe.py).

## CPU feasibility signal

The fixed-topology fit improved the CPU proxy at every armchair budget and at
the lower cabinet budget; the 7,050-face cabinet result had only a small FLIP
improvement and a 0.028 dB PSNR loss. This is useful as a feasibility signal,
not as a held-out result.

| asset / faces | PSNR delta (dB) | SSIM delta | FLIP delta |
| --- | ---: | ---: | ---: |
| armchair / 699 | +0.559 | +0.001169 | -0.000879 |
| armchair / 937 | +0.667 | +0.001019 | -0.000863 |
| armchair / 1,203 | +0.182 | +0.000054 | -0.000456 |
| cabinet / 5,484 | +0.065 | +0.000063 | -0.000049 |
| cabinet / 7,050 | -0.028 | -0.000034 | -0.000027 |

## Iris Xe result

The hardware result preserves the same-face signal on armchair, but not enough
to make the lower-face cut competitive with the higher-face baseline:

| armchair cut | faces | p50 GPU ms | mean PSNR | mean SSIM | mean FLIP | silhouette XOR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| meshoptimizer | 699 | 0.122760 | 34.5140 | 0.991212 | 0.012330 | 0.0020854 |
| fitted | 699 | 0.123073 | 34.7099 | 0.991371 | 0.011571 | 0.0020803 |
| meshoptimizer | 937 | 0.124635 | 37.0536 | 0.994753 | 0.010300 | 0.0013529 |
| fitted | 937 | 0.124479 | 36.9686 | 0.994637 | 0.009673 | 0.0013173 |

At 699 faces, fitting reduces mean FLIP by 0.000759 and GPU time is 0.25%
higher, but it remains 2.344 dB below the unfit 937-face cut and has 12.3%
higher FLIP. The 937-face fit improves FLIP and silhouette slightly while
losing 0.085 dB PSNR. On cabinet, the 5,484-face fitted and unfit renders were
numerically identical at this raster resolution; at 7,050 faces they were also
effectively identical (fitted p50 0.165807 ms versus 0.166536 ms, with a
negligible PSNR/FLIP regression).

## Limits and next decision

These are reused development assets, three hardware views, and a CPU fitting
proxy. There is no phone, CUDA, MSAA/upscaler, complete-frame timing, or
held-out confirmation-set result. The result does not establish novelty over
image-driven simplification or differentiable mesh fitting. A future fitting
study would only be justified after a pre-registered held-out test shows that a
fitted lower-face cut reaches the higher-face meshoptimizer quality floor at a
measured equal-or-lower complete cost. Until then, the performance-first
selector remains the sole active algorithmic line.

Receipts: `fixed_lod_fit_699.json`, `fixed_lod_fit_937.json`,
`fixed_lod_fit_1203.json`, `fixed_lod_fit_5484.json`,
`fixed_lod_fit_7050.json`, `fitted_699_hardware.json`,
`fitted_hardware.json` (under the corresponding `out/` directories).

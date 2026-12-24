# Footprint-adaptive distance LOD + tiny learned SR: CPU prototype (2026-12-24)

**Decision.** This first user-directed prototype passes the initial CPU/proxy
checks on the exposed torus. Distance-scaled framing shows that a far object
(frame scale 0.25, projected silhouette `55.8` px^2) meets the frozen
`PSNR >= 30 dB` and `relative XOR <= 5%` margin at `288` faces, while the near
view (scale 1.0, `861.2` px^2) needs `576` faces: a `2x` face reduction at
far distance, with the far `288`-face triangles already at `0.19` px^2 mean
projected footprint (subpixel). A locally trained `3,060`-parameter 2x SR
network improves held-out-view bicubic upscaling by `+0.40` to `+1.85 dB` and
runs on CPU in `8.8 ms` per 320x180 -> 640x360 frame on 4 threads. This opens
the footprint/distance + tiny-SR direction for a second-asset, material, and
hardware follow-up; it is **not** a cleared SIGGRAPH method or a mobile claim.

## Setup

- Fixture: `out/filter-real-candidates/torus.json`, 576 vertices, 1,152
  smooth-shaded source faces; developed on one exposed asset.
- Renderer: CPU reference rasterizer with area-weighted vertex normals and
  interpolated smooth shading `C0 + C1 |n . v|` (matching the repository's
  grayscale proxy convention, not Filament hardware shading), 48x48 output,
  Fibonacci view directions.
- Distance simulation: fixed 48x48 output frame; the object fills frame scale
  `0.25`, `0.5`, `0.75`, `1.0` (object pixel span proportional to scale; this
  emulates camera distance at fixed output resolution).
- Geometry budgets: `ProgressiveQEM` ladder at exact `1152, 576, 288, 144, 72,
  36, 18` faces (all reached exactly; no topology/fold failure in the
  prototype).
- Near-field SR data: output `48x48`, internal render `24x24`, 24 Fibonacci
  directions split 18 train / 6 validation; budgets `1152, 288, 72, 18`;
  targets are high-resolution source renders; input is the low-resolution
  render of the budget mesh. Network: 3x3 conv stack (16 channels) +
  PixelShuffle(2) residual over a bicubic base; `3,060` parameters; 600
  iterations, batch 16, L1 + 0.1 gradient L1 loss. Training time `12.4 s` on
  local CPU.

## Distance / footprint results

`xorRelative = XOR / source coverage`; the predeclared floors were
`PSNR >= 30 dB` and `xorRelative <= 0.05` with `faces < 1152`.

| Frame scale | Source projected px | Faces | PSNR (dB) | relative XOR | Mean face footprint (px^2) |
|---:|---:|---:|---:|---:|---:|
| 0.25 (far) | 55.8 | 576 | 47.86 | 0.007 | 0.10 |
| 0.25 | 55.8 | 288 | 40.02 | 0.034 | 0.19 |
| 0.25 | 55.8 | 72 | 30.49 | 0.114 | 0.77 |
| 1.00 (near) | 861.2 | 576 | 36.42 | 0.006 | 1.50 |
| 1.00 | 861.2 | 288 | 28.92 | 0.027 | 2.99 |
| 1.00 | 861.2 | 72 | 19.14 | 0.098 | 11.96 |

Minimum budgets meeting both frozen floors: `288` at scales `0.25/0.5/0.75`,
and `576` at scale `1.0`; the far/near ratio is `0.50`. The far object's
`288`-face mean footprint is `0.19` px^2 (well below one pixel), supporting the
subpixel premise. The face reduction is smaller than a pure `1/d^2` law because
coarse shape/curvature and normal error dominate before the subpixel plateau;
this is an empirical observation, not a universal constant.

## Tiny SR results (near view, 48x48 output from 24x24 render)

Scores are against the high-resolution source render on the six held-out
directions, averaged over views.

| Face budget | Bicubic PSNR | Tiny PSNR | Gain | Bicubic / Tiny XOR | Native-res PSNR |
|---:|---:|---:|---:|---|---:|
| 1152 (source) | 26.066 | 27.406 | +1.339 dB | 0.1126 / 0.0345 | infinite |
| 288 | 25.475 | 27.328 | +1.853 dB | 0.1121 / 0.0328 | 29.040 |
| 72 | 20.035 | 21.147 | +1.112 dB | 0.1110 / 0.0386 | 19.828 |
| 18 | 9.416 | 9.820 | +0.404 dB | 0.2039 / 0.1947 | 9.269 |

The `1152` row is pure 2x resolution reconstruction (SSIM `0.9365 -> 0.9593`,
XOR `11.26% -> 3.45%`). At `288` faces, tiny SR improves over bicubic
(`+1.85 dB`) and remains `1.71 dB` below native-resolution rendering at the
same budget. At `72` and `18` faces, low-resolution + tiny SR slightly exceeds
native-resolution PSNR, but absolute quality is already poor (`<22 dB`); this
is a learned-prior effect at very coarse geometry, not a replacement for
adequate faces.

## Local CPU feasibility

- Parameters: `3,060` (well within a tiny mobile-style budget; no CUDA used).
- Training: `12.4 s` CPU, 600 iterations, 18 train / 6 validation views.
- Inference (PyTorch CPU): `24x24 -> 48x48`, 4 threads: median `0.82 ms`
  (p95 `1.05 ms`); `320x180 -> 640x360`, 4 threads: median `8.79 ms`
  (p95 `10.95 ms`), 14 threads: median `5.56 ms` (p95 `6.86 ms`).
- These are local CPU proxy timings; no phone, Vulkan/Metal, power, or
  complete-frame measurement exists.

## Gates and limits

Prototype gates in the receipt: `footprintOk = true`, `srOk = true`,
`jointOk = true` for the frozen margins above. This is a feasibility result,
not a SIGGRAPH method clearance. Current limits:

- One exposed torus fixture; SR train and validation share the same asset
  (view split only), so cross-asset transfer is unverified (prior repository
  evidence found cross-asset tiny-SR gains around `+0.15 dB`).
- CPU smooth-shading proxy, no textures/materials/shadows, no Filament GPU
  hardware timing, no phone, no complete-cost accounting.
- Distance is emulated by scaling the object in a fixed output frame, not by
  perspective camera calibration; only QEM budgets are tested, not meshopt
  or cluster DAG cuts.
- No depth/normal/coverage conditioning or temporal accumulation is included.

Next gate: add a second exposed asset and material/texture rendering, compare
against meshopt and native-resolution LOD at equal output resolution and equal
quality, then measure complete hardware cost before any claim. Do not tune
this torus-only configuration post hoc.

Receipt: `out/footprint-distance-lod-20261224.json`; checkpoint:
`out/footprint-distance-sr-tiny-20261224.pt`.

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_footprint_distance_lod.py
```

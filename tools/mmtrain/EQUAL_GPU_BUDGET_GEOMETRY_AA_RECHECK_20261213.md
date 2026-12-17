# Equal-GPU-budget geometry and AA recheck (2026-12-13)

## Decision

**No equal-time quality comparison was available; close the fixed cluster2 +
4x-MSAA screen.** On the frozen Iris Xe/D3D12 capture, `cluster2-msaa4` used
about one quarter of the full-source `source-msaa4` GPU-pass time. None of its
12 layout/view cells matched any full-source arm within the predeclared 5%
time band. This is a budget mismatch, not evidence that cluster2 wins or loses
on quality at equal cost.

## Frozen screen and capture

The prospective protocol selected nine reused Khronos CC0 assets before
rendering: Avocado, BarramundiFish, GlassVaseFlowers, IridescenceLamp, Lantern,
SheenChair, SheenCloth, ToyCar, and WaterBottle. They are arranged in four
overlapping layouts with three views each; the 12 views are not independent
asset samples. The strict exact-face, topology, and exact-boundary eligibility
set was empty (0/13). The time-screen used the weaker frozen audit, which
requires no new repeated-index, duplicate, degenerate, or nonmanifold counts
and no increase in boundary-edge count. It does not prove exact boundary
preservation or crack freedom.

Capture used the tracked WGPU runner at 1280x720 on Intel Iris Xe Graphics,
D3D12 driver 31.0.101.4502. Each arm/view has three interleaved batches of 24
timed frames. The reference is the reconstructed full source rendered at 2x
resolution with 4x MSAA and linearly resolved to output size. Timing is GPU
pass time only.

| Arm | GPU p50 range across 12 views (ms) | Median (ms) |
|---|---:|---:|
| Full source, native | 1.897 to 2.784 | 2.196 |
| Full source, 4x MSAA | 2.118 to 2.967 | 2.473 |
| Full source, SMAA | 2.166 to 2.919 | 2.523 |
| Whole-mesh QEM + 4x MSAA | 0.719 to 1.049 | 0.865 |
| Whole-mesh meshoptimizer + 4x MSAA | 0.721 to 1.041 | 0.864 |
| Stock cluster1 + 4x MSAA | 0.743 to 1.164 | 0.943 |
| Stock cluster2 + 4x MSAA | 0.520 to 0.781 | 0.621 |

The cluster2/full-source native GPU-p50 ratio ranges from 0.244 to 0.299
(median 0.281); against full-source 4x MSAA it ranges from 0.226 to 0.269
(median 0.250). Despite that large cost gap, **0 of 12 views** fall inside the
frozen `[1/1.05, 1.05]` matching band against any source-only mode. The scorer
therefore produced zero matched pairs and zero equal-time quality decisions.

## Interpretation and limits

This reproduces the earlier conclusion that the fixed stock cluster2 cut is
too fast for the chosen source-only AA comparisons. It does not show that
geometry reduction beats MSAA/SMAA at equal GPU time, and it does not validate
a ManyMesh algorithm: cluster1/cluster2 are stock meshoptimizer controls.
Although QEM and whole-mesh meshoptimizer arms were captured, this protocol's
primary question pairs cluster2 against full-source reconstruction modes; the
strict geometry eligibility set was empty, so those unmatched diagnostic rows
cannot substitute for a qualified quality comparison.

The capture uses reused assets, overlapping layouts, reconstructed OBJ/cluster
inputs, flat grayscale shading, and offscreen GPU timestamps. It excludes CPU
selection, draw submission, presentation, complete frame time, power, textured
appearance, temporal quality, LPIPS, and human preference. It is desktop-only.
No mobile evidence or algorithm contribution follows.

## Reproduction and provenance

- Frozen [protocol](EQUAL_GPU_BUDGET_GEOMETRY_AA_PROSPECTIVE_20261213_PROTOCOL.md),
  SHA-256 `6f3241f537a1cd706a0c9fc5d841b1929b76067b014647fb034302922631ab1a`.
- Capture runner SHA-256
  `d8c35a7970e825552025116b18cf538c94acd809200e08359ce52e31d49c2c41`.
- Preflight receipt `out/equal-gpu-prospective-20261213/preflight.json`,
  SHA-256 `48ec81a65fb13690943b179917b4c42fe0016ce9cce0254b80f64cfee8996d10`.
- Raw capture `out/equal-gpu-prospective-20261213/result.json`, SHA-256
  `b6445f18ac4e94faaf0355010bbbd7bfbf6fddef54d74b6650e16c5e1ee852af`.
- Scorer [`score_equal_gpu_prospective.py`](score_equal_gpu_prospective.py),
  SHA-256 `6e04250357f97cadbfea017a2cb3115dd2a87445176b3644819e855eedea6b6a`.
- Scorer receipt `out/equal-gpu-prospective-20261213/score.json`, SHA-256
  `e640879e13491e4200833acbc85bd0ba37ab0438f9d0718696580f3bcaa2dcda`;
  decision `close_cluster2_msaa4_equal_gpu_time_configuration`, 0/12 matched
  views.
- Compact archival [capture](receipts/equal_gpu_prospective_20261213_capture.json)
  retains all 72 GPU timestamps per arm/view, image metrics, silhouettes, and
  image hashes while omitting rendered pixel buffers. Its original raw capture
  SHA-256 is `b6445f18ac4e94faaf0355010bbbd7bfbf6fddef54d74b6650e16c5e1ee852af`.
- Compact [preflight receipt](receipts/equal_gpu_prospective_20261213_preflight.json)
  retains the frozen selected cohort and references the full preflight SHA-256
  above. The compact [score receipt](receipts/equal_gpu_prospective_20261213_score.json)
  is recomputed from those committed compact inputs.

Re-score from the repository root with the recorded local dependencies:

```powershell
$env:PYTHONPATH = (Resolve-Path 'out/manymesh-research-pydeps-20261123').Path
python tools/mmtrain/score_equal_gpu_prospective.py `
  --input tools/mmtrain/receipts/equal_gpu_prospective_20261213_capture.json `
  --preflight tools/mmtrain/receipts/equal_gpu_prospective_20261213_preflight.json `
  --output tools/mmtrain/receipts/equal_gpu_prospective_20261213_score.json
```

**Next gate:** do not repeat fixed cluster2 or infer equal-time image quality
from these timings. Continue only with a new, predeclared mechanism that can
spend the unused GPU budget while passing the same image-quality and topology
floors against stock meshoptimizer and QEM. The current broader status still
has no validated method; mobile work remains behind that desktop gate.

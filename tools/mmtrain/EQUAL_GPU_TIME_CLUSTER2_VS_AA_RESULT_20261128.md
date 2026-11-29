# Equal-GPU-time cluster2 versus AA: local result

Run date: 2026-11-28. **Budget eligibility failed; no equal-time quality
conclusion.** The fixed cluster2+4x-MSAA arm was about four times faster than
the full-source image-reconstruction arms, so none of the 45 candidate pairs
(nine scene/views × five source-only arms) met the pre-registered ±5% GPU-time
window. The descriptive image deltas
below are not equal-time comparisons.

## Captured result

The frozen protocol selected nine CC0 Khronos assets from the OBJ and cluster
receipts using geometry-only checks before rendering. It captured all three
scene layouts and all three camera views per layout on Intel Iris Xe/D3D12 at
1280x720. Each mode/view has 72 timestamped frames (three batches of 24), and
the same 2x 4x-MSAA source render supplies the image reference. The capture
receipt records renderer and helper hashes; the analyzer hash is listed below.

Across the nine scene/views, median per-view GPU p50 ranges were:

| Arm | GPU p50 range (ms) | Overall median (ms) |
|---|---:|---:|
| Full source + 4x MSAA | 1.931–2.564 | 2.008 |
| QEM + 4x MSAA | 0.671–0.842 | 0.685 |
| Whole-mesh meshoptimizer + 4x MSAA | 0.672–0.862 | 0.686 |
| Stock cluster1 + 4x MSAA | 0.678–0.970 | 0.712 |
| Stock cluster2 + 4x MSAA | 0.475–0.653 | 0.492 |

The cluster2/source-4x-MSAA p50 ratio had median `0.2485` and range
`0.2379–0.2546`. Across the five source-only arms, **zero** cluster2 pairs
fell within the frozen `[1/1.05, 1.05]` time band. All three layouts had zero
matched views; by protocol, this is a budget mismatch, not a quality win or
loss at equal cost.

As an unmatched descriptive diagnostic only, cluster2+4x-MSAA minus full-source
4x-MSAA had median PSNR `-1.223 dB` (range `-3.614` to `-0.886`), median SSIM
`-0.00108` (range `-0.00322` to `-0.00054`), and median LDR-FLIP `+0.00216`
(range `+0.00133` to `+0.00342`; higher is worse). Median silhouette XOR was
`0.173%` of pixels. These deltas describe different GPU costs and do not answer
the equal-time question. They also do not establish a perceptual preference.

## Execution history and limits

Two initial attempts failed before a complete result file was written. The
first stopped at renderer setup because the script referenced `BEV` instead of
the configured `BEVY`; it produced no frame. The second completed the first
view and saved three PNGs, then stopped in a hard-coded console summary that
requested an absent mode name. Its partial images remain under
`out/equal-gpu-reconstructed-20261128/time-screen-captures/display-wall/0/`
and were excluded from analysis. The corrected full run used a separate
`time-screen-retry1-*` output path and completed all nine views. Neither retry
changed the frozen cohort, renderer, metrics, or thresholds.

This is a reconstructed-input local study, not an exact replay: regenerated
source PLY bytes matched 0/13 historical hashes. The capture uses development
assets, overlapping scenes, a flat grayscale shader, and offscreen GPU pass
timestamps. It does not measure CPU work, presentation, complete frame time,
mobile GPU behavior, or user preference. QEM and meshoptimizer timings and
images are present as diagnostic arms; this screen does not replace the
separate matched-face quality study. The raw JSON contains scores and timings
for all arms; saved PNGs include source-MSAA, QEM, and cluster2, while the
meshoptimizer arm is represented by its per-view JSON measurements.

## Reproduction and provenance

- Frozen [protocol](EQUAL_GPU_TIME_CLUSTER2_VS_AA_PROSPECTIVE_20261128.md),
  SHA-256 `123b6bd49ac9e627ab3a41475cb433c0e3139006f69778d07cfb9e9983e44680`.
- Capture script SHA-256:
  `7241766f4368cbcd163895a6e2d99534987b6afd22784877c8b900780625bdef`.
- Raw capture:
  `out/equal-gpu-reconstructed-20261128/time-screen-retry1-result.json`,
  SHA-256 `b05498c5c6eac873d0df94d2f749e5cae1051e65b54c7c82cd266ae7c4c87adf`.
- Analyzer:
  [script](analyze_equal_time_cluster2_vs_aa.py), SHA-256
  `8d7bc7a6df98b12c7ad76dc15e58f431907949921c0e4cb96742ee1c92666c24`.
- Analysis receipt:
  `out/equal-gpu-reconstructed-20261128/time-screen-analysis.json`, SHA-256
  `cfa5a6e9affbb751160c2f63534a5bb6181b2ff89fe3afb29952434d94d2f83e`.
- Input-only preflight:
  `out/equal-gpu-reconstructed-20261128/time-screen-preflight.json`, SHA-256
  `bad4505c5d4d5383d1dbe77468317753d607d0be6bf459bb409ccaef88c843d2`.

Run from the repository root with the recorded local Python dependencies:

```powershell
$env:PYTHONPATH = (Resolve-Path 'out/manymesh-research-pydeps-20261123').Path
python tools/mmtrain/analyze_equal_time_cluster2_vs_aa.py
```

## Decision

Close the fixed cluster2+4x-MSAA configuration as an equal-time desktop
candidate because it is far outside the available source-only GPU-time band.
Do not call the result a quality loss at equal cost. Any follow-up needs a new
frozen budgeted geometry cut (or another explicitly measured way to spend the
unused GPU time), and must use a new result path and protocol. The current
capture alone does not justify mobile testing.

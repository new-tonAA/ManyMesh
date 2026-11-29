# Equal-GPU-budget geometry versus reconstruction screen

Status: **post-hoc development reanalysis frozen before metric extraction**.
This analyzes an existing Iris Xe/D3D12 capture; it is not a new preregistered
experiment, independent confirmation, mobile result, or novelty claim.

## Decision question

At approximately equal per-view GPU time, does using a topology-eligible
reduced-geometry arm improve the final image over rendering the full source
with native sampling, 4x MSAA, SMAA, or a half-resolution upscaler?

This is a local screen for the user's geometry-versus-resolution direction. A
failure closes only the tested desktop configurations. A pass can justify a
fresh prospective capture, but cannot establish mobile cost or SIGGRAPH novelty.

## Frozen input and units

- Input receipt: `out/mixed-scene/face-budgets-720p.json`, SHA-256
  `db50bc1dfc445521befd6ab8f856a1f2ef697afd89d7921c72ee2f116f14a07b`.
- Hardware and API recorded by the receipt: Intel Iris Xe integrated GPU,
  driver `31.0.101.4502`, WebGPU 0.33.0 on D3D12.
- Use all three recorded scenes and all three recorded views per scene. These
  development scenes reuse assets and are not independent asset samples.
- Each configuration has three batches of 24 GPU-timestamped frames. Use the
  pooled per-frame median GPU time as the matching value; also retain p95 and
  all 72 raw timings. This is GPU pass time, not complete application frame
  time: CPU selection, submission, loading, and presentation are excluded.
- Use the receipt's shared full-source 4x-MSAA image as the quality reference.
  Keep its stored PSNR, SSIM, and LDR-FLIP scores; do not rerender, refit, or
  change the metric implementation.

## Arms and matching rule

Compare every stored topology-eligible geometry export against every stored
full-source reconstruction arm, within the same scene and view:

- Full-source controls: `source-native`, `source-msaa4`, `source-smaa`,
  `source-linear`, and `source-cubic`.
- Geometry arms: exact-face QEM and cluster cuts; near-face QEM and cluster
  cuts; and edge-matched QEM and cluster cuts. Use only the corresponding
  eligibility cohort recorded in `cohort_assets` (`exact`, `near`, or `edge`).
  Keep those cohorts separate; never count an ineligible pair as a win.
- A pair is GPU-time matched only when its median-time ratio is in
  `[1/1.05, 1.05]`. Compare every eligible pair in that band; do not select a
  favorable pair after seeing quality. If no eligible match exists for a
  scene-view, report no match rather than extrapolating across budgets.

For each pair report candidate-minus-control deltas: PSNR in dB, SSIM, and
LDR-FLIP (negative FLIP delta is better), along with both median and p95 GPU
times and the time ratio. Define a provisional all-metric win as time-matched,
`delta PSNR >= -0.10 dB`, `delta SSIM >= -0.001`, and `delta FLIP <= -0.0001`.
Report every pair, the counts per scene and eligibility cohort, and the paired
median deltas. Do not treat the 9 scene-view observations as independent
assets, calculate asset-level confidence intervals, or turn a post-hoc
screen into confirmation evidence.

## Decision rule and limitations

Advance only to a fresh, prospectively frozen desktop capture if at least one
eligible geometry configuration has an all-metric win in at least two of the
three scene layouts, with no scene showing a consistent material FLIP
regression. Otherwise close this exact equal-time desktop configuration and
keep mobile testing conditional on a later candidate passing a new local gate.

The renderer uses a fixed flat-grayscale shader and offscreen D3D12 timing.
The existing screen was designed for a mixed-scene comparison, not this
equal-time question; matching and the decision rule are a post-hoc secondary
analysis. This protocol therefore supports only a development decision, not a
causal or generalization claim. It does not measure full Filament materials,
CPU frame cost, battery, real-time presentation, Android devices, or user
preference.

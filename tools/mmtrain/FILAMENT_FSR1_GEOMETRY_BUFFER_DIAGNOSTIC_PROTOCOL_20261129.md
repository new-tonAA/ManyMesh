# Filament FSR1 geometry-buffer diagnostic

Status: **frozen before diagnostic captures and scoring**. This is a post-hoc
error-attribution study on the already-scored 21-model development cohort. It
does not test an optimizer, establish generalization, or claim a contribution.

## Question

Within pixels covered by both source and simplified renders, does the FSR1
image residual track view-ray surface-depth mismatch more strongly than
shading-normal mismatch, or vice versa? The earlier attribution found that
more than 99% of the measured FSR1 squared-luminance error lies inside shared
foreground; it did not identify the cause. This diagnostic compares the two
per-pixel signals with that residual. Correlation is descriptive, not causal.

## Frozen inputs and rendering

- Reuse all 21 assets, 16 source groups, source meshes, three exact-face
  candidates, 24 views per asset, original camera inputs, output resolution,
  render settings, and source references from
  `FILAMENT_FSR1_IRIS_XE_REPLICATION_PROTOCOL_20261129.md`.
- Capture all four geometry arms (full source, ManyMesh, QEM, meshoptimizer)
  under full-resolution 4x MSAA and half-resolution 4x MSAA plus Filament FSR1.
  The rendering device must identify as the local Intel Iris Xe through WSLg
  D3D12. Do not use software rendering as hardware evidence.
- Use an unlit diagnostic material to encode radial view depth in R and the
  octahedrally encoded world shading normal in G/B. Radial depth is
  `length(worldPosition - cameraPosition) / 8`, in the frozen normalized source
  units. The view ray is identical at a pixel for a paired camera, so this
  captures the position discrepancy along that ray. The normal is the
  shading normal used by Filament's lit material. Save lossless PNGs.
- Compile the diagnostic and constant-calibration materials with the pinned
  local `matc`; no production renderer API, asset, or public file format is
  changed. `mm_bench --linear-output` keeps the render and FSR stages, selects
  a linear tone mapper, and explicitly writes Rec.709 sRGB. Decode captured
  sRGB values before recovering depth and octahedral normals.
  Before full capture, require a constant-0.5 material to produce 188 +/- 2
  in at least 20 interior pixels in each operator; otherwise stop and
  recalibrate. The encoded channels are diagnostic outputs, not final
  appearance renders.
- Require exact device identity, same-camera image counts, and successful
  decoding of every diagnostic image. A missing or invalid arm invalidates
  that asset/operator pair; no partial scoring or replacement views.

## Frozen analysis

For each candidate, pair diagnostic buffers with same-camera full-source
buffers. Reuse the original FSR1 color captures and their frozen coverage
mask. On pixels where both source and candidate are covered, decode radial
depth and octahedral shading normals, then compute absolute depth difference,
normal angular difference, and the original squared linear-luminance residual.
Compute per-view Spearman correlations, average views within asset, then
average assets within source-family group. Report every asset and operator,
equal-group means, and percentile bootstrap intervals over the 16 source groups
(20,000 resamples, seed 20261129). The descriptive comparison is which signal
has the larger correlation with color residual. Views with fewer than 100
shared-foreground pixels are reported and omitted from correlation averages.
Do not infer causation from these correlations or rank individual pixels as
independent samples.

The study is diagnostic only. It does not evaluate FLIP, LPIPS, temporal
quality, human preference, equal-time performance, power, mobile devices, or a
geometry method. The 30-model confirmation pool remains untouched.

## Provenance

- Existing capture receipt:
  `tools/mmtrain/filament_fsr1_iris_xe_20261129.json`
- Existing score audit:
  `tools/mmtrain/filament_fsr1_iris_xe_20261129_AUDIT.json`
- Existing color images:
  `out/filament-fsr1-iris-xe-20261129/`
- Diagnostic materials: `tools/mmtrain/diagnostic_materials/`
- Capture count: 21 assets x 2 distances x 4 geometry arms x 2 operators x 1
  diagnostic buffers x 12 views = 4,032 PNGs (336 renderer invocations).
- Benchmark source SHA-256 at freeze:
  `19bcb6d99ecc9de3ef5e03853e784aa4a4def587a760bbc79c229488f5a8414f`
- Benchmark executable SHA-256 at freeze:
  `0f3cd1ff20675da579899218efbcdf751b419a6fe4ae6cae457d50e02f676668`
- Diagnostic material source SHA-256:
  - `depth_shading_normal.mat`: `a3f5c6d61c2a90b9a3ad5d41b14976329daca8439dd03e8ee0f6b968d712defb`
  - `constant_half.mat`: `a60103eada5f4d0117286fd28b55d9be3de6f9c2a22f4b7eb529ef250ae1476b`
- Compiled diagnostic material SHA-256:
  - `depth_shading_normal.filamat`: `a655957660883be3047313e71609f10342cae7009f6f5d0d05b5aefd9c22d7bc`
  - `constant_half.filamat`: `e5ddc64d8c781e4b228c7e43825f4a176abdc0da05b75caa367a58e1c599b37e`
- Pinned `matc` SHA-256:
  `3a6982ac8fe53b8d8f40b1972053c23fd620197ad162a53871c67ad580f78018`
- Capture script SHA-256 at full-capture launch:
  `098a7d88aa0765bd1b4bd0e4a70f12304dd84c7a4116aed2ed0b4ad5d4ab741f`
- Analysis script SHA-256 at analysis launch:
  `1145871844d27939bdfbfc3458c86495f7febdad9304459a7fcf202411a9018f`

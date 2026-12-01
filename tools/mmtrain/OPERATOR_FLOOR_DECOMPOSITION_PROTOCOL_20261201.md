# Operator-floor decomposition: frozen protocol

Status: **frozen before image scoring.** Date 2026-12-01.
This is a measurement protocol, not a method or novelty claim. It tests whether
the standard full-resolution reference is the right target for evaluating (and
optimizing) LOD geometry through a half-resolution reconstruction operator.

## Question

Prior work on this cohort measured each simplified geometry through two
operators: full-resolution 4x MSAA, and half-resolution 4x MSAA followed by
Filament FSR1 (EASU + RCAS), both scored against the same full-source
output-resolution 4x-MSAA render. The resulting "operator interaction" was
reported as a large positive number (ManyMesh minus QEM +3.989 dB, minus
meshoptimizer +6.849 dB) and read as the operator favouring ManyMesh.

The raw arm values show a different reading. On the same 21 assets the three
equal-face arms score 50.02 / 54.14 / 56.67 dB under full-resolution MSAA, but
27.364 / 27.368 / 27.375 dB under half-resolution FSR1. The cross-method spread
does not reverse; it collapses by roughly three orders of magnitude in MSE.

This protocol asks one question: **how much of the standard post-operator MSE is
the operator's own error against the full-resolution reference, and how much is
the LOD-induced difference?** It is a direct algebraic decomposition, so it can
be answered without a new method.

## Frozen decomposition

For a candidate geometry `c`, let

- `R_full`  = reference render of the full-detail source mesh at output
  resolution with 4x MSAA,
- `F_ref`   = the same full-detail source mesh rendered at half resolution with
  4x MSAA and then FSR1 to output resolution,
- `F_c`     = candidate `c` rendered through the identical half-resolution FSR1
  operator.

Define the per-pixel color errors

- operator floor:    `e_floor = F_ref - R_full`
- LOD-induced:       `e_lod   = F_c   - F_ref`
- standard total:    `e_total = F_c   - R_full = e_floor + e_lod`

Then exactly

```
MSE_total = MSE_floor + MSE_lod + 2 * mean(e_floor * e_lod)
```

The protocol reports all three terms and the normalized cross term
`cross / (MSE_floor + MSE_lod)`. No term is assumed to vanish.

`MSE_lod` is the *operator-consistent* residual: it holds the operator fixed and
measures only what the LOD choice changed.

## Predictions and knock-outs

The protocol distinguishes two mutually exclusive readings of the existing data.

**H1 (floor dominance).** The operator floor is much larger than the LOD signal:
median over assets of `MSE_floor / MSE_lod` is at least 10, and at least 18 of 21
assets exceed 3.

**H2 (signal preservation).** The operator-consistent PSNR delta between two
geometries preserves both the sign and the order of magnitude of the native
full-resolution delta: for every candidate pair, the mean absolute
operator-consistent delta is at least 0.5x the native delta.

The two are not exclusive of each other, and both are informative:

- H1 passes and H2 passes: the operator is LOD-faithful; the standard metric
  merely adds a large arm-invariant offset. Reported interactions are then an
  arithmetical restatement of native ranking, and prior optimizer failures are
  not explained by a flattened objective.
- H1 passes and H2 fails: the operator both adds a floor and attenuates the LOD
  signal, which supports the earlier decoupling diagnosis and predicts that
  operator-conditioned objectives are weakly identified.
- H1 fails (median ratio < 3): the floor explanation is rejected. The earlier
  interaction numbers then need a different mechanism, and no operator-consistent
  supervision study should be opened on this basis.

The protocol does not test any optimizer. It decides whether a conditional
operator-consistent supervision study (gate E2) is justified.

## Frozen inputs

- Cohort: `tools/mmtrain/polyhaven_quality_cohort_20261124.json`, all 21 assets,
  manifest `status == "frozen before image scoring"` and `quality_scored == false`.
  Every `reference.obj`, `manymesh.obj`, `qem_preserve_border.obj`, and
  `meshoptimizer_lock_border.obj` export hash must match the manifest.
  These assets are **reused development**, not independent confirmation; the
  manifest's original `split` text is stale and is overridden by the receipt.
- Renderer: `/root/ManyMesh-current-build/samples/mm_bench`,
  sha256 `23276d04682183694f5e26a3e8edf8ad4aa757ca82f2e8901d64b35e620fbc14`,
  built from `samples/mm_bench.cpp` sha256
  `19bcb6d99ecc9de3ef5e03853e784aa4a4def587a760bbc79c229488f5a8414f`.
- Backend: OpenGL over WSLg D3D12, expected device substring
  `D3D12 (Intel(R) Iris(R) Xe Graphics)`; environment `GALLIUM_DRIVER=d3d12`,
  `LD_PRELOAD=/usr/lib/wsl/lib/libd3d12core.so`.
- Output 640x360, `--no-shadows`, `--msaa 4`, 12 views per distance, camera
  direction `(0.8, 0.55, 1.8)` normalized, distances 3.3 and 5.2 times the
  source half-diagonal, camera derived from `reference.obj` for every arm.
- FSR arms: `--fsr-upscale` (dynamic resolution 0.5x, quality HIGH) on the same
  frozen commands.
- Arms (all captured in one session with one binary, so native and operator
  deltas share a build): `reference_full` (no FSR), `reference_fsr1`,
  `manymesh_msaa4`, `qem_msaa4`, `meshoptimizer_msaa4`, `manymesh_fsr1`,
  `qem_fsr1`, `meshoptimizer_fsr1`.

## Frozen metrics

- Color MSE and PSNR on 8-bit sRGB `[0,1]` RGB, matching the bound prior receipt
  (`tools/mmtrain/filament_fsr1_iris_xe_20261129.json`).
- SSIM (scikit-image, `channel_axis=2`, `data_range=1.0`).
- LDR-FLIP (`flip-evaluator`, `ppd = 67.0`).
- Silhouette XOR fraction, threshold `8/255`.
- The additive decomposition is defined for MSE only. FLIP and SSIM are reported
  descriptively for the same pairs and are **not** decomposed.

## Frozen statistics

- Per-asset aggregation is the mean over all 24 views.
- Uncertainty: equal-source-group percentile bootstrap over the 16 source groups,
  20,000 resamples, seed `20261201`.
- Headline quantities: `MSE_floor`, `MSE_lod`, `MSE_total`, cross term, their
  per-asset ratio, and the PSNR compression factor
  `|delta_standard| / |delta_consistent|` for the three geometry pairs.
- Reproduction check: the new capture's standard per-view PSNR for
  `manymesh_fsr1`, `qem_fsr1`, and `meshoptimizer_fsr1` is compared with the
  bound prior receipt. A mean absolute difference above 0.25 dB, or any single
  view above 1.0 dB, is reported as a cross-build reproduction failure and the
  decomposition is labelled build-specific. It is not silently rescaled.

## Decision

- If H1 and H2 both pass: close the "operator destroys LOD signal" reading, keep
  the metric-composition result, and re-target the research question toward base
  cut quality rather than operator-aware fitting.
- If H1 passes and H2 fails: freeze a conditional E2 study that compares
  directional-derivative fidelity of the standard objective against the
  operator-consistent objective on existing machinery, before any optimizer run.
- If H1 fails: close this mechanism and do not open E2.

No confirmation asset is scored under this protocol. No claim is advanced to the
30-model pool.

## Limits

Single hardware path, single upscaler (FSR1 EASU+RCAS), single renderer,
fixed views, 640x360, reused assets. `MSE_lod` is an attribution instrument, not
a deployment metric: a deployed half-resolution pipeline still incurs the
operator floor, which the decomposition removes only for *comparison* purposes.
Nothing here establishes perceptual preference, mobile behaviour, temporal
stability, or a quality win for any geometry.

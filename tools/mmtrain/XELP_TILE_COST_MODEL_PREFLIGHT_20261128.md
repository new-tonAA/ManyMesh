# Xe-LP screen-cell geometry-cost preflight

Status: **closed for this dataset**. This local feasibility screen did not
support adding projected screen-cell fan-out to the tested GPU-time model.
It does not establish that tile work is unimportant on other scenes or GPUs.

## Frozen question and decision

The frozen question was whether a per-triangle screen-cell fan-out feature
improves held-out prediction of the local Iris Xe / D3D12 offscreen MSAA4
GPU-pass median, beyond draw count, unique indexed vertices and projected
triangle area. The primary feature uses 16-pixel cells; 8- and 32-pixel sizes
were predeclared sensitivities. The gate required at least 10% lower pooled
held-out relative MAE and no regression in at least two of three leave-one-
layout-out folds.

It failed. H4-style relative MAE was **17.65%**. Adding 16-pixel fan-out
changed this by **0.00%** (numerical roundoff only); its three fold errors were
17.36%, 18.64%, and 17.18%, effectively identical to baseline. The fitted
nonnegative coefficient for the added feature was effectively zero (below
1.1e-18 after standardization) in every fold. The
simpler draw-count-plus-triangle-count model had **16.40%** pooled relative
MAE, lower than either H4-style model on these held-out layouts.

| Predictor | Pooled relative MAE | Display-wall | Layered-aisles | Mixed-scale |
|---|---:|---:|---:|---:|
| Draws + triangles | 16.40% | 14.09% | 18.86% | 16.48% |
| H4-style: draws + unique vertices + projected area | 17.65% | 17.36% | 18.64% | 17.18% |
| H4-style + 16 px fan-out (primary) | 17.65% | 17.36% | 18.64% | 17.18% |

The fan-out proxy was highly correlated with triangle count in this workload:
Pearson *r* was 0.9988, 0.9997 and 0.9999 for 8-, 16- and 32-pixel cells.
The proxy therefore added little separable information here. This result closes
this feature and dataset as a candidate next step; it is not a test of physical
tile references, hardware counters, or a LOD controller.

## Protocol and audit

- 72 observations: eight geometry modes across three views in each of three
  layouts. Every timing target is the median of 72 recorded GPU-pass samples;
  repeated samples are not treated as independent scenes.
- The same flat-shader, 1280x720, D3D12 MSAA4 capture was used for all geometry
  modes: source, QEM, meshoptimizer, cluster depths 1 and 2, and instance mixes
  10%, 20%, and 30%.
- Fits used nonnegative feature slopes with a free intercept. Evaluation held
  out one complete layout at a time. The capture's original raw-result hash,
  baseline/asset receipt, embedded stock manifest, stock-cut file, per-asset
  source OBJ and cut hashes, and recorded renderer/preparation script hashes
  all matched. Reconstructed face counts exactly matched the preparation
  receipt for every asset and geometry mode.
- The projected area uses the captured camera and renderer projection. Matrix
  parity against the renderer helper differed by at most 8.5e-7 in float32
  values. The cell feature sums each projected triangle's clipped screen-space
  axis-aligned bounding-box cell count. It overestimates actual triangle/cell
  intersections and does not represent a GPU's physical bin size.

## Scope and provenance

All three layouts reuse the same nine development assets. The shader is flat
grayscale and the target is an offscreen GPU pass. This is not full-frame time,
mobile-device evidence, power measurement, image-quality evaluation, or an
asset-generalization result. A future cost-model study would need a newly frozen
asset/layout cohort and measured hardware counters where available.

The checked prior work includes Funkhouser and Séquin's time-budgeted scene LOD,
Wimmer and Wonka's geometry/pixel rendering-time heuristics, and Niski and
Cohen's screen-space tile hierarchy; this screen makes no novelty claim:
[Funkhouser–Séquin (1993)](https://www.cs.princeton.edu/courses/archive/spr01/cs598b/papers/funkhouser93.pdf),
[Wimmer–Wonka (2003)](https://erzherzog.cg.tuwien.ac.at/research/vr/rendest/rendest_egsr2003.pdf),
[Niski–Cohen (2007)](https://doi.org/10.1109/TVCG.2007.70587),
[Intel Xe-LP optimization guide](https://www.intel.com/content/www/us/en/developer/articles/guide/lp-api-developer-optimization-guide.html).

Reproduce with `analyze_xelp_tile_cost_model.py`. The concise raw scoring
receipt, including per-observation features, predictions, hashes and fold
metrics, is in the ignored local artifact
`out/xelp-tile-cost-model-20261128/result.json`.

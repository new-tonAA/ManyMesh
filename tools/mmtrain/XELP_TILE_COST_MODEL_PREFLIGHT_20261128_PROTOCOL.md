# Xe-LP screen-cell geometry-cost preflight

Status: **protocol frozen before model fitting**. This is a feasibility screen
for a possible measured geometry-cost model, not a contribution or hardware
tile-counter study.

## Question and falsifier

On the local Intel Xe-LP / Iris Xe D3D12 renderer, does adding projected
triangle-to-screen-cell fan-out improve prediction of the existing MSAA4
offscreen GPU-pass p50 over a model using draw count, indexed vertex work and
projected triangle area? The tile-work hypothesis is rejected for this
workload if the added feature fails to reduce held-out-layout relative MAE by
at least 10% overall, or makes prediction worse in at least two of the three
layout folds.

This extends a classic rendering-time estimation question; it does not claim
that tile-aware LOD or rendering-time prediction is new. The test compares
against the H4-style model of Wimmer and Wonka (transformed vertices plus
projected pixels), and is informed by Funkhouser and Séquin's scene-level
time-budgeted LOD and Niski and Cohen's screen-space tile hierarchy.

## Frozen data and scope

- Use the compact [2026-11-28 instance-mix capture](equal_gpu_time_instance_mix_capture_20261128.json)
  for GPU timestamp samples, and join its three layouts and nine views to
  `out/mixed-scene/baseline-720p.json` for camera eyes and instance transforms.
  Validate recorded input and capture hashes before feature extraction.
- Include only geometry modes rendered with the same flat shader, 4x MSAA,
  1280 x 720 target and D3D12 timestamp-query path: source, QEM, meshoptimizer,
  cluster1, cluster2, and the frozen 10%, 20% and 30% instance mixes. Keep all
  measured arms, including topology-ineligible geometry, because this is a
  cost-prediction study rather than a quality ranking; label this limitation.
- Reconstruct the same source and simplified indices from the pinned stock OBJ
  and cut inputs. Verify source hashes, simplifier versions, output face counts,
  instance selections, view IDs, adapter identity and 72 timing samples per
  row. If any reconstruction does not match the capture's recorded geometry
  counts, exclude that arm and report the mismatch; do not substitute a nearby
  LOD as if it matched.
- Per observation, use the median of its 72 recorded GPU-pass samples as the
  target. Do not treat those repeated samples as independent scenes.

## Predictors

Compute features with the capture's camera, viewport, per-instance transform,
and geometry indices:

1. Triangle baseline: draw count and total indexed triangle count.
2. H4-style baseline: draw count, per-instance unique indexed vertices, and
   total projected triangle area in pixels. This is an implementation proxy
   for transformed-vertex work and rasterization work, not a reproduction of
   the 2003 hardware model.
3. Candidate: the same H4-style features plus the sum, over projected
   triangles, of the number of 16 x 16 screen-space cells intersected by each
   triangle's axis-aligned screen bounding box. This is a conservative
   screen-space fan-out proxy; it is not a measured hardware tile reference
   count. Repeat at 8 x 8 and 32 x 32 only as a predeclared sensitivity check.

Fit nonnegative linear least squares with an intercept. Train on two complete
scene layouts and evaluate on the third, rotating through all three
leave-one-layout-out folds. Report each fold and the pooled held-out MAE,
median absolute percentage error, and worst relative error. Pair predictions
by held-out observation. The 16 x 16 candidate is primary; alternative cell
sizes cannot rescue a failed primary result.

## Decision and limitations

A pass means only that screen-cell fan-out merits a new prospective
measurement. It does not identify the GPU's physical bin size, predict hidden
hardware counters, establish cross-asset generalization, or prove a LOD
controller benefit. The three layouts reuse the same asset set. The shader is
flat grayscale, the measurement is an offscreen pass, and no CPU selection,
loading, presentation, power, full-frame time, mobile device or image-quality
outcome is included. A pass must be followed by an independently frozen
multi-asset capture, measured hardware counters where available, and a separate
quality-versus-cost controller study. A failure closes this feature for the
present dataset; it does not disprove every tile-cost model.

## Prior work checked for this screen

- Funkhouser and Séquin, [Adaptive Display Algorithm for Interactive Frame
  Rates During Visualization of Complex Virtual Environments](https://www.cs.princeton.edu/courses/archive/spr01/cs598b/papers/funkhouser93.pdf),
  SIGGRAPH 1993: per-object LOD choice under a scene frame-time budget.
- Wimmer and Wonka, [Rendering Time Estimation for Real-Time
  Rendering](https://erzherzog.cg.tuwien.ac.at/research/vr/rendest/rendest_egsr2003.pdf),
  EGSR 2003: experimentally compares triangle count, transformed-vertex
  count, vertex-plus-pixel heuristics, and per-object sampling on three scenes.
- Niski and Cohen, [Tile-based Level of Detail for the Parallel
  Age](https://doi.org/10.1109/TVCG.2007.70587), IEEE TVCG 2007: screen-space
  tiles, adaptive hierarchy granularity and CPU/GPU/cluster workload balance.
- Intel, [Xe-LP API Developer and Optimization
  Guide](https://www.intel.com/content/www/us/en/developer/articles/guide/lp-api-developer-optimization-guide.html):
  lists tile-based rendering among Xe-LP features and includes 11th Gen Intel
  Core platforms in its scope. This supports the local test setup, not an
  assumption about physical tile dimensions or counters.

This bounded screen does not establish that no closer tile-binning cost model
exists. Any research claim requires a broader proceedings and citation search.

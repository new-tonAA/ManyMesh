# View-dependent rendered-error LOD prior-art delta (2026-12-29)

Bounded source check for the [view-dependent endpoint selection
result](../../tools/mmtrain/ENDPOINT_VIEW_DEPENDENT_SELECTION_RESULT_20261228.md).
It records prior art that bounds any method claim; no candidate is opened.

## Established components

- **View-dependent selective refinement.** Hoppe, *View-Dependent Refinement of
  Progressive Meshes*, SIGGRAPH 1997, DOI
  [10.1145/258734.258843](https://dl.acm.org/doi/10.1145/258734.258843),
  defines per-frame selective refinement of a progressive mesh using view
  frustum, orientation and screen-space projected error with incremental
  frame-coherent updates. View-dependent LOD selection by projected error is
  therefore occupied.
- **Rendered-image collapse cost.** Lindstrom and Turk, *Image-Driven
  Simplification* (2000), ranks edge collapses by rendered visual difference
  from a fixed set of views, re-rendering only the affected screen-space
  region. Zhou, Wang, Shi and Pan, *Surface simplification using rendering
  error metrics* (2002), combine rendered error with quadrics using a
  viewpoint-independent sampled metric. Image/rendered error as a
  simplification criterion is occupied.
- **Direction-evaluable view-dependent patch metrics.** Lambert, Benard and
  Guennebaud, *A View-Dependent Metric for Patch-Based LOD Generation and
  Selection*, PACMCGIT 1(1), 2018, DOI
  [10.1145/3203195](https://dl.acm.org/doi/10.1145/3203195), summarize
  geometric and texture-parametrization error as a view-dependent metric
  evaluated along any view direction on the GPU; Lambert's 2017 thesis (HAL
  tel-01693796) surveys image-based and perceptual LOD metrics. Azuma et al.
  (2003, DOI [10.1145/602330.602344](https://dl.acm.org/doi/10.1145/602330.602344))
  combine geometric and attribute screen-space error for view-dependent
  refinement.

## Provisional distinction of the endpoint mechanism

The only not-yet-reviewed difference of the 2026-12-28 measurement is
(exact-budget 0-1 knapsack selection over an offline decomposition of
commuting local mesh exchanges whose every subset is legal and reaches every
even face count, scored by that view's rendered additive error). Hoppe's
refinement is a hierarchical legality-constrained traversal with geometric
screen-space error, not exact-budget subset selection; Lindstrom and Turk
produce one static simplified mesh, not per-frame selections. Whether this
combination is a distinct solver operation or an incremental combination of
established parts has not been settled at source level; the full texts listed
above were not re-read in this pass. No novelty claim is made.

## Consequence

Any continuation toward a view-dependent claim must (a) state a distinct
operation or guarantee relative to these works, (b) show a bounded-cost
evaluation that needs no access to scoring views, and (c) report a complete-cost
hardware comparison against a view-dependent progressive-mesh baseline, not
only against a static same-face cut.

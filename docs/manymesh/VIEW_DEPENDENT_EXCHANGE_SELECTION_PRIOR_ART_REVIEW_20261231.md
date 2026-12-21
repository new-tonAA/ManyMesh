# View-dependent exchange selection: source-level prior-art review (2026-12-31)

Scope: source checks for the mechanism in
[tools/mmtrain/ENDPOINT_VIEW_DEPENDENT_SELECTION_RESULT_20261228.md](../../tools/mmtrain/ENDPOINT_VIEW_DEPENDENT_SELECTION_RESULT_20261228.md)
and its follow-ups (regularized selection, coarse-stage probe). No candidate
or novelty claim results from this review.

## Sources and access status

- **Hoppe, View-Dependent Refinement of Progressive Meshes, SIGGRAPH 1997**
  (DOI [10.1145/258734.258843](https://dl.acm.org/doi/10.1145/258734.258843)).
  The author project page (hhoppe.com/proj/vdrpm/) was fetched. It states that
  refinement uses the view frustum, surface orientation and **screen-space
  geometric error**, that it operates on a progressive-mesh sequence with
  incremental real-time refinement and geomorphs, and that it applies
  **frame-rate regulation** rather than exact per-frame face counts.
- **Lindstrom and Turk, Image-Driven Simplification, ACM TOG 19(3), 2000**
  (DOI [10.1145/353981.353995](https://dl.acm.org/doi/10.1145/353981.353995)).
  The direct PDF fetch (Georgia Tech mirror) timed out; indexed full-text
  excerpts were reviewed. They describe a greedy static edge-collapse sequence
  whose cost is the RMS luminance difference between renders of the original
  and the k+1-collapse mesh over **20 fixed dodecahedral views** (with 24
  rhombicuboctahedral views used for evaluation), accelerated by pre-simplification
  and partial screen-space re-rendering. It outputs one static simplified mesh,
  not per-view selections.
- **Lambert, Benard and Guennebaud, A View-Dependent Metric for Patch-Based LOD
  Generation and Selection, PACMCGIT 1(1), 2018**
  (DOI [10.1145/3203195](https://dl.acm.org/doi/10.1145/3203195)). The HAL
  thesis PDF and the CNRS HAL landing page returned access-denied blocks in
  this pass. Only indexed abstract-level information is used: a patch-level
  view-dependent metric covering geometric error and texture-parameterization
  deviation, evaluable along view directions on the GPU, and patch-based LOD
  selection. Detailed formulas and budget handling remain unverified.
- Earlier bounded checks already recorded Zhou et al. (2002) rendering-error
  metrics and Azuma et al. (2003) geometric-plus-attribute screen-space error
  in
  [VIEW_DEPENDENT_IMAGE_ERROR_LOD_PRIOR_ART_DELTA_20261229.md](VIEW_DEPENDENT_IMAGE_ERROR_LOD_PRIOR_ART_DELTA_20261229.md).

## Mechanism comparison

| Property | Hoppe 1997 | Lindstrom-Turk 2000 | Lambert et al. 2018 | Endpoint exchange selection (this work) |
|---|---|---|---|---|
| State / representation | progressive-mesh vertex hierarchy with selective front | static edge-collapse sequence | patch LOD with per-direction error metric | decomposition of snapshot pairs into commuting independent face-set exchanges |
| Legal operation | view-dependent split/collapse refinement | greedy edge collapse cost update | patch LOD generation and per-direction selection | exact-savings 0-1 knapsack over independent exchanges for the current view |
| Objective | screen-space geometric error, frustum, orientation | average rendered luminance RMS over fixed views | geometric + texture-parameter deviation along view direction | current-view rendered additive SSE (+ relative geometric penalty) |
| Budget contract | frame-rate regulation; no exact face count | sequential greedy sequence, no per-view budget | not source-verified | exact target face count; every subset legal; exact for the additive model |
| View dependence | per-frame refinement | static output mesh | per-direction metric | per-frame-per-view selection (oracle proxy on one fixture) |

## Consequences for any claim

1. View-dependent refinement, per-direction error metrics and rendered-image
   simplification costs are occupied. A claim resting only on "score exchanges
   by rendered error for the current view" is not defensible.
2. The only provisionally distinct piece is the **exact-budget knapsack
   selection over a commuting exchange decomposition** with its reachability
   and legality properties. Distinguishing this from a standard selective
   refinement is a solver-level argument that has not been verified in full
   text against Lambert et al. or VDRPM's legal-precondition machinery.
3. The 2026-12-31 coarse-stage probe shows the in-view gain over same-face
   stock is large only in the 50-100% face regime; at coarse budgets
   (27-46% faces) mean gains are 1-3.5% and the <=95% SSE check passes 7/48
   cells. A practical LOD claim would therefore be narrow.
4. No method claim is admissible without a bounded-cost current-view evaluator
   on hardware, a comparison against a view-dependent progressive-mesh
   baseline, and held-out assets.

## Decision

No candidate is opened or cleared. The endpoint exchange lead remains a
development measurement with a provisional novelty distinction; it does not
meet the SIGGRAPH 2027 method gate.

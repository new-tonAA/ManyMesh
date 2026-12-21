# View-independent geometric selection on the frozen endpoint trace, 2026-12-26

Status: pre-registered screen. This is a development transfer control on one
reused Monkey fixture. It makes no novelty, confirmation, or performance claim.

## Question

The [endpoint refinement result](ENDPOINT_REFINEMENT_RESULT_20261221.md) closed
its three-view additive selector at zero of five combined transfer gates.
Direct access to the eight diagonal scoring views passed the image thresholds at
all five budgets, and the joint-interaction oracle improved on diagonal additive
selection at only one of five. Its stated next decision is whether a
view-independent estimate of shading error can transfer under explicit surface
and normal constraints.

Mechanism test: replace the view-fitted additive cost of each independent
exchange with a cost computed only from source geometry, select an exact-saving
subset by the same 0-1 knapsack, and test transfer to the same frozen eight
oblique directions. Outcome that rejects it: no pre-registered geometric
selector passes the frozen full gate on at least four of the five budgets.

## Frozen inputs and invariants

Use the packed six-stage reverse trace
[`endpoint-monotone-20261221.bin`](../../out/endpoint-monotone-20261221.bin)
and its receipt, the source OBJ and source positions through
`pack_endpoint_refinement.fan.get_levels()`, the frozen budget grid
`k in {1, 3, 6, 9, 13}` along `path = [0, 2, 4, 8, 11, 15, 16]`, and the same
`events` decoded by `pack_endpoint_refinement.decode`. Reject unless the stream
identity checks of `score_endpoint_refinement` hold and the recomputed XYZ
additive costs and choices equal the archived `endpoint-quality-20261221.json`
receipts exactly. Each task uses the stage, fine snapshot index `i`, event
group and target construction of `score_endpoint_refinement.py`: the fine
snapshot is `levels[i]`, the frozen group is every event in the task stage, and
the exact removed-face target is `len(levels[i]) - len(levels[k])`. Each
operation `(a, b)` removes source face set `a` and adds source face set `b`;
savings are `|a| - |b| > 0`.

All selector costs are functions of source positions `pos` and the two face sets
`a` and `b` only. No camera, raster scale, render, or scoring-view quantity may
enter a selector cost. Area of a triangle `t` is its Euclidean 3-D area; normal
`n_t` is its unit normal from source vertex winding.

## Pre-registered selectors

For each operation `(a, b)`, with `A(a)` the sum of triangle areas:

- **D (symmetric surface distance).** For each triangle `t` of `a`, sample its
  three vertices and centroid, each with weight `area(t)/4`, and take the
  squared Euclidean distance to the nearest point on the union of triangles
  `b`. Average per triangle and weight by `area(t)`. Do the symmetric sum for
  `b` against `a`. Divide the two sums by `A(a) + A(b)`. Units: length squared.
- **N (symmetric normal disagreement).** For each triangle `t` of `a`, find the
  triangle of `b` whose centroid is nearest to the centroid of `t`, and take
  `1 - |n_t . n_s|`. Weight by `area(t)`; take the symmetric sum for `b`
  against `a`; divide by `A(a) + A(b)`. Dimensionless in `[0, 1]`.
- **A (relative area change).** `|A(b) - A(a)| / (A(a) + A(b))`.
- **C (combined).** `D / h2 + N`, where `h2` is the area-weighted mean squared
  edge length over all source triangles `levels[0]`.
- **U (uniform).** Zero cost for every operation.

Within each task group, scale each selector's nonnegative costs to integers by
multiplying by `10^12 / max(cost)` when `max(cost) > 0`, rounding to nearest
even, and use zero costs when the maximum is zero. Solve the exact 0-1 knapsack
with `score_endpoint_refinement.choose(group, costs, target)`, including its
tie rule that excludes the later operation on equality. Apply the chosen subset
in group index order with the archived eligibility check
`base.audit(sorted(mesh), pos) == rim` and exact face count `len(levels[k])`.

## Evaluation and frozen gate

Score every eligible selected mesh on the same eight diagonal directions and
with the same metric code as the original result: orthographic projection,
48 by 48 pixels, four fixed 2x2 samples, opaque grayscale headlight shading,
integer sample sums, per-view PSNR/SSIM/gray LDR-FLIP at 67 ppd/sample XOR,
pooled eight-view SSE and PSNR, and sampled surface metrics via
`compare_refinement_meshopt.surface_metrics(..., 20000, 20261221)`. Verify the
recomputed stock metrics equal the archived quality receipt and that a
recomputed diagonal additive selection equals the archived elimination receipt.
One single evaluation pass per arm and budget; no tuning, no reruns, no added
assets.

A budget **passes** for a selector exactly when all of the following hold
against the same-budget stock snapshot `levels[k]`:

1. pooled eight-view SSE is at most 95% of stock;
2. at least six of the eight views have strictly lower SSE than stock;
3. mean SSIM is at least stock;
4. mean gray LDR-FLIP is at most stock;
5. total sample XOR is at most stock;
6. sampled mean symmetric distance is at most stock;
7. sampled mean absolute normal dot is at least stock.

A selector **advances** only if it passes this full gate on at least four of the
five budgets. Passing would justify only a separate prior-art and held-out
follow-up; it establishes no novelty or confirmation.

## Descriptive diagnostics

Report every selected subset, per-view metric row, aggregate, surface metric and
pass flag for all five budgets and all five selectors. Report Spearman rank
correlations within each task group between each selector cost and the additive
diagonal per-operation SSE term, and between the archived XYZ fit cost and that
term. These correlations use scoring-view quantities and are diagnostics only;
they do not select any arm. Report run time and peak working set.

Receipt path: `out/endpoint-geometric-selection-20261226.json` (create-only).
Reproduction: `python -I tools/mmtrain/screen_endpoint_geometric_selection.py`
from the repository root.

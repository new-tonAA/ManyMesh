# View-dependent exact-budget endpoint selection: measurement protocol, 2026-12-28

Status: **exploratory measurement and diagnostic**, not a pre-registered
decision gate. The in-view selection numbers were inspected before this
document was written; the definitions below match the frozen script so the
measurement is reproducible. It makes no novelty, method, or hardware claim.

## Question

The [view-independent evaluation](ENDPOINT_GEOMETRIC_SELECTION_RESULT_20261226.md)
closed geometric and three-axis selectors for static meshes. A runtime
view-dependent selector may legitimately use the current camera. This
measurement asks two questions on the frozen Monkey endpoint trace:

1. If each operation's additive rendered-SSE term is computed in the current
   view (in-view oracle proxy), how does exact-budget knapsack selection compare
   with the same-face stock snapshot in that view, and do topology and sampled
   surface checks hold?
2. How stable are those per-operation terms under small rotations of the
   viewing direction with the projection box fixed?

## Frozen definitions

Inputs are the packed six-stage trace and source used by
`score_endpoint_refinement.py`; the five budgets `k in {1, 3, 6, 9, 13}`; the
eight frozen diagonal views; the same `score.camera`, `score.raster`,
`score.render`, `score.samples`, `score.metrics`, `score.aggregate` and
`cmp.surface_metrics(..., 20000, 20261221)` code. For each budget and each
diagonal view `v`:

- compute the per-operation linear additive SSE terms `lin_v = score.deltas(
  group, levels[i], cache_v, ref_v)`;
- scale by `10^12 / max|lin_v|` and round to nearest to integer costs; solve
  `score.choose(group, costs, target)` (exact savings target);
- apply the subset in group order to `levels[i]`; require exact target face
  count and `base.audit(sorted(mesh), pos) == rim`;
- score that mesh in view `v` and compute surface metrics. Compare with the
  archived same-face stock view metrics and stock surface metrics in
  `endpoint-quality-20261221.json` (replayed before use).

Per-cell checks: strict SSE lower than stock; SSE at most 95% of stock; SSIM at
least stock; gray LDR-FLIP at most stock; sample XOR at most stock; sampled
mean distance at most stock; sampled mean normal dot at least stock. "All
checks" requires strict SSE and all five non-SSE checks (it does not require
the 95% margin separately).

Directional stability: for budgets 6 and 13 and views 0-3, rotate the diagonal
direction by 1, 3 and 5 degrees about a tangent, keep the view's stored
projection box, recompute linear terms and the selected subset, then score that
subset in the unrotated view against stock. Report Spearman rank correlation
between the original and rotated linear terms and the selected subset's SSE
change at the original view.

This is an oracle proxy for a hypothetical runtime view-dependent method: the
selector sees the evaluation view's rendered error exactly. It does not
establish that per-operation current-view error can be computed or compressed
cheaply at runtime.

## Receipt and reproduction

`measure_endpoint_view_dependent_selection.py` writes the create-only receipt
`out/endpoint-view-dependent-selection-20261228.json`.

```powershell
python -I tools/mmtrain/measure_endpoint_view_dependent_selection.py
```

# Geometry-regularized in-view endpoint selection (exploratory), 2026-12-31

**Decision.** On the Monkey fixture, adding normalized geometric penalties to
the in-view exact-budget selection cost recovers the continuous surface checks
while retaining large image gains: at `D=0.5, N=0.25` the selected meshes pass
all six checks in 33/40 (budget, view) cells (8/8 at 15,252, 14,268 and 12,792
faces; 7/8 at 11,316; 2/8 at 9,348), with 39/40 strict SSE wins and mean SSE
change -44.9%. The same fixed normalized weights do **not** transfer to torus
and rounded_cube: there continuous distance/normal checks fail in most stages
even for geometry-only subsets, and the regularized image gain degrades. This
is an exploratory grid whose weights were chosen after inspecting the Monkey
data; it is not a pre-registered gate, a general method, or a novelty claim.

## Monkey: normalized `lin/max|lin| + lambdaD * D/maxD + lambdaN * N/maxN`

Continuous surface statistics are the deterministic triangle-quadrature means
from `audit_endpoint_surface.Surface/directed`; checks are strict SSE, SSIM,
FLIP, XOR, continuous distance <= stock, continuous normal >= stock.

| Config | Strict SSE | <=95% SSE | SSIM | FLIP | XOR | Distance | Normal | All checks | Mean SSE change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| D0.5 N0 | 39 | 39 | 40 | 39 | 40 | 40 | 28 | 27 | -45.6% |
| D0.5 N0.1 | 39 | 39 | 40 | 39 | 40 | 40 | 30 | 29 | -45.2% |
| D0.5 N0.25 | 39 | 39 | 40 | 39 | 40 | 37 | 35 | 33 | -44.9% |
| D0.5 N0.5 | 39 | 39 | 40 | 38 | 40 | 33 | 40 | 31 | -44.5% |
| D0.5 N1 | 39 | 39 | 39 | 37 | 40 | 32 | 40 | 31 | -43.4% |

Per-budget all-check counts for D0.5 N0.25: 8, 8, 8, 7, 2 of 8 views at
15,252, 14,268, 12,792, 11,316 and 9,348 faces. The mean SSE change by budget
for D0.5 N0.25 is -79.4%, -49.8%, -38.0%, -33.8% and -23.8% (min -100%, max
+2.4%). Raising the normal weight trades continuous distance passes for normal
passes; at 9,348 faces no config tested passes all views because even the
minimum-D selection is slightly below stock normal agreement there.

## Transfer to torus and rounded_cube (continuous checks)

Counts per stage over eight diagonal views (`linear` = no penalty;
`D-only`, `N-only` are geometry-only selections).

| Asset, stage | Config | Strict SSE | Distance | Normal | All checks |
|---|---|---:|---:|---:|---:|
| torus 0-12 | linear | 8 | 0 | 0 | 0 |
| torus 0-12 | D0.5 N0.25 | 8 | 0 | 0 | 0 |
| torus 0-12 | D-only | 2 | 0 | 0 | 0 |
| torus 12-16 | linear | 8 | 1 | 0 | 0 |
| torus 12-16 | D0.5 N0.25 | 8 | 3 | 1 | 0 |
| torus 12-16 | D-only | 1 | 8 | 0 | 0 |
| rounded_cube 0-6 | linear | 7 | 0 | 6 | 0 |
| rounded_cube 0-6 | D0.5 N0.25 | 5 | 0 | 8 | 0 |
| rounded_cube 6-7 | linear | 8 | 7 | 0 | 0 |
| rounded_cube 6-7 | D0.5 N0.25 | 8 | 2 | 6 | 1 |
| rounded_cube 7-16 | linear | 8 | 0 | 8 | 0 |
| rounded_cube 7-16 | D0.5 N0.25 | 8 | 0 | 8 | 0 |
| rounded_cube 7-16 | D-only | 5 | 8 | 8 | 2 |

On these two small assets, even the geometry-only subset does not match the
stock snapshot's continuous surface statistics in most stages (for example,
torus 0-12 minimum-D continuous distance 0.000804 versus stock 0.000550; only
rounded_cube 7-16 D-only passes both continuous checks, with 5/8 SSE wins).
The max-normalized weights are dataset-dependent and the fixed rule can
suppress image gains (rounded_cube 0-6: 5/8 SSE wins, 4/8 SSIM). Constraint
handling therefore does not transfer as a fixed weight rule.

## Scope, limits and reproduction

Exploratory development measurement on one primary fixture plus two small
closed repository sample assets; the penalty grid was inspected on Monkey
before fixing the summary; continuous quadrature is a deterministic
three-point estimate, not a bound; no uncertainty interval, hardware timing,
held-out confirmation asset, or novelty claim. The view-dependent prior-art
caveat in
`docs/manymesh/VIEW_DEPENDENT_IMAGE_ERROR_LOD_PRIOR_ART_DELTA_20261229.md` is
unchanged.

Receipts: `out/endpoint-regularized-selection-20261231.json` (create-only,
229.8 s) and `out/endpoint-regularized-sse-20261231.json` (SSE-change summary).
Reproduction from the repository root:

```powershell
python -I tools/mmtrain/measure_endpoint_regularized_selection.py
python -I tools/mmtrain/summarize_endpoint_regularized_sse.py
```

# Iterative direction reweighting versus isotropic mean on welded assets, 2026-12-22

**Decision.** Testing whether a min-max-style direction reweighting of the
static selector raises the number of scoring-view wins closes the hypothesis
negatively on croissant, sweet_potato and crowbar_01 (15 eligible budgets, 120
view cells). With per-direction additive rendered costs over the 12 fixed
icosahedral directions, iteratively upweighting directions where the current
selection performs poorly (weights `exp(1.5 z)` with `z` the clipped
standardized selected cost; 1 and 4 iterations) reduces scoring-view wins from
88 to 71 and 70 out of 120 and reduces budget-gate passes from 3 sampled / 6
continuous (mean) to 2/2 (1 iteration) and 1/2 (4 iterations). Only one
marginal improvement appears (crowbar_01 0-2 passes the sampled gate under one
reweighting iteration while failing under the mean). The isotropic mean plus
N(0.01) penalty remains the better static rule; the gate's wins deficit is not
repaired by equalizing selection directions.

## Aggregate results (3 assets, 15 budgets, 120 view cells)

| Variant | Strict view wins | Pooled SSE pass | Image checks pass | Sampled gate | Continuous gate |
|---|---:|---:|---:|---:|---:|
| mean (frozen ico12 + N 0.01) | 88 | 11 | 7 | 3 | 6 |
| reweighted, 1 iteration | 71 | 4 | 6 | 2 | 2 |
| reweighted, 4 iterations | 70 | 6 | 4 | 1 | 2 |

Per-asset strict wins (mean / 1 iter / 4 iter): croissant 32 / 18 / 21;
sweet_potato 28 / 25 / 20; crowbar_01 28 / 28 / 29. Sampled-gate passes:
croissant 1 / 0 / 0; sweet_potato 1 / 0 / 0; crowbar_01 1 / 2 / 1.

## Scope and limits

Position-welded geometry-only PolyHaven assets; sector-normalized exchange
eligibility; one fixed reweighting schedule (beta 1.5, 12 icosahedral
directions, clipped z) on the frozen weight; 48x48 four-sample CPU rasterizer;
eight oblique scoring views; sampled and continuous surface checks recorded
separately. No held-out, hardware, complete-cost or novelty claim. Receipt
(create-only): `out/endpoint-welded-viewbalance-croissant_sweet_potato_crowbar_01-20261222.json`
(133.6 s). Reproduction from the repository root:

```powershell
python -I tools/mmtrain/scan_endpoint_welded_view_balance.py croissant sweet_potato crowbar_01
```

# Exploratory geometry-penalized view-dependent endpoint selection, 2026-12-29

**Decision.** Close the fixed linear geometric-penalty form of the constrained
in-view selection. Across a frozen 8-configuration grid (penalties N and D,
`lambda in {0.02, 0.05, 0.1, 0.2}` after normalizing each term to unit maximum
absolute value), all 40 cells kept strict SSE wins and all 40 kept SSIM, FLIP
and XOR no worse than stock, but sampled distance/normal checks passed in only
15-24 of 40 cells and the six-check count stayed at 9-12 of 40. One cell pair
(penalty D at 9,348 faces) passed all eight views on all checks. This is an
exploratory follow-up; the lambda grid was chosen after a single lambda probe
was inspected, so it is not a pre-registered gate. It opens no candidate.

## Grid results

Cells are the 40 (budget, diagonal view) pairs of the frozen trace; checks are
the same per-cell conditions as the 2026-12-28 measurement (strict SSE lower,
SSIM >=, gray FLIP <=, XOR <=, sampled distance <=, sampled normal agreement >=
stock).

| Penalty : lambda | SSE/SSIM/FLIP/XOR pass | Distance pass | Normal pass | All six checks |
|---|---:|---:|---:|---:|
| N : 0.02 | 40 / 40 / 40 / 40 | 20 | 24 | 11 |
| N : 0.05 | 40 / 40 / 40 / 40 | 23 | 22 | 11 |
| N : 0.1 | 40 / 40 / 40 / 40 | 21 | 22 | 11 |
| N : 0.2 | 40 / 40 / 40 / 40 | 24 | 21 | 12 |
| D : 0.02 | 40 / 40 / 40 / 40 | 18 | 23 | 10 |
| D : 0.05 | 40 / 40 / 40 / 40 | 15 | 24 | 9 |
| D : 0.1 | 40 / 40 / 40 / 40 | 15 | 24 | 9 |
| D : 0.2 | 40 / 40 / 39 / 40 | 16 | 23 | 9 |

Per-budget all-check counts for the best configuration (N : 0.2): 5, 3, 1, 1,
2 of 8 views at 15,252, 14,268, 12,792, 11,316 and 9,348 faces. Penalty D at
every lambda passes all eight views at 9,348 faces but 0-1 views at 12,792 and
11,316 faces. The linear penalty therefore does not restore the sampled surface
constraints; a constrained subset selection would need a different mechanism
(such as explicit inequality budgets or a nonlinear surface-deviation term).

## Scope and receipt

Same single frozen Monkey fixture, 48×48 four-sample gray headlight CPU
rasterizer, eight diagonal views, 20,000-sample surface statistics (seed
20261221), and archived N/D per-operation costs from
`endpoint-geometric-selection-20261226.json`. No uncertainty interval, hardware
timing, held-out data, or novelty claim. The view-dependent prior-art caveat in
`docs/manymesh/VIEW_DEPENDENT_IMAGE_ERROR_LOD_PRIOR_ART_DELTA_20261229.md`
is unchanged.

Receipt: `out/endpoint-constrained-selection-20261229.json` (create-only,
51.1 s). Reproduction from the repository root:

```powershell
python -I tools/mmtrain/measure_endpoint_constrained_selection.py
```

# Relative-scaled geometric penalty for in-view endpoint selection (exploratory), 2026-12-31

**Decision.** Replacing max-normalized penalties by stage-relative terms
`lin/max|lin| + 5 * (D/Dmin) + 0.5 * (N/Nmin)` reproduces the Monkey
regularization result in a scale-free form: 40/40 strict SSE wins (39/40 at
<=95% of stock), continuous normal agreement 40/40 and continuous distance
34/40, with all six checks in 32/40 cells (8/8 at 15,252, 8/8 at 14,268, 7/8
at 12,792, 7/8 at 11,316, 2/8 at 9,348) and mean SSE change -44.4%. The same
rule does not transfer to torus and rounded_cube: 0/40 cells pass all checks
(continuous distance 6/40, normal 20/40), and at rounded_cube 0-6 the penalty
overwhelms small linear terms (mean SSE +270.6%). This is exploratory; the
weights were chosen after inspecting a relative-weight scan on Monkey, and no
candidate is cleared.

## Monkey fixture (40 budget-view cells)

`Dmin` and `Nmin` are the exact per-stage knapsack minima of the additive
geometric costs. Checks use the frozen image metrics and the deterministic
continuous-triangle quadrature (`audit_endpoint_surface.Surface/directed`).

| Cells | Strict SSE | <=95% SSE | SSIM | FLIP | XOR | Distance | Normal | All checks | Mean SSE change |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 40 | 40 | 39 | 39 | 39 | 40 | 34 | 40 | 32 | -44.4% |

All-check counts by budget (15,252 / 14,268 / 12,792 / 11,316 / 9,348 faces):
8, 8, 7, 7, 2. All 40 selected meshes reach the exact target face count and
pass the boundary audit. This matches the max-normalized D0.5/N0.25 result
(33/40 all checks; distance 37, normal 35) with a rule that needs no scale
constants other than the stage's own minima.

## Second assets under the same rule

| Asset, stage | Strict SSE | SSE95 | SSIM | FLIP | XOR | Distance | Normal | All | Mean SSE change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| torus 0-12 | 8 | 8 | 8 | 8 | 6 | 0 | 0 | 0 | -52.4% |
| torus 12-16 | 8 | 8 | 8 | 8 | 7 | 6 | 0 | 0 | -17.3% |
| rounded_cube 0-6 | 3 | 3 | 3 | 2 | 8 | 0 | 8 | 0 | +270.6% |
| rounded_cube 6-7 | 6 | 2 | 8 | 5 | 8 | 0 | 4 | 0 | -0.5% |
| rounded_cube 7-16 | 8 | 8 | 8 | 8 | 7 | 0 | 8 | 0 | -51.8% |
| **Total** | **33** | **29** | **35** | **31** | **36** | **6** | **20** | **0** | — |

The transfer failure has two causes identified in the 2026-12-31 receipts:
(1) on these small assets the linear image terms are tiny relative to the
relative geometric terms at some stages, so a fixed relative weight can
suppress the image gain outright; and (2) the geometry-only (minimum-D) subset
already fails the stock snapshot's continuous surface checks on most stages of
these assets, which no weighting can repair.

## Scope, limits and reproduction

Exploratory grid; weights chosen after inspecting Monkey relative scans; single
primary fixture plus two small closed repository assets; continuous quadrature
is a deterministic three-point estimate, not a bound; no uncertainty interval,
hardware timing, held-out confirmation asset, or novelty claim. View-dependent
prior-art caveat unchanged.

Receipt: `out/endpoint-relative-penalty-20261231.json` (create-only, 61.7 s).
Reproduction from the repository root:

```powershell
python -I tools/mmtrain/measure_endpoint_relative_penalty_selection.py
```

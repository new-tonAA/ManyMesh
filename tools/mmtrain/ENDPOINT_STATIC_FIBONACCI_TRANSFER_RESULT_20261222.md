# Dense Fibonacci-direction static selector on second-asset pattern stages, 2026-12-22

**Decision.** Replacing the 12 icosahedral directions with 48 Fibonacci-sphere
directions (none within 2 degrees of the eight scoring diagonals) under the
same frozen relative normal penalty (0.01) and Monkey-pattern stage path
(indices 0-2-4-8-11-15) changes the second-asset totals only slightly: 64
eligible cells give 47 strict SSE wins, 44 at <=95% SSE, 49 SSIM, 47 FLIP, 48
XOR, 48 surface-distance, 40 surface-normal and 14 all-check cells (the 12
direction set gave 48/45/53/46/50/40/24/16). Surface-constraint pass counts
rise (distance 48 vs 40, normal 40 vs 24) and torus 0-2 improves to 5/8
all-check views, but transfer remains partial at best and two rounded_cube
stages remain exchange-ineligible. Denser isotropic sampling does not make the
static selector a general method.

## Per-stage results (8 diagonal views each)

| Asset, stage | Target faces | Strict SSE | <=95% SSE | SSIM | FLIP | XOR | Distance | Normal | All checks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| torus 0-2 | 1,116 | 5 | 4 | 6 | 5 | 8 | 8 | 8 | 5 |
| torus 2-4 | 1,044 | 4 | 4 | 3 | 4 | 4 | 8 | 0 | 0 |
| torus 4-8 | 936 | 1 | 1 | 1 | 1 | 2 | 8 | 0 | 0 |
| torus 8-11 | 810 | 8 | 8 | 8 | 7 | 2 | 8 | 8 | 2 |
| torus 11-15 | 684 | 7 | 4 | 7 | 7 | 8 | 8 | 0 | 0 |
| rounded_cube 0-2 | 1,164 | 6 | 7 | 8 | 8 | 8 | 0 | 8 | 0 |
| rounded_cube 2-4 | - | ineligible (negative savings) | | | | | | | |
| rounded_cube 4-8 | 984 | 8 | 8 | 8 | 8 | 8 | 0 | 8 | 0 |
| rounded_cube 8-11 | 858 | 8 | 8 | 8 | 7 | 8 | 8 | 8 | 7 |
| rounded_cube 11-15 | - | ineligible (zero saving) | | | | | | | |
| **Total (64 cells)** | | **47** | **44** | **49** | **47** | **48** | **48** | **40** | **14** |

Distance and normal require both sampled and continuous surface statistics.
All selected meshes reached the exact target face count and passed the boundary
audit.

## Interpretation

- The dense direction set improves surface-constraint satisfaction on torus
  (distance 8/8 on every stage, normal 8/8 on 0-2 and 8-11, vs mostly 0/8 with
  12 directions), so part of the earlier constraint failure was estimator
  resolution. It does not fix the image wins on torus 4-8 (1/8 strict SSE) and
  leaves rounded_cube 4-8 at 0/8 all-check cells because continuous distance
  fails there even though image checks are 8/8.
- Combined with the feasibility sampling, transfer failure is dominated by the
  exchange lattice's geometry relative to the stock snapshots and by
  asset-dependent stage eligibility, not only by the direction set.
- The static exchange-knapsack candidate remains not cleared; the Monkey 5/5
  sampled-gate pass is fixture-specific.

## Scope, limits and reproduction

Exploratory transfer probe on two small closed repository assets with frozen
weights, the Monkey path pattern, and a deterministic 48-direction Fibonacci
set; no uncertainty interval, hardware timing, independent confirmation asset,
or novelty claim. Receipt: `out/endpoint-static-fibonacci-transfer-20261222.json`
(create-only, 135.8 s). Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_static_fibonacci_transfer.py
```

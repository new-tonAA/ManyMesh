# Frozen static multi-view rule on Monkey-pattern second-asset stages, 2026-12-22

**Decision.** The earlier transfer probe compared the Monkey static rule
(ico12 + N 0.01) against second-asset stages spanning 6-12 grid steps, much
wider than the 2-4 step stages used for Monkey. Re-running the frozen rule on
the same relative path pattern as Monkey (grid indices 0, 2, 4, 8, 11, 15,
covering 100% to about 53% of source faces) still does not give a general
transfer: across 64 eligible cells (torus 5 stages, rounded_cube 3 stages;
rounded_cube 2-4 and 11-15 are not exchange-eligible) the rule gives 48 strict
SSE wins, 45 cells at <=95% SSE, and 16 all-check cells. Two rounded_cube
middle stages pass 7/8 all-check views each; all other stages pass 0-2 of 8.

## Per-stage results (8 diagonal views each)

| Asset, stage | Fine -> coarse faces | Target faces | Ops | Strict SSE | <=95% SSE | SSIM | FLIP | XOR | Distance | Normal | All checks |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| torus 0-2 | 1,152 -> 1,080 | 1,116 | 36 | 4 | 4 | 4 | 2 | 8 | 0 | 0 | 0 |
| torus 2-4 | 1,080 -> 1,008 | 1,044 | 35 | 4 | 3 | 4 | 4 | 4 | 0 | 0 | 0 |
| torus 4-8 | 1,008 -> 864 | 936 | 69 | 3 | 3 | 7 | 1 | 4 | 0 | 0 | 0 |
| torus 8-11 | 864 -> 756 | 810 | 54 | 8 | 8 | 8 | 8 | 2 | 8 | 8 | 2 |
| torus 11-15 | 756 -> 612 | 684 | 45 | 7 | 4 | 7 | 8 | 8 | 8 | 0 | 0 |
| rounded_cube 0-2 | 1,200 -> 1,128 | 1,164 | 23 | 6 | 7 | 8 | 8 | 8 | 8 | 0 | 0 |
| rounded_cube 2-4 | 1,128 -> 1,056 | - | - | ineligible (negative savings, peak 14) | | | | | | | |
| rounded_cube 4-8 | 1,056 -> 912 | 984 | 35 | 8 | 8 | 7 | 8 | 8 | 8 | 8 | 7 |
| rounded_cube 8-11 | 912 -> 804 | 858 | 48 | 8 | 8 | 8 | 7 | 8 | 8 | 8 | 7 |
| rounded_cube 11-15 | 804 -> 684 | - | - | ineligible (zero saving) | | | | | | | |
| **Total (64 eligible cells)** | | | | **48** | **45** | **53** | **46** | **50** | **40** | **24** | **16** |

All selected meshes reached the exact target face count and passed the source
boundary audit. Distance and normal require both the sampled and continuous
surface statistics to hold.

## Interpretation

- With stage widths matched to the Monkey construction, the static rule shows
  partial transfer on the middle rounded_cube stages (4-8 and 8-11: 7/8
  all-check views each, 8/8 strict SSE wins) but fails on torus and on the
  first rounded_cube stage (normal 0/8). The earlier wide-stage transfer test
  (0/40 all-check cells) overstated incomparability of stages but the overall
  conclusion is unchanged: the rule is not a general, asset-independent method.
- Exchange eligibility itself is asset-dependent: two of the five path stages
  on rounded_cube are not valid exchange decompositions (negative or zero
  savings), so the ladder construction needs asset-aware path selection.
- No candidate is cleared; the next requirement remains a transferable selector
  and held-out confirmation assets.

## Scope, limits and reproduction

Exploratory transfer probe on two small closed repository assets with frozen
weights and the Monkey path pattern; continuous and sampled surface statistics
both required; no uncertainty interval, hardware timing, independent
confirmation asset, or novelty claim. Receipt:
`out/endpoint-static-multiview-transfer-pattern-20261222.json` (create-only,
78.7 s). Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_static_multiview_transfer_pattern.py
```

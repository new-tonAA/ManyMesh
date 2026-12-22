# Baseline-anchored directional rebalancing, 2026-12-22

**Decision.** Guiding the static exchange knapsack directly against the
same-face meshopt stock mesh's per-direction rendered SSE on the 12 selection
directions (hinge target at most 0.95x stock per direction, iteratively
reweighted for 6 iterations) does not improve scoring-view outcomes and is
worse than the frozen isotropic mean rule on croissant, sweet_potato and
crowbar_01 (15 eligible budgets, 120 view cells). Strict wins fall from 88 to
74, pooled-SSE passes from 11 to 6, image-check passes from 7 to 5, sampled
gate passes from 3 to 2 and continuous gate passes from 6 to 2. The hinge
value oscillates across iterations, and the rebalancing trades overall image
quality for a few marginally improved directions. Close this hypothesis.

## Aggregate results (3 assets, 15 budgets, 120 view cells)

| Variant | Strict view wins | Pooled SSE pass | Image pass | Sampled gate | Continuous gate |
|---|---:|---:|---:|---:|---:|
| mean (frozen ico12 + N 0.01) | **88** | **11** | **7** | **3** | **6** |
| baseline-anchored IRLS (6 iterations) | 74 | 6 | 5 | 2 | 2 |

Stage-level exceptions: crowbar_01 0-2 gains the sampled gate under anchoring
(7/8 wins, pooled -100.0%; mean passes continuous only); crowbar_01 2-4 passes
both gates under both variants; crowbar_01 11-15 rises from 5 to 6 wins
(pooled -17.8%). All other stages degrade (for example croissant 2-4 from 7/8
wins and both gates to 4/8 and neither; sweet_potato 4-8 from 6/8 and both
gates to 4/8 and neither).

## Definition used

Per direction `d` (12 fixed icosahedral directions): `fine_rel_d` and
`stock_rel_d` are the actual rendered SSE of the fine snapshot and stock
relative to the source reference; each group's linear delta is normalized by
`max(stock_d, 1)`. Starting from the frozen mean selection, iteration computes
`hinge_d = max(0, predicted_rel_d - 0.95)`, weights
`w_d = hinge_d / mean(hinge)` (or uniform if all zero), solves the exact
savings knapsack with linear cost `sum_d w_d L_rel[d,g]` normalized by its
peak plus `0.01 * N/Nmin`, and repeats six times. The last selection is
scored. Every selected mesh passed the strict topology/boundary audit.

## Scope and limits

Three position-welded geometry-only PolyHaven assets; sector-normalized
exchange eligibility; the anchor and the selection both use the 12 selection
directions (not the eight scoring views); 48x48 four-sample CPU rasterizer;
sampled and continuous surface statistics recorded separately. No held-out,
hardware, complete-cost or novelty claim. Receipt (create-only):
`out/endpoint-anchor-croissant_sweet_potato_crowbar_01-20261222.json`
(132.2 s). Reproduction from the repository root:

```powershell
python -I tools/mmtrain/scan_endpoint_anchor_selection.py croissant sweet_potato crowbar_01
```

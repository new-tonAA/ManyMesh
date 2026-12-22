# Additive rendered-error prediction audit and portfolio re-ranking, 2026-12-22

**Decision.** Auditing the static selector's linear rendered-error model on
croissant and sweet_potato (10 eligible budgets, 12 fixed icosahedral
directions) shows that the additive `score.deltas` prediction overestimates the
actual rendered SSE change of the selected subset by 1.30-1.64x pooled across
directions, while preserving direction rank (per-stage direction correlation
0.71-0.97; worst per-direction relative error 103% at croissant 8-11). A
self-contained portfolio of 20-31 exact-savings knapsack candidates per stage
(direction-weighted and penalty variants) re-ranked by exact 12-direction
rendered SSE does not materially improve the scoring results: over 10 budgets,
80 view cells, strict wins are 60 (mean) versus 57 (reranked), pooled-SSE
passes 8 versus 7, image-check passes 4 versus 6, sampled-gate passes 2 versus
2 and continuous-gate passes 4 versus 5. Individual stages trade places
(sweet_potato 2-4 gains both gates under re-ranking while sweet_potato 4-8
loses both; croissant 4-8 gains the continuous gate). Linearization error is
not the primary blocker of the frozen static selector.

## 1. Linear prediction audit (12 selection directions)

| Asset, stage | Target | Selected ops | Direction corr | Pooled12 pred/actual |
|---|---:|---:|---:|---:|
| croissant 0-2 | 1,928 | 27 | 0.930 | 1.31 |
| croissant 2-4 | 1,804 | 25 | 0.897 | 1.32 |
| croissant 4-8 | 1,618 | 40 | 0.868 | 1.30 |
| croissant 8-11 | 1,402 | 37 | 0.714 | 1.40 |
| croissant 11-15 | 1,184 | 39 | 0.940 | 1.49 |
| sweet_potato 0-2 | 1,980 | 26 | 0.966 | 1.38 |
| sweet_potato 2-4 | 1,856 | 23 | 0.775 | 1.31 |
| sweet_potato 4-8 | 1,670 | 35 | 0.883 | 1.43 |
| sweet_potato 8-11 | 1,454 | 36 | 0.851 | 1.50 |
| sweet_potato 11-15 | 1,236 | 33 | 0.948 | 1.64 |

Per-direction pred/actual ratios range 0.52-2.03; actual deltas are positive
(worse than fine) in all but one direction of sweet_potato 11-15, where both
predicted and actual signs are negative. The additive model is a biased but
rank-preserving approximation.

## 2. Portfolio re-ranking vs frozen mean

| Variant | Budgets | Cells | Strict wins | Pooled SSE pass | Image pass | Sampled gate | Continuous gate |
|---|---:|---:|---:|---:|---:|---:|---:|
| mean (frozen ico12 + N 0.01) | 10 | 80 | 60 | 8 | 4 | 2 | 4 |
| portfolio re-ranked by exact 12-dir SSE | 10 | 80 | 57 | 7 | 6 | 2 | 5 |

Portfolio candidate families: uniform mean + N penalty; each single
direction; leave-one-direction-out; opposite direction pairs; uniform mean
with zero and 5x N penalty. Unique subsets per stage: 20-31. All selected
meshes passed the strict topology/boundary audit.

## Scope and limits

Two position-welded geometry-only PolyHaven assets; sector-normalized exchange
eligibility; the portfolio is evaluated against the same 12 selection
directions (not the scoring views); 48x48 four-sample CPU rasterizer; sampled
and continuous surface statistics recorded separately. No held-out, hardware,
complete-cost or novelty claim. Receipts (create-only):

- `out/endpoint-linear-prediction-croissant_sweet_potato-20261222.json`
  (76.9 s);
- `out/endpoint-portfolio-croissant_sweet_potato-20261222.json` (123.2 s).

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/audit_endpoint_linear_prediction.py croissant sweet_potato
python -I tools/mmtrain/scan_endpoint_portfolio_rerank.py croissant sweet_potato
```

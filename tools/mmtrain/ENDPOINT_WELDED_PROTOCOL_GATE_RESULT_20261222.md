# Protocol budget-gate evaluation with split surface metrics on welded PolyHaven assets, 2026-12-22

**Decision.** Re-evaluating the three welded PolyHaven assets
(croissant, sweet_potato, carved_wooden_elephant) with the frozen static
selector under the original budget-level protocol gate and recording sampled
and continuous surface statistics separately shows that no asset reaches the
required four of five budgets under either surface definition. Per-budget gate
passes: sampled-surface (binding per the endpoint protocol) 2 of 15 budgets
(croissant 2-4, sweet_potato 4-8); continuous-surface (post-hoc diagnostic)
6 of 15; both 2 of 15. Per-view all-check counts are 18/120 sampled, 33/120
continuous and 14/120 both. The two surface definitions disagree on several
budgets and neither yields a transfer pass, so the frozen static candidate
remains not cleared.

## Per-budget protocol gate (five stages per asset)

Gate: pooled eight-view SSE at most 95% of stock, at least 6/8 strict view
wins, mean SSIM no worse, mean gray LDR-FLIP no worse, total XOR no worse, and
surface distance/normal no worse under the named surface statistic.

| Asset, stage | Target faces | Pooled SSE change | Wins | Image checks | Sampled dist/N | Continuous dist/N | Sampled gate | Continuous gate |
|---|---:|---:|---:|---|---|---|---|---|
| croissant 0-2 | 1,928 | +13.3% | 5 | fail | fail / pass | fail / fail | fail | fail |
| croissant 2-4 | 1,804 | -15.3% | 7 | pass | pass / pass | pass / pass | **pass** | **pass** |
| croissant 4-8 | 1,618 | -13.6% | 7 | fail (XOR) | fail / pass | pass / pass | fail | fail |
| croissant 8-11 | 1,402 | -7.6% | 6 | pass | pass / fail | pass / pass | fail | **pass** |
| croissant 11-15 | 1,184 | -5.3% | 7 | fail (XOR) | pass / pass | pass / pass | fail | fail |
| sweet_potato 0-2 | 1,980 | +51.7% | 1 | fail | fail / fail | fail / fail | fail | fail |
| sweet_potato 2-4 | 1,856 | -14.9% | 6 | fail (FLIP) | pass / pass | pass / pass | fail | fail |
| sweet_potato 4-8 | 1,670 | -12.5% | 6 | pass | pass / pass | pass / pass | **pass** | **pass** |
| sweet_potato 8-11 | 1,454 | -10.2% | 7 | pass | fail / pass | pass / pass | fail | **pass** |
| sweet_potato 11-15 | 1,236 | -17.2% | 8 | fail (XOR) | pass / pass | pass / pass | fail | fail |
| carved 0-2 | 2,666 | -51.8% | 5 | pass | pass / pass | fail / fail | fail | fail |
| carved 2-4 | 2,494 | -2.2% | 3 | fail | pass / pass | fail / pass | fail | fail |
| carved 4-8 | 2,236 | -6.0% | 5 | fail | fail / fail | fail / pass | fail | fail |
| carved 8-11 | 1,936 | -6.6% | 6 | pass | fail / pass | pass / pass | fail | **pass** |
| carved 11-15 | 1,634 | -11.2% | 7 | pass | pass / fail | pass / pass | fail | **pass** |

Totals: sampled gate 2/15 budgets, continuous gate 6/15, both 2/15. Per
asset: croissant 1/5 sampled and 2/5 continuous; sweet_potato 1/5 and 2/5;
carved_wooden_elephant 0/5 and 2/5. No asset reaches 4/5.

## Interpretation

- Under the original protocol's binding sampled-surface definition, only two of
  fifteen budgets pass and no asset comes close to the four-of-five transfer
  requirement. The earlier combined-both counts (14/120 per-view all checks)
  are consistent with this split analysis (14 both, 18 sampled, 33 continuous).
- The sampled and continuous surface statistics disagree on individual budgets
  (for example croissant 8-11 normal fails sampled but passes continuous;
  carved 0-2 passes sampled but fails continuous), so any future gate must fix
  the binding surface statistic before scoring.
- The frozen static exchange-knapsack candidate remains not cleared.

## Scope and limits

Position-welded geometry-only assets, frozen selector (ico12 + N 0.01),
Monkey-pattern stages, 48x48 four-sample CPU rasterizer, eight oblique views,
deterministic three-point continuous quadrature and 20,000-sample surface
statistics (seed 20261221). No uncertainty interval, hardware timing,
complete-frame cost, independent licensed confirmation, or novelty claim.
Receipt: `out/endpoint-welded-protocol-croissant_sweet_potato_carved_wooden_elephant-20261222.json`
(create-only, 153.4 s). Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_welded_protocol_gate.py
```

# Oracle stage/bracket ceiling scan on croissant, 2026-12-22

**Decision.** Scanning all 28 snapshot pairs spanning 2 or 4 grid steps across
the 17-level grid of croissant (1,990 faces, step 62; every midpoint target is
a grid level and every config is exchange-eligible with sector-normalized
validity) shows that the frozen static selector passes the sampled-surface
budget gate on 6 distinct target budgets: 1,866 faces (pair 0-4, span 4),
1,804 (2-4, span 2), 1,680 (4-6, span 2), 1,370 (9-11, span 2), 1,308 (9-13,
span 4) and 1,246 (11-13, span 2). Continuous-surface gate passes occur in
14 of 28 configs. The oracle stage/bracket ceiling therefore exceeds the
required four-of-five budget gate on this asset (6 of 15 distinct target
levels), whereas the fixed Monkey path passes only 1 of 5 budgets (2-4).
The transfer failure on croissant is partly a stage/bracket construction-
selection problem, not an intrinsic failure of the exchange mechanism; the
open task is a source-only rule that selects these configurations without
seeing scoring outcomes.

## All 28 configurations (S = sampled gate, C = continuous gate)

| Pair | Span | Target | Wins | Pooled SSE change | S | C |
|---|---:|---:|---:|---:|---|---|
| 0-2 | 2 | 1,928 | 5 | +13.3% | fail | fail |
| 1-3 | 2 | 1,866 | 5 | -7.5% | fail | fail |
| 2-4 | 2 | 1,804 | 7 | -15.3% | **pass** | **pass** |
| 3-5 | 2 | 1,742 | 4 | -6.2% | fail | fail |
| 4-6 | 2 | 1,680 | 6 | -14.6% | **pass** | **pass** |
| 5-7 | 2 | 1,618 | 8 | -8.1% | fail | pass |
| 6-8 | 2 | 1,556 | 8 | -10.7% | fail | pass |
| 7-9 | 2 | 1,494 | 6 | -7.7% | fail | pass |
| 8-10 | 2 | 1,432 | 7 | -6.4% | fail | fail |
| 9-11 | 2 | 1,370 | 8 | -6.9% | **pass** | **pass** |
| 10-12 | 2 | 1,308 | 6 | -2.7% | fail | fail |
| 11-13 | 2 | 1,246 | 7 | -6.9% | **pass** | **pass** |
| 12-14 | 2 | 1,184 | 6 | -3.1% | fail | fail |
| 13-15 | 2 | 1,122 | 6 | -5.7% | fail | pass |
| 14-16 | 2 | 1,060 | 5 | -5.0% | fail | fail |
| 0-4 | 4 | 1,866 | 6 | -7.0% | **pass** | fail |
| 1-5 | 4 | 1,804 | 6 | -15.5% | fail | pass |
| 2-6 | 4 | 1,742 | 7 | -6.6% | fail | fail |
| 3-7 | 4 | 1,680 | 7 | -17.2% | fail | fail |
| 4-8 | 4 | 1,618 | 7 | -13.6% | fail | fail |
| 5-9 | 4 | 1,556 | 8 | -11.3% | fail | fail |
| 6-10 | 4 | 1,494 | 6 | -10.3% | fail | pass |
| 7-11 | 4 | 1,432 | 6 | -7.7% | fail | pass |
| 8-12 | 4 | 1,370 | 8 | -8.7% | fail | pass |
| 9-13 | 4 | 1,308 | 7 | -7.3% | **pass** | **pass** |
| 10-14 | 4 | 1,246 | 4 | -5.1% | fail | fail |
| 11-15 | 4 | 1,184 | 7 | -5.3% | fail | fail |
| 12-16 | 4 | 1,122 | 7 | -7.9% | fail | pass |

Passing targets and spans: 1,866 (span 4), 1,804 (span 2), 1,680 (span 2),
1,370 (span 2), 1,308 (span 4), 1,246 (span 2). At the same target the choice
of span matters: 1,866 passes at span 4 but not span 2 (which loses on wins
5/8 despite passing both surface definitions); 1,804 passes at span 2 but not
span 4 (sampled distance fails); 1,680 passes at span 2 but not span 4
(sampled normal fails); 1,308 passes at span 4 but not span 2 (image and
pooled fail). Many failing configs satisfy all image and continuous checks and
fail only the sampled distance or normal (for example 5-7, 6-8, 7-9, 13-15
span 2; 1-5, 6-10, 7-11, 8-12, 12-16 span 4).

## Scope and limits

Single position-welded geometry-only PolyHaven asset; frozen selector (ico12 +
N 0.01); sector-normalized exchange eligibility; all 28 configs exchange-
eligible with no snapshot failures; 48x48 four-sample CPU rasterizer; eight
oblique views; sampled and continuous surface statistics recorded separately.
The passing configurations were identified post hoc from scoring outcomes and
are a ceiling, not a selection rule. No held-out, hardware, complete-cost or
novelty claim. Receipt (create-only):
`out/endpoint-bracket-ceiling-croissant-20261222.json` (282.0 s). Reproduction
from the repository root:

```powershell
python -I tools/mmtrain/scan_endpoint_bracket_ceiling.py croissant
```

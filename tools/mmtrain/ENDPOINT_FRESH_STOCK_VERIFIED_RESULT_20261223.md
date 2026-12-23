# Stock-verified exchange selection: development test on the fresh cohort, 2026-12-23

**Decision.** A stock-verified variant of the static exchange selector —
which uses the same-face meshoptimizer stock mesh offline as a build-time
surface reference, keeps only exact-budget candidate subsets whose sampled
20,000-point surface distance/normal are no worse than stock, and among them
minimizes actual 12-direction rendered SSE — does not clear the fresh-cohort
asset gate in development. On the eight weld-and-audit-passing fresh PolyHaven
assets (already exposed by the 2026-12-23 frozen run), 36 of 86 eligible
configurations have at least one surface-feasible candidate (7 N-penalty
weights: 0, 0.005, 0.01, 0.03, 0.1, 0.3, 1.0), and 16 of those 36 chosen
configurations pass the sampled gate. Even-ladder sampled-gate passes rise
from 7 to 9 across assets (Ottoman_01 1 -> 2, SchoolChair_01 1 -> 2; others
unchanged), but no asset reaches the five-of-seven asset-pass threshold
(maximum GreenChair_01 3/7; Sofa_01 2/7; Ottoman_01 2/7; SchoolChair_01 2/7;
GothicCommode_01, BarberShopChair_01, ammo_box 0/7; anthurium_botany_01 has no
eligible configuration). The variant is closed as a rescue of the static
exchange line on this cohort.

## Per-asset even-level ladder results

| Asset | Faces | Eligible configs | Frozen rule S/7 | Stock-verified S/7 | Stock-verified C/7 | Asset pass |
|---|---:|---:|---:|---:|---:|---|
| BarberShopChair_01 | 4,280 | 3 | 0 | 0 | 0 | no |
| GothicCommode_01 | 3,897 | 11 | 0 | 0 | 1 | no |
| GreenChair_01 | 4,213 | 14 | 3 | 3 | 2 | no |
| Ottoman_01 | 4,240 | 20 | 1 | 2 | 2 | no |
| SchoolChair_01 | 5,072 | 9 | 1 | 2 | 0 | no |
| Sofa_01 | 4,101 | 21 | 2 | 2 | 2 | no |
| ammo_box | 4,382 | 8 | 0 | 0 | 0 | no |
| anthurium_botany_01 | 67,152 | 0 | 0 | 0 | 0 | no |

(Frozen-rule column from `FRESH_COHORT_RESULT_20261223.md`; stock-verified
column from `out/polyhaven-fresh-cohort-20261223/stockverified_gate_report.json`.)

## Definition of the tested variant

Per eligible exchange configuration, compute the fine-to-coarse additive
rendered-error deltas in 12 icosahedral directions and the normal penalty
N/Nmin; generate exact-savings knapsack candidates for N-penalty weights
{0, 0.005, 0.01, 0.03, 0.1, 0.3, 1.0} (deduplicated subsets); reject candidates
whose strict topology/boundary audit fails; compute the 20,000-sample cone
surface distance and normal consistency to the source for each surviving
candidate and for the fresh exact-count meshopt stock; keep the candidates
that are no worse than stock on both sampled statistics; evaluate the actual
12-direction rendered SSE of the feasible candidates (two-pass memory-light
implementation) and select the minimum; if no candidate is feasible, fall back
to the frozen weight 0.01 candidate. The seven-budget ladder per asset then
chooses, for each even level k, the span-2 or span-4 pair preferring
configurations with at least one feasible candidate and minimum actual
12-direction SSE; scoring uses the eight cube-diagonal views and the frozen
sampled-binding gate. All selected meshes passed the strict topology/boundary
audit.

## Scope and limits

Development test only: the fresh cohort was already exposed by the frozen
2026-12-23 evaluation and is not a confirmation set for this variant; a new
unexposed cohort would be required for any claim. The stock reference is the
same-face meshopt v1.3 snapshot generated offline (extra build-time cost of
one stock snapshot plus 20,000-sample surface statistics per candidate);
48x48 four-sample CPU rasterizer; welded geometry only; no hardware timing,
complete-frame cost, strong-baseline comparison, or novelty claim.

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/score_fresh_stock_verified.py GreenChair_01
python -I tools/mmtrain/analyze_fresh_stock_verified.py
```

Tracked report copy: `fresh_cohort_stockverified_report_20261223.json`.

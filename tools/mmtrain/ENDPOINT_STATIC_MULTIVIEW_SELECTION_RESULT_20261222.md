# Static multi-view exact-budget selection on the frozen endpoint decomposition, 2026-12-22

**Decision.** A static, view-independent exact-budget selection scored by
rendered error averaged over 12 fixed **icosahedral** directions (disjoint
from the eight cube-diagonal scoring views), with a small stage-relative
normal penalty (`N` weight 0.01 or `D+N` weight 0.02), passes the original
frozen transfer gate (sampled surface metric, see
[ENDPOINT_MONOTONE_PROTOCOL_20261221.md](ENDPOINT_MONOTONE_PROTOCOL_20261221.md))
on **5/5 budgets** on the Monkey fixture. Under the stricter continuous-surface
diagnostic it passes 3/5: continuous normal agreement fails narrowly at 15,252
and 9,348 faces. The selection weights were chosen after inspecting this
fixture, the fixture is the reused Monkey trace, and fixed-view rendered-error
scoring is close to established image-driven simplification (Lindstrom and
Turk 2000). This is a development result of the exchange-knapsack mechanism,
not a general, held-out, hardware, or novelty result.

## Method summary

For each frozen stage group (independent exchange operations between two
meshoptimizer v1.3 snapshots at the five budgets), one additive cost is formed
per operation:

- average the per-operation additive rendered-SSE linear terms over 12 fixed
  icosahedral view directions, each normalized to unit maximum absolute value;
- add `weight * (N_op / Nmin)` (config `N:0.01`) or `weight * (D_op/Dmin +
  N_op/Nmin)` (config `DN:0.02`), where `D`, `N` are the source-geometry
  patch costs and `Dmin`, `Nmin` are the exact knapsack minima on that stage;
- solve the exact-savings 0-1 knapsack (`score.choose`) for the target count.

No scoring-view direction is used by the selector.

## Results

| Config | Budget faces | Pooled oblique SSE change | View wins | Sampled distance / normal | Continuous distance / normal | Sampled gate | Continuous gate |
|---|---:|---:|---:|---|---|---|---|
| ico12 + N 0.01 | 15,252 | -54.2% | 7 | pass / pass | pass / **fail** | pass | fail |
| ico12 + N 0.01 | 14,268 | -13.4% | 8 | pass / pass | pass / pass | pass | pass |
| ico12 + N 0.01 | 12,792 | -10.3% | 7 | pass / pass | pass / pass | pass | pass |
| ico12 + N 0.01 | 11,316 | -17.0% | 8 | pass / pass | pass / pass | pass | pass |
| ico12 + N 0.01 | 9,348 | -12.0% | 6 | pass / pass | pass / **fail** | pass | fail |
| ico12 + DN 0.02 | 15,252 | -77.7% | 7 | pass / pass | pass / **fail** | pass | fail |
| ico12 + DN 0.02 | 14,268 | -13.6% | 8 | pass / pass | pass / pass | pass | pass |
| ico12 + DN 0.02 | 12,792 | -10.5% | 7 | pass / pass | pass / pass | pass | pass |
| ico12 + DN 0.02 | 11,316 | -16.3% | 8 | pass / pass | pass / pass | pass | pass |
| ico12 + DN 0.02 | 9,348 | -14.4% | 7 | pass / pass | pass / **fail** | pass | fail |

**Pass counts (budgets of 5):** ico12 + N 0.01: sampled 5/5, continuous 3/5.
ico12 + DN 0.02: sampled 5/5, continuous 3/5. Controls: ico12 with no penalty
sampled 3/5, continuous 2/5; the 18 non-corner cube directions with no penalty
sampled 1/5, continuous 3/5. All 20 selected meshes reached the exact target
face count and passed the source boundary audit; SSIM, gray LDR-FLIP and XOR
were no worse than stock in every passing cell (and no image-metric regression
appears in the failing continuous cells either; only the surface normal check
failed there).

## Scope, limits and open questions

- The selector uses rendered error against the full-source reference in 12
  fixed directions; this requires rendering the source and patch sets at a
  selection resolution, in the spirit of Lindstrom and Turk's fixed-view
  rendered cost (20 dodecahedral views; see the
  [prior-art review](../../docs/manymesh/VIEW_DEPENDENT_EXCHANGE_SELECTION_PRIOR_ART_REVIEW_20261231.md)).
  Only the exact-budget knapsack over the commuting exchange decomposition is
  provisionally distinct.
- The penalty configuration and direction set were inspected on this same
  fixture; no independent selection or confirmation asset was scored. Larger
  `N`/`DN` penalties were explored in an exploratory scan and did not jointly
  clear both surface definitions.
- Continuous-normal failures at 15,252 and 9,348 faces are narrow but the
  frozen continuous protocol treats them as failures; a future method needs a
  penalty or constraint form that clears both surface definitions.
- No hardware timing, complete-frame cost, held-out asset, or novelty claim.

Receipt: `out/endpoint-static-multiview-20261222.json` (create-only, 72.0 s).
Reproduction from the repository root:

```powershell
python -I tools/mmtrain/measure_endpoint_static_multiview_selection.py
```

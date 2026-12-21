# Static (view-independent) regularized exchange selection, 2026-12-31

**Decision.** A static, view-independent budget-exact construction from the
frozen exchange decomposition was scanned with the stage-relative cost
`D/Dmin + beta * (N/Nmin)` for beta in {0, 0.01, ..., 0.08}. Under the
continuous-triangle surface checks the best configurations (beta 0.01-0.06)
pass three of five budgets (15,252; 14,268 and 11,316 faces), and under the
original sampled surface checks at most one budget passes. The 12,792-face
budget fails the SSE/win criterion for every beta (best +0.8% pooled SSE at
beta 0), so the frozen >=4/5 gate is not met under either surface definition.
Close this static view-independent form of exchange selection as a method
claim.

## Results per beta

A budget passes when pooled eight-view SSE is at least 5% below the same-face
stock snapshot, at least six of eight views have lower SSE, and mean SSIM,
gray LDR-FLIP, XOR and the surface checks (both continuous and sampled
definitions) are no worse than stock.

| beta | Continuous-surface pass | Sampled-surface pass | Passing budgets (continuous) |
|---:|---:|---:|---|
| 0 | 2/5 | 1/5 | 15,252; 14,268 |
| 0.01 | **3/5** | 1/5 | 15,252; 14,268; 11,316 |
| 0.02 | **3/5** | 0/5 | 15,252; 14,268; 11,316 |
| 0.03 | **3/5** | 0/5 | 15,252; 14,268; 11,316 |
| 0.04 | **3/5** | 0/5 | 15,252; 14,268; 11,316 |
| 0.05 | **3/5** | 0/5 | 15,252; 14,268; 11,316 |
| 0.06 | **3/5** | 0/5 | 15,252; 14,268; 11,316 |
| 0.08 | 2/5 | 0/5 | 14,268; 11,316 |

Pooled SSE changes at beta 0.01: -17.3% (15,252 faces, 6 wins), -31.0%
(14,268, 7 wins), +1.9% (12,792, 4 wins), -12.1% (11,316, 6 wins), -13.9%
(9,348, 6 wins, but continuous normal and sampled distance fail). At beta 0,
the 9,348-face budget passes only under the sampled definition and the 15,252
and 14,268 budgets only under the continuous definition; the two surface
metric definitions disagree on individual budgets.

## Interpretation

The static selector already gives large pooled image reductions at three
budgets with exact face counts and boundary legality, but cannot clear the
frozen gate: the 12,792-face budget never reaches a 5% reduction and the
9,348-face budget fails the normal/wins checks at every beta tested. A static
construction would need a different budget-dependent constraint mechanism
than a single beta, and its novelty against exchange/product simplification
literature has not been reviewed. The receipt-backed conclusion here is
limited to closing this fixed-beta static form.

## Scope, limits and reproduction

Exploratory scan on the single frozen Monkey fixture; beta values were
inspected before this summary; continuous quadrature is a deterministic
three-point estimate; sampled surface metrics use the frozen 20,000-sample
statistic (seed 20261221). No uncertainty interval, hardware timing, held-out
asset, or novelty claim. Receipt:
`out/endpoint-static-regularized-20261231.json` (create-only, 45.0 s).
Reproduction from the repository root:

```powershell
python -I tools/mmtrain/measure_endpoint_static_regularized_selection.py
```

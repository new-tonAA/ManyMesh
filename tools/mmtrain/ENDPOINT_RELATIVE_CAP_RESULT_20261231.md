# Relative geometric-cost cap for in-view endpoint selection (exploratory), 2026-12-31

**Decision.** A scale-free geometric cap `G <= (1 + epsilon) G_min`, where
`G = Dsum/Dmin + Nsum/Nmin` and `G_min` is the exact knapsack minimum of `G`
for the stage, is feasible in 40/40 Monkey cells for all tested epsilon
(0.05, 0.1, 0.2, 0.4) and keeps 38-40/40 strict SSE wins, but it behaves as a
normal-oriented constraint: continuous normal agreement passes 39-40/40 cells
while continuous distance passes only 16-17/40 and all checks 16/40. The
individual geometric minima are not jointly attainable: `G_min` is 2.39-2.86
on the five budgets (2.0 would mean both minima are reached together). This is
exploratory and not a pre-registered gate.

## Results on the Monkey fixture

Checks are strict SSE, SSIM, gray LDR-FLIP, XOR, continuous surface distance
<= stock and continuous normal agreement >= stock (40 budget-view cells).

| epsilon | Feasible | Strict SSE | <=95% SSE | SSIM | FLIP | XOR | Distance | Normal | All checks |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.05 | 40 | 38 | 38 | 39 | 34 | 40 | 16 | 40 | 16 |
| 0.1 | 40 | 39 | 39 | 39 | 37 | 40 | 16 | 40 | 16 |
| 0.2 | 40 | 39 | 39 | 40 | 40 | 40 | 17 | 39 | 16 |
| 0.4 | 40 | 40 | 40 | 40 | 39 | 40 | 17 | 39 | 16 |

All-check counts by budget (for 0.05/0.1 and 0.2/0.4): 8, 8, 0, 0, 0 and 7, 8,
1, 0, 0 of 8 views. `G_min` by budget: 2.862, 2.393, 2.468, 2.723, 2.626.

Why the cap is distance-poor: at the coarser budgets the stock snapshot's
continuous distance lies only 2-9% above the minimum achievable `Dsum`, while a
cap on the sum `Dsum/Dmin + Nsum/Nmin` lets `Dsum` exceed `Dmin` substantially
in exchange for low `Nsum`. The fixed-weight penalty result in
`ENDPOINT_REGULARIZED_SELECTION_RESULT_20261231.md` (D=0.5, N=0.25: distance
37/40, normal 35/40, all checks 33/40) effectively pinned `Dsum` near `Dmin`
(ratios 1.00-1.28; `Nsum/Nmin` 2-5.4), which is why it preserved continuous
distance. An individually capped rule (`Dsum <= (1+eps_D) Dmin` and
`Nsum <= (1+eps_N) Nmin`) is the natural next form, but the relative-cap
receipt shows the two minima cannot be reached together, so its feasibility is
budget-dependent.

## Second-asset feasibility (from the 2026-12-31 regularized receipt)

The geometry-only (minimum-D) selection passes continuous distance in only
2/5 second-asset stages (torus 12-16, rounded_cube 7-16) and continuous normal
in 2/5 (rounded_cube 0-6 and 7-16); both checks hold together only on
rounded_cube 7-16. On torus 0-12 and rounded_cube 6-7 it passes neither. On
those stages no subset in the exchange group can match the stock snapshot's
continuous surface statistics through the D or N criterion, so the constraint
failure there is a feasibility limit of the lattice relative to stock, not
only a weighting choice.

## Scope, limits and reproduction

Exploratory grid on the single frozen Monkey fixture (plus receipt-backed
reference to the two small repository assets); epsilon values and the cap form
were chosen after inspecting Monkey; continuous quadrature is a deterministic
three-point estimate, not a bound; no uncertainty interval, hardware timing,
held-out confirmation asset, or novelty claim. View-dependent prior-art caveat
unchanged.

Receipt: `out/endpoint-relative-cap-20261231.json` (create-only, 162.3 s).
Reproduction from the repository root:

```powershell
python -I tools/mmtrain/measure_endpoint_relative_cap_selection.py
```

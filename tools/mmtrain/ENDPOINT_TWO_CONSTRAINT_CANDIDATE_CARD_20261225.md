# Candidate card: exact two-constraint endpoint selection (2026-12-25)

Status: **pre-registered development feasibility screen; no novelty claim.**
The latest endpoint screens show that weighted D/N costs trade continuous
distance against normal agreement, and a single summed geometric cap preserves
normal agreement while losing distance. This screen asks whether that tradeoff
comes from scalarization or from the available exchange lattice.

## 1. State and operation

Use the frozen Monkey commuting-exchange group for each of five exact face
budgets and eight held-out diagonal views. Select a binary subset of exchanges
with exact total face savings. Minimize the additive current-view SSE subject to
both hard constraints

```text
D(selected) <= 1.20 * D_min
N(selected) <= 1.20 * N_min
```

where `D_min` and `N_min` are the separately attainable exact-budget minima in
the same exchange group. Use the existing deterministic continuous-triangle
quadrature measures and the same view-conditioned additive SSE terms as the
endpoint proxy. The solver must report infeasibility; it may not silently relax
either cap.

## 2. Guarantee and prior art boundary

For a feasible cell, the binary optimizer returns the minimum additive SSE
among exchange subsets satisfying the exact face count and both frozen
geometric caps, subject to solver optimality. Commuting exchange legality is
inherited from the pinned decomposition and re-audited after reconstruction.

Multi-constraint 0-1 knapsack and epsilon-constraint optimization are standard
operations. The only provisional research distinction remains their
specialization to exact-budget commuting mesh exchanges; this candidate card
does not assert novelty. Existing prior-art review:
`docs/manymesh/VIEW_DEPENDENT_EXCHANGE_SELECTION_PRIOR_ART_REVIEW_20261231.md`.

## 3. Strongest comparators and resource match

- Same-face stock meshoptimizer snapshot.
- Existing current-view SSE-only exact-budget selector.
- Existing normalized D/N penalty selector (`D=0.5, N=0.25`).
- Existing relative summed geometric cap (`epsilon=0.2`).

All arms use the same exchange group, exact face count, view, and surface
quadrature. This is an offline CPU solver feasibility screen; it makes no
runtime or hardware claim.

## 4. Cheap falsification gate

On the frozen five-budget by eight-view Monkey grid, advance only if:

1. The exact optimizer reports a feasible, optimal solution for all 40 cells.
2. At least 32/40 cells pass all six existing checks: strict SSE improvement,
   SSIM no worse, gray FLIP no worse, XOR no worse, continuous distance no
   worse, and continuous normal agreement no worse than stock.
3. At least 4/5 budgets have at least 6/8 passing views.

Any gate failure closes this fixed-cap configuration without tuning. A pass
only motivates a new frozen transfer protocol; it does not clear a method.

## 5. Limits

The screen reuses exposed Monkey data and the same exchange lattice. The
continuous surface statistic is deterministic quadrature, not a certified
bound. The optimization objective is additive SSE; final renderer quality is
still rescored on the reconstructed mesh. No independent asset, complete-frame
cost, hardware timing, full-text Lambert et al. review, or patent review is
included.

# Exact two-constraint endpoint selection screen (2026-12-25)

**Decision: the frozen configuration is infeasible and closed.** On the
existing Monkey commuting-exchange decomposition, the exact MILP solver found
no feasible subset in any of 40 cells (five exact face budgets by eight held-
out diagonal views) under both `D <= 1.20 D_min` and `N <= 1.20 N_min`.
Consequently, there was no selected mesh to render or score and no SSE or
surface-quality result. The fixed-cap configuration fails its first gate and
was not retuned.

| Budget faces | Feasible optimal cells | Quality-scored cells |
|---:|---:|---:|
| 15,252 | 0/8 | 0/8 |
| 14,268 | 0/8 | 0/8 |
| 12,792 | 0/8 | 0/8 |
| 11,316 | 0/8 | 0/8 |
| 9,348 | 0/8 | 0/8 |
| **Total** | **0/40** | **0/40** |

The infeasibility is consistent with the prior relative-cap diagnostic: the
minimum attainable sum `D/D_min + N/N_min` is `2.862/2.393/2.468/2.723/2.626`
for the five budgets. The proposed two caps allow a sum of at most `2.4`, so
four budgets are ruled out immediately by this lower bound. The 14,268-face
budget is just below that summed lower bound, yet HiGHS also reports infeasible
under the two separate caps; its discrete frontier cannot attain both ratios
at `1.20` simultaneously. This localizes the failure to the exchange lattice,
not the view-SSE objective or scalarization search.

## Frozen procedure and provenance

- Candidate card: `ENDPOINT_TWO_CONSTRAINT_CANDIDATE_CARD_20261225.md`.
- Command: `python -I tools/mmtrain/probe_endpoint_two_constraint_selection.py`.
- Solver: SciPy `milp` / HiGHS, binary exchange variables, exact integer face
  savings, normalized continuous distance and normal constraints, and additive
  current-view SSE objective.
- Runtime: 7.93 seconds. HiGHS returned infeasible status `2` for all 40 cells.
- Exchange binary SHA-256:
  `e18cd5b2557bb4bbe5f02939f0d9999a905a92446f636c2869ddb5a872fb3bf1`.
- Exchange, geometry and continuous-surface receipt hashes are recorded in
  `out/endpoint-two-constraint-20261225.json`.
- Probe SHA-256 and SciPy version are recorded in the JSON receipt.

The Python environment emitted SciPy's compatibility warning because installed
NumPy is 2.5.4 while the installed SciPy declares a `<2.5.0` range. HiGHS
returned consistent infeasibility statuses, and four of five budgets are
independently excluded by the existing `G_min` lower bound. The remaining
budget is therefore the only solver-dependent cell; rerunning with a supported
SciPy/NumPy environment would be required before treating that cell's status as
independent solver confirmation.

## Interpretation and limits

This result rejects only the fixed `1.20/1.20` cap configuration on this
decomposition. It does not show that other thresholds or exchange constructions
are infeasible. Those thresholds are closed here and must not be tuned against
these same data. Multi-constraint knapsack is established; this is a solver
feasibility diagnostic, not a new algorithm claim. No new renders, independent
asset, hardware measurement, complete-frame cost, or full prior-art/patent
review was performed.

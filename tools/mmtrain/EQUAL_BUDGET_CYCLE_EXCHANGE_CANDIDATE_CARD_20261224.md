# Candidate card: equal-budget zero-sum cycle exchange (EBCE)

Status: **closed at structural preflight on the exposed torus (2026-12-24).**
See [result](EQUAL_BUDGET_CYCLE_EXCHANGE_RESULT_20261224.md). Only 2 of 12
equal-budget permutation pairs decomposed without sector-rim failures/over-cap
peaks under `valid_group` (2 individual groups sector-rescued), and the
per-view oracle gain over two geometry-noninferior swaps was `-0.23%`
pooled SSE with no static non-regressing 8-view gain; do not tune seeds, caps,
or simplifier choices. This card follows the 2026-12-31 endpoint-exchange
findings: the
fixed-rim bracket lattice has a strong rendered-image signal but fails
continuous-surface feasibility relative to a same-face stock snapshot because
the stock target is not in the span of the bracket exchanges. EBCE instead
constructs a boundary-preserving change lattice between *equal-face-count*
legal simplifications, so the reference mesh is in the feasible set by
construction.

## 1. State and representation

Input is an authored oriented triangle mesh `S = (V, F_S)`, a target face count
`T`, a deterministic reference simplifier run `R_T` at exactly `T` faces, and a
small set of deterministic alternative runs `A_i,T` at the same `T` faces.
All runs keep source vertex coordinates and vertex IDs (for example, pinned
meshoptimizer v1.3 position-only `LockBorder` with different deterministic
input orderings, or another same-vertex-set simplifier). Define

```text
left  = F(R_T) \ F(A_i,T)
right = F(A_i,T) \ F(R_T)
```

The boundary-preserving relation graph of `left union right` (the construction
of `ENDPOINT_EXCHANGE_THEORY_20261222.md`, Proposition 2) decomposes the change
into exchange groups `(a_g, b_g)` with matching sector-normalized rims. Because
`|F(R_T)| = |F(A_i,T)| = T`, the group savings satisfy

```text
sum_g (|a_g| - |b_g|) = 0.
```

The state is therefore the **zero-sum subspace of the boundary-preserving
exchange lattice** between equal-budget runs. A zero-saving group has
`|a_g| = |b_g|`; more generally a zero-sum selection `Z` has
`sum_{g in Z} (|a_g| - |b_g|) = 0`.

## 2. Legal operation / solver

1. Audit `R_T` and each `A_i,T` for exact face count `T`, strict manifold
   topology, orientation, and the source oriented boundary chain.
2. Decompose each pair `(R_T, A_i,T)` into sector-valid exchange groups with
   disjoint patch supports and matching rims. Reject any group whose rim
   fails the sector-disk test or whose max side exceeds the declared cap.
3. For each group compute a local geometry certificate relative to the source:
   continuous bidirectional surface distance and normal agreement of the
   source patch preimage against `a_g` and `b_g`. Keep only groups that are
   locally non-inferior (`D(b_g) <= D(a_g)` and `N(b_g) >= N(a_g)`), optionally
   with a small tolerance fixed before scoring.
4. Given a view direction or a frozen static view set, assign each eligible
   group its additive rendered-SSE exchange delta and solve the exact zero-sum
   selection problem (DP over savings in `[-T, T]`, restricted to savings 0 or
   zero-sum combinations). The empty selection is always feasible and returns
   `R_T`.
5. Apply the selected disjoint swaps to `R_T`; require exact `T` faces and the
   strict topology/boundary audit.

No new collapse placement, no local retriangulation, and no join search are
performed; the mechanism only recombines existing legal equal-budget meshes.

## 3. Claimed invariants and guarantees

- **Reference inclusion.** The empty set and the full set (if the alternative
  decomposition is complete and zero-sum) reproduce a legal T-face mesh, so
  feasibility never depends on finding a stock-equivalent subset.
- **Exact budget and boundary.** Any zero-sum union of disjoint sector-valid
  groups has exactly `T` faces and preserves the oriented source boundary by
  the cycle-space theorem; each result is still audited for manifold vertex
  links and orientation.
- **Local geometry certificate.** Every selected group is locally
  non-increasing in continuous surface distance and non-decreasing in normal
  agreement relative to the reference patch. If the changed patches are
  metrically independent (nearest-point map of each changed region stays in
  its own patch union), the assembled mesh's continuous surface metrics are
  bounded by the reference; otherwise the assembled metrics are checked and a
  violating selection is rejected (no unverified global claim).
- **Conservativeness.** The result cannot be worse than the reference by
  construction when the geometry filter retains only non-inferior groups and
  the global audit is enforced.

## 4. Strongest prior art and provisional difference

- **ManyMesh exchange-knapsack (2026-12-22/31):** exact-savings knapsack over
  a *different-face-count* bracket ladder. The 12-22/12-31 receipts show the
  stock target is not in that span and geometry feasibility fails on small
  assets. EBCE uses *equal-budget* independent runs, zero-sum cycles, and
  keeps the reference in the feasible set.
- **Image-Optimal Critical-Pair Completion (ICPC, 2026-12-15, closed):**
  searches for a common join of overlapping non-commuting local edits through
  flip/split/collapse rewrites. EBCE does not search joins or alter local
  topology; it swaps whole rim-matching patches between already legal runs.
- **Complementary geometry (2026-11-14):** equal-budget *placement* ensembles
  in a temporal setting, no topology exchange and no cycle-space/knapsack.
- **Portfolio re-ranking (2026-12-22):** re-ranks selector candidates on one
  ladder; it does not recombine distinct equal-budget snapshots.
- **Cluster DAGs (Quick-VDR, Du/Chiang, HLOD-ASAP, Alfrink/Rossmann):** fixed
  hierarchy nodes with boundary locks or progressive boundary states. EBCE is
  a per-target post-hoc exchange lattice with no hierarchy.
- **Lindstrom-Turk, Hasselgren, DJM, PaMO, DiffSimp:** simplification metrics,
  image fitting, Jacobian-constrained base meshes, intersection-free parallel
  remeshing/projection, and differentiable simplification. None combines
  independent equal-budget legal simplifications through zero-sum commuting
  patch cycles with a local Pareto certificate.

Provisional distinction only: a bounded prior-art search found no exact match
for zero-sum equal-budget exchange with reference inclusion and local
geometry certificates; this is not a novelty claim.

## 5. Strongest baseline and equal-resource comparison

- Pinned same-face meshoptimizer v1.3 position-only `LockBorder` (`R_T`),
  QEM/CornerSimplifier at the same T, and the static/in-view endpoint
  exchange selectors from the 12-22/12-31 record.
- Equal face count, same source reference, same camera set, same normal
  policy, same rasterizer and metrics (PSNR, SSIM, LDR-FLIP, XOR, continuous
  surface distance/normal) as the frozen endpoint protocol.
- Complete cost must include generation of all equal-budget runs, exchange
  decomposition, local certificates, knapsack, and assembled-mesh audit; a
  multi-run library is only useful if the gain exceeds this preprocessing cost
  or if runs are already available for other reasons.

## 6. Cheap falsification gate

On one exposed fixture (torus 1,152 -> 768 faces) with 8 deterministic input
permutations of the pinned position-only simplifier at exact 768 faces:

1. Every alternate snapshot must pass exact-face, closed-manifold, and boundary
   audits, and must differ from `R_T`.
2. The pair decomposition must produce valid sector-disk groups with matching
   rims (zero failed disks, max side <= 128, zero reversed-winding reuse) and
   at least one nonempty zero-saving or zero-sum group.
3. A local geometry filter plus continuous bidirectional surface audit must
   retain at least one swap that is non-inferior in distance and normal.
4. At least one retained swap or zero-sum selection must improve 8-view
   rendered SSE over `R_T` (and not regress the other image metrics) without
   exceeding the same faces.

If (1)-(4) do not all hold, close EBCE as a mechanism at this configuration
without parameter tuning. If they hold, freeze a protocol and test a second
asset and a held-out view/asset cohort before any claim. No full evaluation,
production integration, or commit is part of this preflight.

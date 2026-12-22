# Combinatorial structure of exact-budget snapshot exchange, 2026-12-22

This note states the combinatorial theory behind the endpoint-exchange
construction, with proofs of the clean lemmas and a record of the
computational checks. It does not claim that the exchange lattice beats stock
on image or stock-relative surface criteria; that is an empirical question
addressed in
[ENDPOINT_EXCHANGE_SYNTHESIS_20261222.md](ENDPOINT_EXCHANGE_SYNTHESIS_20261222.md).

## 1. Setting

Let `M_f = (V, F_f)` and `M_c = (V, F_c)` be two oriented triangulated
surfaces on a common vertex set, both 2-manifolds with boundary, with the same
oriented boundary 1-chain (the rim). Write `A = F_f \ F_c`,
`B = F_c \ F_f`, and let `CH = A ∪ B` be the changed faces. An exchange group
is a pair of patches `(a_g, b_g)` with `a_g ⊆ A`, `b_g ⊆ B`. An intermediate
mesh for a subset `S` of groups is

`M(S) = (F_f \ ⋃_{g∈S} a_g) ∪ ⋃_{g∈S} b_g`.

The oriented face sets are viewed as 2-chains over `Z`; `∂` is the simplicial
boundary operator. For a selected subset `S`, the change 2-chain is
`D(S) = (Σ_{g∈S} b_g) − (Σ_{g∈S} a_g)`, with the orientation signs absorbed.

## 2. Proposition 1 (rim parity and even savings)

**Statement.** Let `a` be a triangulated disk with `t` triangles and boundary
of `r` edges. Then `t ≡ r (mod 2)`. Consequently, for any exchange group
`(a_g, b_g)` whose two patches have the same rim length `r`,
`|a_g| − |b_g| ≡ 0 (mod 2)`.

**Proof.** Counting triangle-edge incidences in the disk gives `3t = 2e_i + r`,
where `e_i` is the number of interior edges (each counted twice) and `r` the
number of rim edges (each counted once). Reducing modulo 2 gives `t ≡ r
(mod 2)`. Both `a_g` and `b_g` have the same rim, so `|a_g| ≡ |b_g| ≡ r
(mod 2)`, hence their difference is even. ∎

**Consequences.** (i) Every saved-face count per group is even, so every
reachable intermediate face count `|F_f| − Σ_{g∈S}(|a_g| − |b_g|)` has the
parity of `|F_f|`; only even targets need be considered. (ii) Reachable face
counts are exactly the subset sums of the group savings; choosing an exact
budget is a 0-1 knapsack with weights `w_g = |a_g| − |b_g|`.

**Computational check.** On croissant, all 136 snapshot pairs of the 17-level
grid were decomposed: 9,162 exchange groups, zero odd savings, zero parity
mismatches, largest removed patch 1,108 faces. The four eligible stages of
namaqualand_boulder_04 likewise have only even savings (and exact-savings
reachability of positive groups was verified for every stage).

## 3. Proposition 2 (cycle-space characterization of boundary-preserving changes)

**Statement.** Suppose `M' = (F_f \ A') ∪ B'` with `A' ⊆ A`, `B' ⊆ B` is a
triangulated oriented surface whose oriented boundary equals `∂M_f` as a
1-chain. Then `D' = Σ_{b∈B'} b − Σ_{a∈A'} a` is a 2-cycle: `∂D' = 0`. In the
graph on `CH` whose relations equate the coefficients of two changed faces
that share a directed edge (or are the two changed faces incident to a unique
edge), every legal `D'` is constant on each connected component of the
relation graph and zero on components pinned to zero by an edge shared with a
fixed face. Conversely, if each nonzero component is a pair `(a_g, b_g)` of
sector-disk patches with identical sector-normalized rim, then swapping any
union of such components yields a valid mesh with the same boundary, and
disjoint components commute.

**Proof sketch.** `∂M' = ∂M_f` gives `∂(M' − M_f) = 0`, i.e. `∂D' = 0`. For
each directed edge `e`, the coefficient of `e` in `∂D'` is the signed sum of
the coefficients of the changed faces containing `e` (fixed faces cancel
between `M'` and `M_f`). If exactly two changed faces contain `e`, their
coefficients must sum to zero, i.e. are equal with the absorbed sign; if only
one changed face contains `e`, its coefficient is zero (the edge is shared
with a fixed face). Iterating these equalities partitions `CH` into forced
components, and any nonzero coefficient is constant (up to the absorbed sign)
on each component. For sufficiency, a sector-disk patch `a_g` is replaced by
`b_g` with the same rim; the boundary 1-chain is unchanged, interior vertex
links of the replacement are disks by the sector-normalized rim equality, and
distinct components have disjoint edge supports, so the replacements commute
and every subset is legal. ∎

**Remark (sector normalization).** Strict disk tests reject patches whose
vertex links at a rim vertex have several sectors even though the
sector-normalized rim is well defined. The endpoint fan protocol normalizes
each sector by its directed link endpoints; exchanging on sector-valid patches
remains legal. On the 16 recently screened welded assets, sector normalization
resolved 10 of 80 stage slots that the strict disk test rejected; every
selected mesh still passed the strict topology/boundary audit.

**Remark (rim validity is not automatic under merging).** Merging a
non-positive-saving component with a reducer by vertex proximity can produce a
union whose two sides no longer have matching sector rims. On
namaqualand_boulder_04, naive merging produced 9-17 sector-invalid merged
groups per stage; restricting to positive raw sector-valid parts avoided all
invalid groups while retaining exact-savings reachability on all four stages.
This confirms that the rim-equality check in Proposition 2 is a necessary
condition, not a formality.

## 4. Proposition 3 (exact reachability and selection)

**Statement.** Fix a valid partition of the changed faces into exchange
groups whose positive part can be selected independently. A face count `T` is
reachable if and only if `|F_f| − T` is a subset sum of the group savings
`w_g = |a_g| − |b_g|`. Among reachable `T`, the rendered-error (or
surface-proxy) cost minimized by the selector is additive over groups, so
minimizing it at exact budget `T` is a 0-1 knapsack solvable exactly by dynamic
programming in `O(G·T)` time (`G` groups).

**Estimate.** On the examined assets `G` ranges from tens (Monkey, welded
small) to thousands (boulder: 1,457-2,423 groups per stage); the Python
reference knapsack takes milliseconds at the small end.

## 5. Relation to the seam-lock Euler identity

For a hierarchy cut with boundary seams, the earlier seam-lock audit verified
exactly on all 417 Monkey nodes the identity `F = 2I + 2V_b − B − 2χ` for
closed triangulated disk clusters (F faces, I interior edges, V_b boundary
vertices, B boundary edges, χ Euler characteristic), with minimum slack 26, and
measured a 45.28% locked-vertex fraction on the frozen 79-node 7,872-face cut.
That identity concerns the cost of cut boundaries in a cluster hierarchy; the
exchange theory above concerns the combinatorial lattice of exact-budget
edits between two snapshots. Both express the boundary operator as the
invariant object; neither establishes an image-quality or cost advantage.

## 6. What the theory does not give

- Legality is combinatorial (oriented face sets, boundary chain, vertex
  links); geometric embedding claims (no new self-intersections, no
  foldovers in the planar projection) are not implied.
- Nothing here compares the exchanged mesh with fresh meshopt at the same
  face count; stock-relative surface and rendered comparisons remain empirical
  and are reported in the companion result documents.
- The knapsack is exact only in the additive cost model; the rendered SSE is
  additive only approximately (audited: direction correlations 0.71-0.97 with
  a 1.30-1.64x pooled scale bias on two welded assets).

## 7. Verification record

- Parity: 9,162 groups over 136 croissant snapshot pairs, 0 exceptions.
- Legality: every selected mesh across the welded protocol receipts passed the
  strict topology/boundary `audit` (zero chosen-mesh audit failures recorded in
  v2/v3/v4 receipts); sector-rescued stages (10 slots) passed the audit.
- Reachability: boulder stages 2-4, 4-8, 8-11, 11-15 positive-only reachable
  (savings 1,844 / 3,688 / 2,768 / 3,690 with zero invalid raw groups).
- Seam-lock identity: 417 Monkey nodes, exact, minimum slack 26 (prior audit).

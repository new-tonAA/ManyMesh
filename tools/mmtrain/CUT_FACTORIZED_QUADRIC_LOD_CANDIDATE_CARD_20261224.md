# Candidate card: Cut-Factorized Quadric LOD (CF-QL), 2026-12-24

Status: **closed on the exposed Monkey fixed-correspondence proxy
(2026-12-24).** See
[CUT_FACTORIZED_QUADRIC_LOD_RESULT_20261224.md](CUT_FACTORIZED_QUADRIC_LOD_RESULT_20261224.md).
The Schur algebra passed, but no tested regularization met the guard and
quality gate. This card is retained as the pre-registered proposal and is not
a novelty claim or authorization to change production code or the `.mmb`
format.

## 1. State and representation

For a legal cluster-DAG cut `C`, selected nodes share seam vertices through
canonical source position IDs. Each node `i` stores:

- its simplified triangle topology `T_i`;
- a quadratic energy over its vertices,
  `Q_i(x_i) = x_i^T H_i x_i + 2 l_i^T x_i + c_i`, accumulated from the source
  geometry represented by the node (in the production form, the existing QEM
  plane quadrics; the first prototype uses a fixed bidirectional
  point-to-face/face-to-source correspondence so that tangential directions
  are well constrained);
- a partition of its vertices into free boundary variables `b_i`, locked
  external-boundary constants, and interior variables `a_i`; and
- the **Schur-reduced boundary energy and affine interior response** obtained
  by eliminating `a_i`:

```text
H_eff = H_bb - H_ba H_aa^{-1} H_ab
l_eff = l_b  - H_ab^T H_aa^{-1} l_a
x_a   = R_i x_b + t_i,   R_i = -H_aa^{-1} H_ab,   t_i = -H_aa^{-1} l_a.
```

A cut is therefore represented implicitly by its seam skeleton: one variable
block per free seam vertex, plus each selected node's topology and response
operator. The number of seam variables is the cut's shared-vertex set, which is
the same set audited by the seam-lock Euler analysis (`F = 2I + 2V_b - B -
2 chi` for each node).

## 2. Exact legal edit / solver operation

**Build time.** For each node, build `(H_i, l_i)` from its source support,
identify its boundary and interior blocks, and compute `(H_eff, l_eff, R_i,
t_i)`. No source topology or face count is changed.

**Cut time.** Given any legal cut `C`:

1. Identify free seam vertices by canonical source position ID; lock physical
   external-boundary vertices.
2. Add each selected node's `(H_eff, l_eff)` onto the shared seam variables.
3. Solve the sparse regularized system `H_S x_S = -l_S` for all free seam
   positions (or an equivalent sparse factorization).
4. Reconstruct each node's interior positions by `x_a = R_i x_b + t_i` and
   transform the current cut geometry, then enforce orientation, displacement,
   and nondegeneracy guards.

The operation changes only vertex positions. It does not change the selected
node set, topology, face budget, oriented boundary chain, or any mixed-cut
coupling rule, so every input cut remains a legal cut. A per-cut deformation
can be used offline now and later as a bounded runtime/offline cut-preparation
step.

## 3. Claimed invariant or guarantee

For a fixed cut, fixed node topologies, fixed source-face correspondence, and
positive-definite regularized interior blocks:

- **Exact elimination.** The seam system plus interior responses gives the
  exact global minimizer of `sum_i Q_i(x_i)` over all vertex placements that
  identify the shared seam vertices. Schur elimination is lossless, not an
  approximation to the quadratic model.
- **Composability and order independence.** Boundary energies add on canonical
  seams, so assembling nodes in any order or traversing any DAG path produces
  the same global system and the same minimizer.
- **Cut-level optimality.** Unlike a stored node's fixed placement, every
  selected legal cut gets its own seam-consistent minimizer without
  re-simplifying or storing a mesh per cut.
- **Scope limit.** The guarantee is with respect to the chosen quadratic
  energy and fixed correspondence. It is not a bound on rendered LDR-FLIP,
  silhouette error, self-intersection, or a dynamic image objective; those
  remain empirical gates.

The seam-lock Euler identity explains why this reduced state is small in
practice: on the exposed Monkey 7,872-face cut, 1,740 internal seam edges and
1,668 shared-edge vertices are the coupled skeleton versus 4,022 assembled
vertices.

## 4. Closest prior art and source-checked difference

- **QEM and global vertex fitting.** Garland and Heckbert (1997) accumulate
  plane quadrics; Lindstrom and Turk (2000) optimize vertex positions for a
  simplified mesh. They optimize one mesh, not a shared-boundary cluster cut
  with node-level reduced energies that compose across arbitrary legal cuts.
- **Static condensation and domain decomposition.** Schur-complement
  elimination is classical in finite elements and domain decomposition. The
  proposed difference is its use as a **lossless per-node LOD representation**
  whose boundary energies compose across an arbitrary cluster-DAG cut so seam
  vertices are free cut-level variables. A bounded arXiv/Crossref check found
  no direct Schur-complement mesh-simplification/LOD primary source, which is
  a search gap, not proof of priority.
- **Quick-VDR and HLOD-ASAP.** Those representations store progressive
  boundary topology/refinement; CF-QL keeps the stored boundary topology and
  solves a global seam-position quadratic on the selected cut. Full-text
  comparison remains required because HLOD-ASAP is the closest
  boundary-progressive hierarchy.
- **ManyMesh shared-position multi-cut fitting.** Previous experiments fit one
  shared position field across prechosen cuts under image loss; the tested
  configuration lost to fitted controls. CF-QL instead permits distinct seam
  positions per cut and supplies an exact algebraic state/elimination theorem,
  not a new image-loss weight.

Provisional distinction to test: **a seam-skeleton quadratic representation
with exact cut composability**, not a new QEM scalar weight or a generic global
solver.

## 5. Strongest baselines and equal-resource comparison

- same-face meshoptimizer v1.3 stock cut and global meshoptimizer control;
- the current ManyMesh legal cut at the same face count and boundary;
- interior-only optimization with seam positions pinned (ablation isolating
  seam coupling);
- direct global QP solution over all vertices (algebraic oracle for the
  Schur-complement identity);
- prior shared-position multi-cut fit if a matching archive is used.

Comparisons must use identical source reference, camera/lighting path, exact
face count, topology/boundary audit, source-to-cut and cut-to-source surface
distances, normal agreement, topology and distortion guards, and complete
build/solve/memory costs. Image renders are added only after the cheap geometry
gate passes.

## 6. Cheap falsification gate

On the already exposed Monkey fixture
`out/cvr-dp-monkey-20261214/position-default` (79 nodes, 7,872 faces):

1. Build the fixed correspondence quadratic, verify the Schur-complement
   solution matches the direct global solution to relative error `< 1e-8` in
   positions and `< 1e-10` in energy.
2. Compare original, interior-only, and seam-relaxed cuts at identical face
   count and topology.
3. Reject CF-QL if seam-relaxed does not reduce the primary source-surface
   error by at least `5%` over original, does not beat interior-only by at
   least `2%`, or regresses normal agreement, orientation/nondegeneracy, or
   exact outer boundary preservation.
4. Only if this gate passes, render the original, interior-only, seam-relaxed,
   current ManyMesh, and same-face stock controls; a quality-cost win over the
   strong controls is required before any production implementation.

This is one reused fixture and one quadratic proxy. A pass would open a
development prototype, not clear a SIGGRAPH claim or a held-out transfer gate.


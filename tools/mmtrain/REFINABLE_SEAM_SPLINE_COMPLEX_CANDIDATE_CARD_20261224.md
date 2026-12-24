# Candidate card: Refinable Seam Spline Complex (RSSC), 2026-12-24

Status: **closed on the exposed high-resolution torus quality gate
(2026-12-24).** Algebraic, fan, and fixed-interior two-patch prototypes passed,
but both source-resolution and high-resolution torus quality tradeoffs failed;
no further seam-level/strip tuning. This card
defines a shared refinable spline representation for internal cluster seams.
It is a structural candidate, not a novelty claim or production implementation.

## 1. State and representation

For every internal source seam chain/loop `S` between leaf regions, store one
shared three-dimensional clamped or periodic cubic B-spline curve

```text
C_S(t) = sum_i B_i(t) P_i,   t in [0, 1],
```

fitted to the source seam geometry. The curve is represented by a base knot
vector `U_S` and control polygon `P_S`. A **seam level** `l` is a nested
refinement `U_S^0 subset U_S^1 subset ...` obtained by exact knot insertion;
the level-`l` seam samples are `C_S(t_j)` for the sorted unique knot values
`t_j in U_S^l` (or a chosen subset of those values).

A cluster node stores its simplified interior mesh and, for each incident
seam, one integer seam level. It does **not** store fixed source seam vertex
positions or a separate boundary mesh per neighbor. External source boundaries
remain exact source polylines and are not replaced by splines.

## 2. Exact legal edit / solver operation

For a cut selecting cluster nodes `A` and `B` with incident seam levels `l_A`
and `l_B` on shared seam `S`:

1. Choose a common seam level `l >= max(l_A, l_B)` (or optimize a common level
   within the available range under the cut budget).
2. Evaluate the same shared curve `C_S` at the level-`l` knots. Exact knot
   insertion guarantees that either node's boundary strip can be refined to
   this common sampling without changing the underlying spline curve.
3. Reconnect each node's boundary strip to the common samples using its
   stored local strip operator. Both sides receive identical seam positions
   and edge order, so the mixed cut has no seam crack.
4. Record the resulting seam vertex/edge counts and the exact Euler face
   identity for each selected node:

```text
F_i = 2 I_i + 2 V_bi - B_i - 2 chi_i.
```

The seam levels, not locked source vertices, become the discrete state that a
cut solver must reconcile.

## 3. Claimed invariant or guarantee

- **Exact knot-refinement invariance.** Inserting knots into a B-spline
  without moving its control polygon changes the representation, not the
  represented curve; evaluations at any parameter remain identical to
  machine precision.
- **Exact mixed-cut seam compatibility.** For any two node levels, evaluating
  the shared curve at a common level produces the same seam vertex sequence
  on both sides. No per-neighbor boundary mesh is needed to make the cut
  watertight.
- **Boundary state is a level, not a locked loop.** Source seam vertices are
  no longer necessarily present at every node level; internal seam detail is
  controlled by the knot level and its curve approximation error.
- **Euler budget accounting.** The cut's boundary cost can be evaluated from
  the seam vertex/edge counts and the existing `F = 2I + 2V_b - B - 2chi`
  identity rather than from source-vertex locks.
- **Scope.** The prototype validates the 1D seam algebra and approximation
  error. It does not yet implement node boundary-strip reconstruction,
  self-intersection checks, rendered image quality, or a complete ManyMesh
  hierarchy. External source boundaries remain an independent exact contract.

## 4. Closest prior art and difference

- **HLOD ASAP / Quick-VDR / Batched Multi-Triangulation** support crack-free
  mixed cuts with progressive or neighbor-indexed boundary portions. RSSC
  changes the boundary state to a shared continuous spline plus per-node knot
  levels, so cut-time compatibility is a knot-level operation shared by all
  neighbors of a seam rather than a stored per-neighbor boundary mesh.
- **B-spline knot insertion and hierarchical/subdivision refinement** are
  classical (Boehm, de Boor, hierarchical B-splines). The candidate distinction
  is the legal LOD seam-complex state and its mixed-cut compatibility law, not
  the spline basis itself.
- **Locked-border ClusterLOD and seam-lock Euler audits** retain exact source
  boundary vertices. RSSC replaces internal seam locks with a global curve
  level while preserving the source external boundary contract.
- **Spline/curve-based mesh LOD and curved-boundary remeshing** are adjacent
  prior art; a full primary-source review is required before any novelty
  claim.

This is a provisional distinction. The prototype below only tests the
mathematical seam algebra, not a SIGGRAPH method claim.

## 5. Strongest baselines and equal-resource comparison

- At the representation gate: source seam polyline, coarse fixed-level seam,
  and B-spline-refined seam under identical knot counts and approximation
  tolerance.
- At the later mesh gate: locked-border ManyMesh, HLOD-ASAP-style boundary
  portions, QEM and meshoptimizer v1.3 at exact matched faces, with matching
  source, views, normals, topology/boundary audits, surface metrics and
  complete build/render cost.

## 6. Cheap falsification gate

Before implementing a mesh-level hierarchy, verify the 1D seam algebra on a
three-dimensional clamped cubic B-spline seam chain:

1. Build a base spline and two independently knot-refined levels.
2. Insert knots by de Boor/Boehm knot insertion and verify that refined and
   base evaluations agree on random parameters to at most `1e-12`.
3. Evaluate two independently refined levels at a common parameter set and
   verify that their seam sample positions agree to at most `1e-12`.
4. Verify that the chordal approximation error to a dense source curve
   decreases as the knot level increases and record seam vertex/edge counts.

Reject the representation direction if knot refinement changes the curve,
independently refined levels disagree at common parameters, or increasing
the knot level does not improve the seam approximation. A pass opens only a
two-patch mesh implementation; no held-out, hardware, or SIGGRAPH claim follows.

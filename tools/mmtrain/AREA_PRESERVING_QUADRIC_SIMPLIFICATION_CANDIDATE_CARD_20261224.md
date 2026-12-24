# Candidate card: Area-Preserving Quadric Simplification (APQS), 2026-12-24

Status: **closed on the exposed torus gate (2026-12-24).** This card defined
an exact local surface-area constraint on a legal edge-collapse placement and
combines it with the standard QEM quadratic objective. It is not a novelty
claim or production implementation.

## 1. State and representation

Use the oriented triangle mesh, the accumulated QEM plane quadric `Q_v` per
current vertex, and the exact surface area of every triangle:

```text
area_f(x) = 0.5 || (p1(x) - p0(x)) x (p2(x) - p0(x)) ||.
```

For an interior edge `(u,v)`, let `A(u,v)` be all current faces incident to `u`
or `v`. Replacing `v` by `u` at a new position `x` deletes the two faces
containing both endpoints and retargets every remaining changed face to `u` at
`x`. The new affected-star area

```text
A_new(x) = sum_{f_new} area_f(x)
```

is a convex sum of Euclidean norms of affine vector functions of `x`. The old
area `A_old = sum_{f_old} area_f` is fixed. On a closed polyhedral surface,
Cauchy's projection formula gives

```text
(1 / 4 pi) integral_{S^2} area(proj_v M) dv = area(M) / 4,
```

where projected area is counted with multiplicity; preserving total surface
area therefore preserves the exact all-view mean projected area.

## 2. Exact legal edit / solver operation

For each active interior edge `(u,v)` with combined QEM matrix

```text
Q = Q_u + Q_v = [ A  b ; b^T  q0 ],   h = [x; 1],
```

solve the equality-constrained local placement problem

```text
min_x  h^T Q h      subject to     A_new(x) = A_old.
```

The prototype solves the nonlinear equality by a fixed eight-iteration
sequential quadratic program (SQP). At iterate `x_k`, evaluate `A_new(x_k)`
and its gradient `g_k = grad A_new(x_k)`; solve the exact quadratic/linearized
KKT problem

```text
min_delta  [x_k + delta; 1]^T Q [x_k + delta; 1]
           subject to  g_k . delta = A_old - A_new(x_k).
```

The quadratic subproblem uses the same closed-form three-dimensional KKT
projection as VPQS. An edge is queued at `(x*, Q(x*))` only if the final
relative area residual is below `1e-8`, `A_new` is nondegenerate, and the
quadratic matrix is nonsingular. No unconstrained fallback is used. The
existing link, orientation, duplicate-face, boundary-lock, and triangle-quality
guards decide legality.

## 3. Claimed invariant or guarantee

- **Exact local area conservation.** Every accepted collapse satisfies
  `A_new(x*) = A_old` to the declared nonlinear solver tolerance.
- **Global area and mean projected-area invariance.** If every accepted
  collapse preserves its affected-star area, the final closed mesh has the
  same total surface area as the source up to solver and floating-point error.
  By Cauchy's formula, its all-view mean projected area is also preserved.
- **QEM restriction.** If the unconstrained QEM optimum already lies on the
  area-preserving level set, the SQP correction is zero and the placement is
  exactly the QEM optimum.
- **Topology invariance.** Face count, boundary locks, manifold link legality,
  orientation, and quality guards are inherited from the existing collapse
  kernel.
- **Scope.** Surface area and mean projected area are scalar/multiplicity
  invariants; they do not bound occlusion, per-view silhouette shape, normals,
  or rendered error.

## 4. Closest prior art and difference

- **QEM / ProgressiveQEM** minimize plane quadrics but do not impose an exact
  local area equality. APQS uses the convex affine-norm surface area and a
  nonlinear SQP/KKT placement solver.
- **FA-QEM and attribute QEM** include area-preservation or normal/curvature
  terms as soft ranked costs. APQS enforces a hard local equality and derives
  a placement from the exact constrained KKT system.
- **Cauchy's projection formula** is classical integral geometry and the
  view-sphere mean projected-area identity; APQS connects it to a legal
  collapse invariant rather than using it as an evaluation metric.
- **CWF / OT remeshing** optimizes free sites or Voronoi cells. APQS keeps a
  supplied topology and uses an exact local area constraint on edge collapse.

No direct area-preserving edge-collapse KKT formulation was found in a bounded
arXiv check; older area-preserving simplification methods may overlap. Full
primary-source review is required before any novelty claim.

## 5. Strongest baselines and equal-resource comparison

- the same unmodified `ProgressiveQEM` output at target 768 faces from the
  1,152-face exposed closed torus source;
- meshoptimizer v1.3 at exact matched faces in a follow-up only if this gate
  passes;
- 24 fixed non-scoring flat-headlight images at 32x32, silhouette XOR,
  20,000-sample bidirectional surface distance and normal agreement, exact
  topology audit, surface-area/Cauchy consistency, and full runtime.

## 6. Cheap falsification gate

On the exposed closed torus source (1,152 faces) and target 768 faces:

1. Run APQS with the fixed SQP/KKT solver above.
2. Verify that the final total surface area matches the source and that every
   accepted collapse has a small relative area constraint residual.
3. Reject if APQS does not improve PSNR by at least 0.5 dB over QEM or reduce
   image MSE by at least 10%, if silhouette XOR, surface distance, or normal
   agreement regresses, if any fold, orientation inconsistency, topology
   failure, or target-face miss appears, or if APQS exceeds 120 seconds.

Only a pass opens a second-asset/meshopt comparison. No held-out or SIGGRAPH
claim follows.

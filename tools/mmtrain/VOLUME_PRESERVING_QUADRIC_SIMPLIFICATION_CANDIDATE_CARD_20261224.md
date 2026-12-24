# Candidate card: Volume-Preserving Quadric Simplification (VPQS), 2026-12-24

Status: **closed on the exposed torus gate (2026-12-24).** This card defined
an exact local signed-volume constraint on a legal edge-collapse placement and
combines it with the standard QEM quadratic objective. It is not a novelty
claim or production implementation.

## 1. State and representation

Use the oriented triangle mesh and the standard accumulated QEM plane quadric
`Q_v` per current vertex, together with the exact signed volume functional for
oriented triangles:

```text
det(a,b,c) = a . (b x c),   V(M) = (1/6) sum_f det(p_a,p_b,p_c).
```

For an interior edge `(u,v)` let `A(u,v)` be all current faces incident to `u`
or `v`. Replacing `v` by `u` at a new point `x` deletes the two faces containing
both endpoints and retargets every remaining face to `u` at `x`. Because every
surviving changed face contains `u` exactly once, the new affected-star
determinant sum is affine in `x`:

```text
sum_{f_new} det(f_new(x)) = c_uv . x,
```

where `c_uv` is the sum of the corresponding cross products of the opposite
edge vectors. The old affected-star determinant sum `s_uv` is a fixed scalar.
On a consistently oriented closed mesh, the symmetric difference between the
old and new surface is supported on this star and has the same boundary ring,
so the global signed-volume change equals the star change:

```text
6 (V_new - V_old) = c_uv . x - s_uv.
```

## 2. Exact legal edit / solver operation

For each active interior edge `(u,v)` with combined QEM matrix

```text
Q = Q_u + Q_v = [ A  b ; b^T  q0 ],   h = [x; 1],
```

solve the exact local placement problem

```text
min_x  h^T Q h      subject to     c_uv . x = s_uv.
```

If `A` is nonsingular and the volume constraint is nondegenerate, let
`x0 = -A^{-1} b` and `z = A^{-1} c_uv`. The exact constrained minimizer is

```text
mu = (c_uv . x0 - s_uv) / (c_uv . z),
x* = x0 - mu z,
Q(x*) = Q(x0) + (c_uv . x0 - s_uv)^2 / (c_uv . z).
```

The edge is queued once at `(x*, Q(x*))`; the existing link, orientation,
duplicate-face, boundary-lock, and triangle-quality guards decide legality.
Edges with a degenerate constraint or singular `A` are skipped rather than
falling back to an unconstrained placement, so every accepted VPQS collapse
preserves the local signed-volume constraint. For open meshes, only interior
stars with a fixed boundary cap are used; external boundaries remain locked.

## 3. Claimed invariant or guarantee

- **Exact local signed-volume conservation.** Every accepted edge collapse
  satisfies `c_uv . x* = s_uv` to linear-solver precision. Consequently the
  surface's signed volume is unchanged by that collapse.
- **Global closed-mesh volume invariance.** If every accepted collapse is of
  this form, the sum of signed-volume changes is zero, so the final closed
  oriented mesh has the same signed volume as the source up to floating-point
  error.
- **Exact constrained QEM minimization.** For a fixed candidate edge and
  nonsingular `A`, `x*` is the exact minimizer of the accumulated plane-energy
  quadratic on the affine volume-preserving plane.
- **QEM restriction.** If the unconstrained QEM optimum already lies on the
  volume-preserving plane, `x* = x0` and the cost equals QEM's cost.
- **Topology invariance.** Boundary locks, link legality, orientation, face
  count, and triangle-quality guards are inherited from the existing collapse
  kernel.
- **Scope.** The constraint preserves one scalar integral (signed volume), not
  the full shape, Hausdorff distance, normals, or rendered image. It is not
  claimed to preserve volume for open components without a fixed cap.

## 4. Closest prior art and difference

- **QEM / ProgressiveQEM** minimize accumulated plane quadrics but do not
  constrain the signed volume of a collapse star. VPQS adds an exact affine
  integral constraint and solves the constrained QEM KKT system in closed form.
- **Volume-preserving mesh processing / remeshing** uses global volume or
  mass constraints for editing, mapping, or simulation. The bounded search did
  not locate a direct local-star KKT volume constraint in edge-collapse LOD;
  full primary-source review remains required.
- **Centroid/plane placement and normal-cycle/OT placement prototypes** used
  positional or normal-measure objectives without a closed local volume law.
  VPQS changes the solver's feasible set, not just its scalar error weights.
- **Certified Hausdorff / quadric simplification** controls geometric distance
  or error envelopes. VPQS controls an exact integral invariant and leaves
  geometric distance to the legality and empirical gates.

This is a bounded prior-art distinction, not a claim of priority. Older
volume-preserving decimation methods may overlap; inspect primary sources and
citation chains before any novelty claim.

## 5. Strongest baselines and equal-resource comparison

- the same unmodified `ProgressiveQEM` output at target 768 faces from the
  1,152-face exposed torus source;
- meshoptimizer v1.3 at exact matched faces in a follow-up only if this gate
  passes;
- 24 fixed non-scoring flat-headlight images at 32x32, silhouette XOR,
  20,000-sample bidirectional surface distance and normal agreement, exact
  topology audit, signed-volume error, and full runtime.

## 6. Cheap falsification gate

On the exposed closed torus source (1,152 faces) and target 768 faces:

1. Run VPQS with the fixed KKT solver above.
2. Verify that the final signed volume matches the source and that every
   accepted collapse has a small constraint residual.
3. Reject if VPQS does not improve PSNR by at least 0.5 dB over QEM or reduce
   image MSE by at least 10%, if silhouette XOR, surface distance, or normal
   agreement regresses, if any fold, orientation inconsistency, topology
   failure, or target-face miss appears, or if VPQS exceeds 120 seconds.

Only a pass opens a second-asset/meshopt comparison. No held-out or SIGGRAPH
claim follows.

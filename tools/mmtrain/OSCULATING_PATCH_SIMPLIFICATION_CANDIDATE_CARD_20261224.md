# Candidate card: Osculating Patch Simplification (OPS), 2026-12-24

Status: **closed on the exposed torus gate (2026-12-24).** This card defined
a second-order surface-patch error and a legal local collapse solver that
strictly reduces to plane-quadric QEM on planar input. It is not a novelty
claim or production implementation.

## 1. State and representation

Each source face `f` is represented by its tangent-plane local coordinates and
a fitted quadratic height patch. Let `c_f` be the face centroid, `n_f` its
oriented unit normal, and `e1_f, e2_f` an orthonormal tangent basis. For source
vertices `q` in the face's local two-ring neighborhood, write

```text
u_q = (q - c_f) . e1_f,   v_q = (q - c_f) . e2_f,
z_q = (q - c_f) . n_f.
```

Fit the six quadratic coefficients `(h, d, e, a, b, c)` by least squares to

```text
z_q = h + d u_q + e v_q + 0.5 (a u_q^2 + 2 b u_q v_q + c v_q^2).
```

The face patch is `f_f(u,v) = h + d u + e v + 0.5(...)`. Its pointwise signed
height residual for a world point `x` with coordinates `(u,v,z)` is

```text
r_f(x) = z - f_f(u,v).
```

The residual is quadratic in `x`; its square is quartic. A source vertex owns
the list of its incident source faces. A current vertex cluster owns the
concatenation of its source-vertex face lists, matching QEM's additive-plane
accumulation. The cluster energy is

```text
E_C(x) = sum_{f in C} A_f r_f(x)^2.
```

For a planar source patch all fitted coefficients are zero, so `r_f` is the
classic QEM plane distance and `E_C` is exactly the QEM area-weighted quadric
energy.

## 2. Exact legal edit / solver operation

The legal edit is the existing orientation-, link-, and quality-guarded edge
collapse `(u, v) -> u at x` from `ProgressiveQEM`.

1. Build the union `C = C_u union C_v` of the two source-face lists.
2. Evaluate `E_C(x)` at `p_u`, `p_v`, their midpoint, and a Gauss-Newton
   minimizer of `E_C` started at the midpoint. Each Gauss-Newton step solves
   the local `3 x 3` normal equations for the residual linearization
   `r_f(x + delta) ~= r_f(x) + grad r_f(x) . delta`, followed by a trust-box
   clamp at 25% of the collapse-edge length around the endpoint bounding box.
3. Queue every legal candidate with its exact `E_C(x)` cost; the existing
   queue and collapse guards choose the minimum-cost legal placement.
4. On every accepted collapse, merge the two source-face lists and continue
   until the target face count is reached.

The implementation retains the existing boundary locks, duplicate-face
rejection, link condition, orientation cosine guard, and triangle-quality
guard.

## 3. Claimed invariant or guarantee

- **Exact QEM restriction.** On a planar region the quadratic coefficients are
  zero, so the energy, placement model, and collapse ordering reduce to
  plane-quadric QEM up to numerical fit error.
- **Second-order Taylor information.** For a smooth local height field, the
  fitted patch matches the constant, first-derivative, and second-derivative
  terms of the surface graph; the residual is third-order in the patch radius
  instead of the plane model's second-order height remainder.
- **Exact fixed-candidate solver update.** For a fixed face set, the
  Gauss-Newton step solves the exact linear least-squares problem for the
  quadratic residual linearization, under the declared trust box.
- **Topology invariance.** Connectivity, boundary locks, legal link/orientation
  rules, and target face count are inherited from the legal collapse kernel.
- **Scope.** The quadratic fit is a local Taylor approximation, not a global
  bound. The prototype does not prove global optimality, self-intersection
  freedom, or rendered-image error.

## 4. Closest prior art and difference

- **QEM / ProgressiveQEM / FA-QEM / attribute QEM** accumulate plane,
  position, normal, area, or boundary-curvature terms. None uses the area-
  weighted squared height residual to a fitted quadratic Taylor patch as the
  collapse energy, while reducing exactly to QEM on planar input.
- **Intrinsic mesh simplification** (2023) removes vertices using intrinsic
  triangulation and Gaussian curvature; OPS keeps the extrinsic mesh and a
  3D quadratic patch residual.
- **Additive normal tensors and normal-map quadrics** (IMC 2026; Heep et al.
  2025) aggregate normal covariance or normal-map constraints. OPS fits a
  curved height function with spatial linear and quadratic terms and solves
  the resulting quartic placement energy.
- **CWF and variational remeshing** optimize free sites/restricted Voronoi
  cells with normal anisotropy. OPS keeps the supplied topology and uses a
  local osculating-patch residual for legal edge collapses.

A bounded arXiv search found no direct match for osculating-paraboloid or
quadratic-surface residual mesh simplification, but older curvature-weighted
QEM work and full primary-source checks remain required before any novelty
claim. This distinction is provisional.

## 5. Strongest baselines and equal-resource comparison

- the same unmodified `ProgressiveQEM` output at target 768 faces from the
  1,152-face exposed torus source;
- meshoptimizer v1.3 at exact matched faces in a follow-up only if this gate
  passes;
- 24 fixed non-scoring flat-headlight images at 32x32, silhouette XOR,
  20,000-sample bidirectional surface distance and normal agreement, topology
  audit, and full runtime.

## 6. Cheap falsification gate

On the exposed torus source (1,152 faces) and target 768 faces:

1. Run OPS with the fixed patch fit and Gauss-Newton settings above.
2. Reject if OPS does not improve PSNR by at least 0.5 dB over QEM or reduce
   image MSE by at least 10%, if silhouette XOR, surface distance, or normal
   agreement regresses, if any fold, orientation inconsistency, or topology
   failure appears, if the exact target is missed, or if OPS exceeds 120
   seconds.

Only a pass opens a second-asset/meshopt comparison. No held-out or SIGGRAPH
claim follows.

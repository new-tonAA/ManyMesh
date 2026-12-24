# Candidate card: raster-quad-cost-aware simplification (RQC)

Status: **closed at minimal prototype (2026-12-24).** See
[result](RASTER_QUAD_COST_SIMPLIFICATION_RESULT_20261224.md). The
Steiner/Crofton expected-quad formula and isoperimetric bound were verified,
but RQC gave only 3.30% projected-quad reduction for `-1.75 dB` PSNR on torus
(tangential relaxation `-10.41 dB`), failing the frozen gate without tuning.
This card records the proposed mechanism for the audit trail; production
integration and second-asset runs are not authorized.

## Round candidates considered (2-4)

1. **RQC (chosen):** derive the expected number of 2x2 raster quads touched
   by a triangle under random subpixel offset, screen roll and view direction;
   use the resulting closed-form cost (face count + area + total edge length)
   as a simplification objective alongside geometry/image error.
2. **SCER (surface-constrained exchange repair):** extend the 12-28/12-31
   exact-budget exchange selection with a continuous repair of added-patch
   vertices under continuous-surface non-inferiority. High prior-art collision
   risk with PaMO projection, DJM bijective QEM and closed fixed-topology
   fitting; deferred.
3. **Euler-exact progressive seam budgeting:** use `F = 2I + 2V_b - B - 2chi`
   to allocate a fixed face budget between seam simplification and interior
   simplification. Prior-art collision risk with Quick-VDR, Du-Chiang and
   HLOD-ASAP progressive boundaries, plus closed partition-lock-cut and RSSC
   screens; deferred.
4. **Analytic AA coverage matching:** exact polygon-clipped filtered coverage
   as a collapse objective. Already covered by the closed coverage-moment
   ranking screen (Spearman 0.211) and the AA-persistent/raster-event
   screens; not reopened.

## 1. State and representation

Input is an oriented triangle mesh `S = (V, F_S)` and an exact target face
count `T`. For each face `f` with area `A_f`, perimeter `P_f` and outward unit
normal `n_f`, the candidate state augments the standard QEM geometry with a
**view-averaged raster-quad cost** `Q(M)` defined below. No mesh format or
renderer state changes are proposed.

## 2. Exact expected touched-cell formula

Let `K` be a planar convex polygon (a projected triangle) and let a square grid
of cell size `q` be translated by a uniform random offset in `[0,q)^2`. A grid
cell intersects `K` iff its center lies in `K + [-q/2, q/2]^2`. By the
Minkowski/Steiner area formula for a square of side `q`,

```text
area(K + [-q/2,q/2]^2) = area(K) + q (w_x(K) + w_y(K)) + q^2,
```

where `w_x, w_y` are the axis-aligned bounding-box extents of `K`. Since the
expected number of lattice points of a random translate of `q Z^2` in a
measurable set `U` is `area(U)/q^2`,

```text
E[#cells hit by K] = 1 + area(K)/q^2 + (w_x(K) + w_y(K))/q.
```

Now average over a uniform orthographic view direction `v` on the sphere and
uniform screen roll. For a 3D triangle `T` with area `A` and perimeter `P`:
- `E_v[area(K_v)] = A / 2` (absolute projection; for a single-sided culled
  front-facing face the unconditional per-view contribution is `A / 4`);
- `E_v[perimeter(K_v)] = (pi/4) P` because each edge projects with mean
  `|sin(angle)| = pi/4`;
- for any convex polygon, `E_roll[w_x + w_y] = (2/pi) perimeter(K_v)` since
  `perimeter = integral_0^pi w(theta) dtheta`.

Therefore the expected touched quads for a triangle over uniform view and roll
is

```text
E[quads(T)] = 1 + A/(2 q^2) + P/(2 q)          (double-sided / all faces),
```

and for a closed front-face-culled mesh the per-view expected cost is
`F/2 + S/(4 q^2) + E_total/(2 q)` (where `E_total` is total unique edge
length), up to the bounded anisotropy of the fixed screen roll. In either
case, at fixed face count `F` and fixed source surface area `S`, the only
variable term is proportional to **total edge length** `E_total`.

## 3. Isoperimetric lower bound

For a triangle of area `A` and perimeter `P`, `A <= P^2 / (12 sqrt(3))`
(equality iff equilateral). Summing over `F` faces of total area `S` gives

```text
sum_f P_f >= sqrt(12 sqrt(3) F S),
E_total = (1/2) sum_f P_f >= sqrt(3 sqrt(3) F S)  (closed mesh),
```

with equality iff all faces are congruent equilateral triangles of equal area.
Thus the minimum view-averaged raster-quad cost at fixed `(F,S)` is attained
by an equal-area equilateral triangulation. This gives a closed-form target
and a measurable gap `E_total / E_total_min` for any simplified mesh.

## 4. Legal operation / algorithm

Prototype algorithm on top of `ProgressiveQEM` (or meshoptimizer topology):

1. Score each legal edge collapse by its QEM/image error and the exact local
   change in the analytic quad cost: recompute the affected one-ring's
   `A, P` contribution before/after the candidate placement, and add the
   view-/roll-averaged term `Delta E_local / q`.
2. Place the merged vertex by QEM, or by a Dirichlet/edge-length-regularized
   placement `argmin_x (x - x_QEM)^T H (x - x_QEM) + lambda * sum_edge
   ||x - x_neighbor||^2`, solved as a small linear system and accepted only if
   it passes the existing orientation, fold, quality and link guards.
3. Alternatively (control), fix the QEM-simplified topology and solve the
   global Dirichlet-with-fidelity system `(L + mu I) X = mu X_QEM` for vertex
   positions, line-searching the fidelity weight to keep triangle quality and
   rendered metrics within a predeclared tolerance.
4. Report both the analytic view-averaged cost and an exact per-view grid-cell
   count from the CPU rasterizer, plus rendered image and surface metrics.

## 5. Claimed invariants and guarantees

- Exact expected-cell identity for convex projected polygons under random
  subpixel offsets (provable and numerically checkable to machine precision).
- The isoperimetric lower bound and equality condition on `E_total` at fixed
  `(F,S)`.
- The simplification preserves exact face count, topology, boundary, fold and
  orientation guards inherited from `ProgressiveQEM`.
- At matched `F` and `S`, reducing `E_total` strictly reduces the analytic
  raster-quad cost without changing the area/face terms; the image-quality
  effect is measured, not assumed.

## 6. Strongest prior art and provisional difference

- **Overdraw-aware triangle reordering** (meshoptimizer `optimizeOverdraw`;
  repository `OVERDRAW_CLUSTER_TRANSFER_SCREEN_20261209.md`, closed as a
  byte-identical no-op under the tested hierarchy settings): changes triangle
  order only, not geometry/topology.
- **QEM/CornerSimplifier, attribute-aware meshoptimizer, image-driven
  simplification, DJM, PaMO, DiffSimp:** geometry/image objectives and
  fixed-topology/image fitting. None uses an exact Steiner/Cauchy expected
  raster-quad count as the simplification cost.
- **Hodge-optimized triangulations** (Alexa et al.): optimizes vertex
  positions for a fixed triangulation under a Hodge/Dirichlet energy; this is
  a relevant control for the Dirichlet placement step and a bounded prior-art
  risk for the position-smoothing variant.
- **GAMORRA / rasterization workload models:** estimate pipeline cost at the
  API/architecture level; not a per-collapse simplification objective.
- **Triangle quality / aspect-ratio simplification:** penalizes slivers by
  shape quality, not by a derived view-averaged touched-quad count.

Provisional distinction only: a bounded literature search found no exact
Steiner/Cauchy expected-quad objective for mesh simplification; this is not a
novelty claim.

## 7. Strongest baseline and equal-resource comparison

- `ProgressiveQEM` at the exact target face count (same fixture and guards).
- Pinned meshoptimizer v1.3 position-only snapshot at the same face count.
- Overdraw-reorder control (same geometry, reordered) to separate order from
  geometry.
- Dirichlet-smoothed QEM control (same topology, smoothed positions) to
  isolate any benefit of the new cost model from standard Laplacian smoothing.
- Metrics: analytic expected quads, per-view touched-quad count in the CPU
  rasterizer, PSNR/SSIM/LDR-FLIP/silhouette XOR, sampled/continuous surface
  distance and normal agreement, and (when hardware is available) Iris Xe GPU
  p50 at matched image quality. Complete preprocessing cost is reported.

## 8. Cheap falsification gate

On exposed torus (1,152 -> 768 faces) first, then rounded_cube if it passes:

1. The expected-cell formula must match brute-force random-offset cell counts
   on synthetic triangles (mean absolute error <= 1e-3 cells, and the 3D
   view/roll formula matches Monte Carlo within its sampling error).
2. RQC must reduce analytic expected quads (equivalently `E_total`) by at
   least 5% versus same-face QEM and meshoptimizer, or reduce measured
   per-view touched quads by at least 5%, with exact face count and topology /
   boundary / fold audits passing.
3. The image-quality cost must stay within the predeclared margin: PSNR no
   worse than `-0.25 dB` versus QEM, silhouette XOR and surface/normal metrics
   not worse, on the frozen views. The Dirichlet-QEM control must not explain
   the entire quad reduction if the claim is the new cost model rather than
   smoothing alone.
4. If (1)-(3) fail, close RQC at this configuration without tuning. If they
   pass, freeze a protocol for a second asset, more views (including fixed
   screen roll), and GPU timing before any claim.

No full evaluation, held-out claim, production change, or commit is part of
this preflight.

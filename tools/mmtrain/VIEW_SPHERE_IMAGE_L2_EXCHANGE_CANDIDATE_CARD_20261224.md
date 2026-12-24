# Candidate card: View-Sphere Image-L2 Exchange (VSIE), 2026-12-24

Status: **closed as a general metric lead (2026-12-24).** See
[VIEW_SPHERE_IMAGE_L2_EXCHANGE_RESULT_20261224.md](VIEW_SPHERE_IMAGE_L2_EXCHANGE_RESULT_20261224.md).
The 32-direction prototype ranked better than D/XYZ on all five Monkey
budgets, but the selected meshes passed only 1/5 full quality budgets and the
fixed second-asset replication failed its 4/5 D/N criterion (3/5 stages;
rounded_cube 6-7 was strongly negative). Do not tune quadrature, grid,
weights, or thresholds after observing this result. This is not a novelty
claim or authorization to change production code.

## 1. State and representation

For a legal exchange group `(a, b)`, represent each side by its
flat-shaded orthographic image function `I_P(v, u)` over every view
direction `v in S^2` and image point `u in R^2`:

```text
I_P(v,u) = sum_{f in P} (c0 + c1 |n_f . v|) 1[P_v f contains u],
```

where `P_v` is orthographic projection along `v`. For a local
patch, this is the patch's own raster image (with a z-buffer inside the patch);
the full-mesh image is the analogous sum over all selected faces.

The candidate energy of an exchange group is the **full view-sphere integrated
L2 image difference**:

```text
E_VSIE(a,b) = (1 / 4 pi) integral_{S^2}
              integral_{R^2} (I_a(v,u) - I_b(v,u))^2 du dv.
```

Unlike a zonal normal kernel, this state uses projected positions, spatial
extent, overlap, orientation, and flat shading together.

## 2. Exact legal edit / solver operation

The legal edit is any boundary-preserving exact-budget exchange group from the
existing rim-valid decomposition (or a local disk replacement in a simplifier).
For a fixed target face count, select groups by solving the exact 0-1 knapsack
on `E_VSIE`; all selected unions preserve the oriented boundary and the
target face count. A local simplifier can instead use `E_VSIE` as a
collapse/star priority while keeping the same topology and boundary guards.

For a discrete implementation, evaluate the integral either by:

- deterministic spherical quadrature (Fibonacci/Gauss-Legendre-style directions)
  and exact 2D projection polygon overlap, or
- an analytic triangle-pair projected-overlap/form-factor kernel when the
  planar-overlap terms are available.

The prototype gate uses a fixed Fibonacci quadrature and a z-buffered local
patch rasterizer; it does not use the eight scoring views.

## 3. Claimed invariant or guarantee

- **All-view, rotation-invariant image energy.** `E_VSIE` is defined by
  an integral over the whole view sphere and is invariant to rigid motions and
  vertex relabeling. It has no finite-view sampling bias in its continuous
  definition.
- **Exact under the stated image model.** With additive flat shading and
  orthographic projection, the squared image difference expansion is exactly
  the integral of pairwise projected-overlap terms weighted by the two
  face-shading functions. With the patch z-buffer, the energy is exact for
  each patch's isolated raster image.
- **Budget legality.** Every selected subset of commuting exchange groups
  remains legal and exact-budget by the existing cycle-space/rim theorem.
- **Scope.** This ignores occlusion by geometry outside the compared patch,
  specular/texture appearance, and is not a pointwise/Hausdorff bound. Those
  are empirical or later-stage gates.

## 4. Closest prior art and source-checked difference

- **Lindstrom and Turk (2000)** rank image-driven collapses using rendered
  images over a fixed set of 20 views. VSIE integrates over the view sphere
  and includes full 2D projected overlap rather than a finite view list.
- **ManyMesh analytic view-sphere kernel (closed 2026-12-23)** used only
  `|n.m|` and nearest-centroid matching, so it had no spatial extent or
  projected-overlap information. VSIE changes the state to full orthographic
  flat-shaded patch images and includes position, area, overlap, and shading.
- **Spherical-harmonic / spherical-integration and radiosity form factors**
  establish spherical integration and view-factor machinery. The remaining
  distinction is using the projected-overlap image L2 quadratic form as a
  legal exact-budget LOD exchange objective; this needs a full primary-source
  check before any novelty claim.
- **FastMesh / view-dependent simplification** use screen-space geometric and
  projected-area criteria, not an all-view integrated raster image quadratic.

This is a bounded prior-art distinction, not a claim of priority.

## 5. Strongest baselines and equal-resource comparison

- archived view-independent geometry selectors `D`, `N`, `A`,
  `C`, and `XYZ` on the frozen Monkey exchange trace;
- the frozen static `ico12 + 0.01 N` selector and same-face
  meshoptimizer v1.3 snapshots;
- future local-simplifier comparisons against QEM/CornerSimplifier and
  meshoptimizer at exact face counts, with reported build/render time and
  geometry/surface checks.

The prototype gate uses the same 1,709 groups, source positions, exact face
savings, and archived eight-oblique-view diagonal SSE reference terms. Cost of
computing the quadrature is reported.

## 6. Cheap falsification gate

On the frozen exposed Monkey trace:

1. Compute `E_VSIE` for all five budgets using 32 fixed Fibonacci view
   directions, 16x16 local image grids, a patch z-buffer, flat headlight
   shading, and projected-area weighting. No scoring view may be used.
2. Compare each budget's per-group ranking with the archived linear
   eight-oblique-view diagonal SSE coefficients in
   `out/endpoint-bucket-20261221.json` using Spearman correlation.
3. Reject VSIE if its five-budget mean Spearman is at most `0.35`, if it
   fails to beat `D` on at least `4/5` budgets, or if it fails to
   beat archived `XYZ` on at least `3/5` budgets.
4. Reject on any non-finite/empty patch image, any skipped group, or if the
   metric computation exceeds 60 seconds on the five-budget trace.

Only a pass opens a development prototype for VSIE-based selection and
matched-face rendering. No held-out cohort or SIGGRAPH claim follows.

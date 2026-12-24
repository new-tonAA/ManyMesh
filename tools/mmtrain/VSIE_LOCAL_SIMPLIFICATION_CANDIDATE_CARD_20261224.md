# Candidate card: VSIE-guided local simplification, 2026-12-24

Status: **closed on the exposed torus development gate (2026-12-24).** See
[VSIE_LOCAL_SIMPLIFICATION_RESULT_20261224.md](VSIE_LOCAL_SIMPLIFICATION_RESULT_20261224.md).
VSIE local priority lost to `ProgressiveQEM` on image quality, silhouette
XOR, surface metrics, and runtime. Do not tune this configuration. This card
follows
the VSIE metric result:
[VIEW_SPHERE_IMAGE_L2_EXCHANGE_RESULT_20261224.md](VIEW_SPHERE_IMAGE_L2_EXCHANGE_RESULT_20261224.md).
The metric's view-sphere rank gate passed; this card tested it as a legal
local collapse priority rather than an exchange-selection score.

## 1. State and representation

The state is a triangle mesh with current vertex positions and face set. For
a candidate legal edge collapse `(u,v)` with replacement position
`x*`, let `P_old` be the set of faces incident to
`u` or `v` and `P_new` the remapped nondegenerate
faces after replacing `v` by `u` and placing `u` at
`x*`. Each patch is represented by its orthographic flat-headlight
image function `I_P(v,u)` over the view sphere, as in VSIE.

## 2. Exact legal edit / solver operation

The legal edit is an edge collapse satisfying the existing closed-mesh link
condition, orientation and triangle-quality guards. Its priority is the local
view-sphere image-L2 patch energy

```text
E_local(u,v;x*) = (1 / 4 pi) integral_{S^2}
                  integral_{R^2} (I_old(v,u) - I_new(v,u))^2 du dv.
```

The prototype evaluates the integral with a fixed Fibonacci quadrature and
local z-buffered patch rasters, pushes each legal edge/placement into a
priority queue keyed by `E_local`, and pops the minimum until the exact
target face count is reached. It regenerates affected edge candidates after
each collapse, and uses the QEM-optimal placement (or the midpoint fallback)
so the placement rule is explicit.

## 3. Claimed invariant or guarantee

- **Legal topology and exact facing budget.** Every accepted collapse passes
  the existing link/orientation/quality guards; each closed-mesh collapse
  removes two triangles, so a target with matching parity is hit exactly.
- **View-sphere invariant local cost.** The continuous cost is invariant to
  rigid motions and uses the full view sphere rather than a finite scoring
  view set. The discrete quadrature is a declared approximation.
- **Scope.** The cost is local to the affected patch and is not a global
  Hausdorff or final-render error bound. It includes spatial projection and
  flat shading but ignores occlusion by the rest of the mesh. Global quality
  and transfer must be measured.

## 4. Closest prior art and difference

- **QEM / ProgressiveQEM** ranks legal collapses by geometric quadric error.
  This candidate replaces only the queue priority with a view-sphere image
  patch energy while retaining the same legality contract.
- **Lindstrom and Turk (2000)** use fixed-view rendered-image collapse costs.
  The candidate's cost is an integrated view-sphere image functional rather
  than a fixed camera list.
- **VSIE exchange metric** was tested as an additive exact-budget exchange
  selector; this candidate uses the same functional as a local collapse
  priority on a single mesh, avoiding exchange-group mixtures.
- **Normal-only view-sphere kernel** was closed after failing rank correlation.
  The new cost includes position, projected overlap and flat shading.

The distinction is provisional and needs a full primary-source check before a
novelty claim.

## 5. Strongest baselines and equal-resource comparison

- the repository's legal Python `ProgressiveQEM` at the same target
  face count and the same legal input;
- meshoptimizer v1.3 at exact matched faces when the prototype is extended to
  the full benchmark;
- fixed-view image-driven collapse and the archived VSIE exchange selector as
  controls.

The first development comparison uses the exposed torus fixture, source
1,152 faces, exact target 768 faces, 24 fixed non-scoring view directions for
final image scoring, and identical source/reference/framing. Report PSNR,
silhouette XOR, sampled surface distance/normals, topology/boundary checks,
and complete prototype runtime.

## 6. Cheap falsification gate

On the exposed torus fixture:

1. Run the same legal collapse machinery with QEM priority and with
   `E_local` priority (fixed 16-direction/12x12 local quadrature,
   QEM-optimal placement with midpoint fallback) to exact target 768 faces.
2. Render source and both outputs from 24 fixed non-scoring Fibonacci views
   at 32x32 with the same flat headlight image model; compute PSNR and
   silhouette XOR. Compute 20,000-sample bidirectional surface distance and
   normal agreement.
3. Reject this configuration if VSIE priority does not improve PSNR over QEM
   by at least `0.5 dB` or reduce image MSE by at least 10%, if silhouette
   XOR regresses, if either output fails topology/boundary audit, or if the
   prototype exceeds 10 minutes on this fixture.

A pass opens only a second-asset development prototype; no held-out or
SIGGRAPH claim follows.

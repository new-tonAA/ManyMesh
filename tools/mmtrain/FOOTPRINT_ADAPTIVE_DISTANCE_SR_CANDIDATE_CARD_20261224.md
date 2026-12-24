# Candidate card: footprint-adaptive distance LOD with tiny learned SR

Status: **three-asset footprint scaling, high-res tiny SR vs bicubic/FSR1, and
Monkey cross-asset negative; not cleared.** See the
[torus result](FOOTPRINT_ADAPTIVE_DISTANCE_SR_RESULT_20261224.md),
[Monkey result](FOOTPRINT_ADAPTIVE_DISTANCE_SR_MONKEY_RESULT_20261224.md),
[high-res torus result](FOOTPRINT_ADAPTIVE_DISTANCE_SR_HIGHRES_RESULT_20261224.md),
[rounded_cube result](FOOTPRINT_ADAPTIVE_DISTANCE_SR_ROUNDED_CUBE_RESULT_20261224.md),
and [policy summary](FOOTPRINT_ADAPTIVE_DISTANCE_SR_POLICY_20261224.md).
Material/texture rendering, anti-aliased metrics, multi-asset SR training, and
hardware timing remain unverified. This card adds
the two ideas requested by the user: (1) distance/pixel-footprint-based mesh
reduction, because several distant triangles collapse into one pixel; and (2) a
small learned super-resolution model for near views that must run on the local
machine (CPU PyTorch) before any mobile claim is possible. No mobile or GPU
claim is made here.

## What is new / provisional distinction

Distance LOD, screen-space geometric error and learned/mobile super-resolution
are established prior art. The repository already has:
- screen-space error projection in `libs/manymesh/src/GeometryError.cpp`
  (`worldError / depth * pixelsPerRadian`);
- scale-policy and FSR/TAAU screens (`QEM_SCALE_POLICY_*`, `FSR_SCALE_FRONTIER_*`,
  `FILAMENT_TAAU_*`) where fixed-scale FSR1/SGSR1/TAAU failed quality/cost gates;
- learned tiny SR experiments (`tools/mmtrain/train.py`, `out/m3`, Tiny 20k
  parameters) where generic mesh-plus-SR is explicitly not a new architecture.

This candidate tests a narrower mathematical/algorithmic question: can a
**projected-footprint face budget with a subpixel irrelevance bound**, combined
with a **distance-conditioned joint face/render-scale allocation**, give a
locally runnable tiny-SR-assisted LOD whose quality/cost trade-off is measured
at matched output resolution? The portable contribution would be the footprint
rule and its bound, not the SR network architecture.

## 1. Mathematics

Let a surface patch of world area `dA` at depth `d` under focal length `f`
pixels project to

```text
dA_px = dA * (f / d)^2 * |n . v|.
```

Over the view sphere, the mean absolute foreshortening is `E[|n . v|] = 1/2`
for a single face (and the mean silhouette area of a closed object is `S/4` by
Cauchy's projection formula). If a simplified mesh has `F` faces and projected
area `A_px`, its mean projected face footprint is

```text
a_px = A_px / F.
```

Under a box-filter pixel, a face whose projection covers a fraction `a < 1` of
a pixel contributes only `a` of that pixel's area-integral. If the local
shading variation over the face is bounded by `L` (intensity per pixel), the
subpixel geometry's effect on the resolved pixel is bounded by `O(a L)`; the
geometry detail is unresolved when `a_px << 1`. Setting a predeclared footprint
floor `tau` (in pixels squared) gives the useful face budget

```text
F_foot(d) = clamp(round(A_px(d) / tau), F_min, F_max),
```

which scales as `1/d^2` for a distant object (`A_px` proportional to projected
area) and saturates near the camera. Far objects with several triangles inside
one pixel can therefore be reduced to the footprint budget without retaining
subpixel geometry; near objects keep enough faces to resolve silhouette/depth.

For near views, an internal render resolution `r <= 1` (pixels scaled by `r^2`)
and a tiny SR model `U_theta` give a joint error/cost model

```text
E(F, r) ~= E_geo(F, r) + E_SR(r),      C(F, r) = c_F F + c_pix r^2 + c_SR(r).
```

The geometry budget is governed by the output pixel footprint (SR cannot
restore missing silhouette/depth geometry), while SR may recover resolved
shading/detail from a cheaper low-resolution render. The policy chooses
`(F, r)` per distance by minimizing cost subject to a frozen image tolerance;
far distances use `r = 1` and footprint-limited `F`, near distances may use
`r < 1` plus a local-runnable tiny SR model.

## 2. Algorithm (prototype scope)

1. Given camera depth/projection and source surface area, compute projected
   area `A_px` and footprint budget `F_foot(d)` at the predeclared `tau`.
2. Produce a legal QEM/meshoptimizer LOD at `F_foot` (or nearest legal face
   count).
3. If the projected face footprint is subpixel (`a_px <= tau`), render the
   reduced mesh at native resolution with no SR: geometry detail is below the
   pixel footprint.
4. If the view is near (`a_px > tau`), evaluate the tiny SR model at reduced
   internal resolution `r`; accept `r < 1` only if its local CPU latency and
   image error meet the predeclared budget. The model is a few-kiloparameter
   2x residual PixelShuffle CNN trained locally on CPU renders.
5. Report faces, internal/output resolution, parameter count, CPU inference
   latency, image metrics, and silhouette/coverage metrics per distance.

## 3. Claimed invariants / limits

- The footprint law gives a scale-invariant predicted face budget; the
  subpixel bound is an approximation under box filtering and smooth shading,
  not a bound on texture/depth discontinuities or exact Filament shading.
- SR is an auxiliary reconstruction operator; it cannot restore missing
  silhouette topology or occluded geometry. Missing geometry must still be
  controlled by the mesh budget.
- The tiny model is evaluated on local CPU PyTorch (`torch 2.7.1+cpu`); local
  runnability is necessary, not sufficient for mobile performance or power.

## 4. Strongest baselines / comparison

- Full source geometry at native output resolution.
- Same-face QEM/ProgressiveQEM and meshoptimizer v1.3 cuts at native resolution.
- Bicubic upscaling of the same low-resolution render (no learned network).
- Existing FSR1/TAAU fixed-scale results are prior controls (already failed
  their frozen quality/cost gates); no claim is made that this replaces them
  without a new matched hardware run.
- Equal output resolution, same views and reference; report PSNR, SSIM,
  silhouette XOR, faces, render scale, model parameters, CPU ms, and peak
  memory. Mobile/device measurement remains unverified.

## 5. Cheap falsification gate

On the exposed torus fixture, with CPU PyTorch and a tiny local SR model:

1. Distance/footprint law: over at least four projected object sizes, the
   minimum face budget within a frozen image margin should fall with projected
   area; a far view with several faces per pixel should admit large face
   reduction at small PSNR/XOR loss. If far views still need near-source face
   counts, the footprint rule is rejected.
2. Tiny SR feasibility: model parameters <= 20k and CPU inference measured;
   on held-out view directions the tiny model must beat bicubic 2x upscaling
   by a meaningful predeclared margin (e.g. >= 0.5 dB PSNR) without a material
   silhouette regression.
3. Joint near-field check: at the same face budget and output resolution,
   low-resolution render + tiny SR must beat bicubic on the held-out views;
   compare against native-resolution rendering. If SR adds no gain or costs
   dominate, close this configuration without tuning.

No production integration, hardware/mobile claim, or full confirmation run is
part of this preflight.

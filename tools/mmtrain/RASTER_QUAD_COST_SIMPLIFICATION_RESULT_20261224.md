# Raster-quad-cost simplification: minimal prototype result (2026-12-24)

**Decision.** Close RQC (raster-quad-cost-aware collapse) and the tangential
relaxation variant at the torus 1,152 -> 768 configuration. The analytic
Steiner/Crofton expected-quad formula and the isoperimetric edge-length lower
bound were verified, but the algorithmic trade-off fails the frozen gate: RQC
reduces projected quad touches by 3.30% versus QEM (4.65% versus meshopt) at a
1.75 dB PSNR cost, and tangential relaxation loses 10.41 dB PSNR for a 3.47%
quad reduction. Do not tune `lambdaQuad`, iteration count, or the smoothing
weight.

## 1. Formula verification

Two independent checks of the expected touched-cell identity
`E[#cells] = 1 + A/(q_x q_y) + w_x/q_x + w_y/q_y` (exact for a convex polygon
under uniform subpixel grid offset):

- 2D: four random triangles, average over 32x32 random offsets, exact
  Sutherland-Hodgman cell clipping; maximum absolute error `0.0189` cells.
- 3D view+roll Monte Carlo: random triangle with area `0.050928` and perimeter
  `1.434379`; 2,000 random rotations; predicted `1.742653`, measured
  `1.745640 +/- 0.004130` (absolute error `0.0030`).

The closed-form average `1 + A/(2 q^2) + P/(2 q)` and the isoperimetric bound
`E_total >= sqrt(3 sqrt(3) F S)` (equality iff equal-area congruent equilateral
faces) are therefore supported at this scale. Note that the per-view model
counts overdraw-inclusive quad touches (a triangle contributes once per quad it
touches), not unique covered screen blocks.

## 2. Prototype arms on exposed torus (1,152 -> 768 faces)

`lambdaQuad = 0.25`, 24 Fibonacci directions, 32x32 grid, source reference.
`edgeGap` is `E_total / sqrt(3 sqrt(3) F S)`.

| Arm | Edge length | edgeGap | Projected quads | PSNR (dB) | Silhouette XOR | Chamfer | Normal |
|---|---:|---:|---:|---:|---:|---:|---:|
| ProgressiveQEM | 213.85 | 1.0844 | 2772.3 | 31.922 | 0.00151 | 0.011112 | 0.991080 |
| RQC (lambda 0.25) | 203.18 | 1.0315 | 2680.9 | 30.171 | 0.00293 | 0.011102 | 0.990886 |
| Dirichlet QEM (mu 1.0) | 176.82 | 1.1229 | 2305.0 | 10.989 | 0.19621 | 0.086677 | 0.939978 |
| meshoptimizer v1.3 | 217.45 | 1.1026 | 2811.5 | 28.579 | 0.00264 | 0.011320 | 0.988722 |

RQC improves the isoperimetric gap (1.0844 -> 1.0315) and reduces projected
quads by 3.30% versus QEM and 4.65% versus meshopt, but the image and
shape-consistency cost fails the gate (PSNR delta `-1.751 dB`, XOR and normal
regression). The unconstrained Dirichlet control reduces edges by 16.9% only
by shrinking the surface (PSNR 10.99 dB); its `edgeGap` worsens because the
normalization area shrinks. The tangential-relaxation control (vertices
reprojected to the source surface, 8 accepted iterations) gives 203.72 edge
length, edgeGap 1.0467, 2676.0 projected quads (3.47% reduction) but PSNR
21.512 dB (`-10.410 dB`) because tangential motion changes flat-shaded face
normals on the proxy renderer.

## 3. Gate and interpretation

- Formula verification: **pass**.
- Projected-quad reduction `>= 5%` versus both QEM and meshopt: **fail**
  (3.30% / 4.65% for RQC; 3.47% / 4.82% for tangential).
- PSNR within `-0.25 dB` of QEM: **fail** (`-1.751 dB` / `-10.410 dB`).
- XOR and surface/normal non-inferiority: **fail** (XOR and normal regress for
  RQC; tangential invalidates the proxy image).
- Exact face count, topology and fold/quality guards: **pass**.

The torus QEM mesh is already within 8.44% of the equilateral edge-length
bound, so the variable edge term can yield at most a few percent quad
reduction; the fixed face-count and area terms dominate. Moving toward the
isoperimetric optimum redistributes triangle shapes and normals, which the
flat-shaded proxy penalizes. RQC is therefore closed as a simplification
objective at this configuration; the Steiner/Crofton formula and isoperimetric
bound remain a validated analytic note, not a method claim. No tuning or
second-asset run follows.

Receipts:
- `out/rqc-torus-20261224.json` (QEM, RQC, Dirichlet control, meshopt)
- `out/rqc-tangential-torus-20261224.json` (tangential relaxation)

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_raster_quad_cost_simplification.py
python -I tools/mmtrain/probe_tangential_quad_relaxation.py
```

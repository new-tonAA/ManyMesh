# Osculating Patch Simplification: torus development result, 2026-12-24

**Decision.** Close the tested OPS development prototype on the exposed torus
fixture. The second-order osculating-patch collapse energy matched the exact
target face count and passed topology, orientation, fold, and time guards, but
failed the pre-registered quality gate: PSNR fell from 31.92 to 24.86 dB, image
MSE increased by 407.8%, and silhouette XOR, surface distance, and normal
agreement all regressed. Do not tune the patch neighborhood, fit
regularization, Gauss-Newton iterations, or trust box after observing this
result.

## Tested configuration

The [candidate card](OSCULATING_PATCH_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
fits a six-coefficient quadratic height patch per source face in its tangent
frame, using source vertices within two graph steps of the face vertices. A
source vertex owns its incident face list; merging vertices concatenates the
lists with the same multiplicity as additive QEM plane accumulation. For a
cluster `C`, the energy is

```text
E_C(x) = sum_{f in C} A_f r_f(x)^2,
```

where `r_f` is the signed height residual to the face's quadratic patch. Each
active edge evaluates the energy at the endpoints, midpoint, and a
Gauss-Newton minimizer started from the midpoint (eight iterations, a 25%
endpoint-box trust margin). Legal collapses retain the existing link,
duplicate-face, orientation, and triangle-quality guards. On a planar source
the fitted coefficients are exactly zero, reducing the energy to plane QEM.

Scoring used 24 fixed non-scoring views at 32x32 with flat headlight shading
and 20,000-sample bidirectional surface statistics.

## Results

| Arm | Faces | Image PSNR (dB) | Image MSE | Silhouette XOR | Orientation consistent | Min face quality | Surface Chamfer mean | Normal agreement | Time (s) |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| ProgressiveQEM | 768 | 31.9219 | 0.00064241 | 0.001506 | yes | 0.442 | 0.011112 | 0.991080 | 0.55 |
| OPS | 768 | 24.8647 | 0.00326237 | 0.007853 | yes | 0.331 | 0.013332 | 0.986110 | 5.42 |

OPS passed the closed-torus topology audit (768 faces, 384 vertices, zero
boundary/nonmanifold/degenerate/duplicate faces, consistent orientation),
passed the fold and triangle-quality guards, and used 8,903 Gauss-Newton
solves. Those structural checks do not rescue the image/surface gate.

## Failure mechanism and closure

The local quadratic height patch is a high-order extrapolating surrogate.
Across the torus, fitted curvature terms reach magnitude 6.5 on the two
principal directions, so a coarse cluster's quartic residual is dominated by
patch extrapolation and tangent-frame mismatch rather than by the actual
source-surface distance. The resulting collapse sequence and placements
reduced surface accuracy, normal consistency, and silhouette agreement even
though the mesh stayed legal and reasonably shaped. The planar restriction
was verified numerically (maximum absolute fitted coefficient `0.0` on a
planar test), so this is a mechanism failure on curved geometry, not a
topology bug.

The pre-registered gate required a >= 0.5 dB PSNR gain or >= 10% MSE reduction,
no XOR/surface regression, legal topology with zero folds, exact target, and
<= 120 seconds. OPS passed topology, guard, exact-budget, and time conditions
but failed PSNR/MSE, XOR, and surface conditions. The osculating-patch
energy/placement configuration is closed; changing neighborhood, fit, or
optimizer settings on this fixture would be post-hoc.

## Artifacts and reproduction

- Candidate card:
  [OSCULATING_PATCH_SIMPLIFICATION_CANDIDATE_CARD_20261224.md](OSCULATING_PATCH_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
- Prototype:
  [probe_osculating_patch_simplification.py](probe_osculating_patch_simplification.py)
- Create-only receipt: `out/ops-torus-20261224.json`

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_osculating_patch_simplification.py `
  --output out/ops-torus-replay.json
```

No production C++, held-out asset, hardware timing, or SIGGRAPH claim follows.

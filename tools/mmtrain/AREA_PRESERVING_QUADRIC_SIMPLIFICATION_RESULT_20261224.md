# Area-Preserving Quadric Simplification: torus development result, 2026-12-24

**Decision.** Close the tested APQS development prototype on the exposed closed
torus fixture. The nonlinear SQP/KKT placement preserved surface area to
`2.20e-10` relative error and improved silhouette XOR, but failed the
pre-registered quality gate: PSNR fell by `0.140 dB`, image MSE increased by
`3.27%`, and Chamfer distance, tail distance, and normal consistency regressed.
Do not tune the SQP iterations, area residual tolerance, or fallback behavior
after observing this result.

## Tested configuration

The [candidate card](AREA_PRESERVING_QUADRIC_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
adds an exact local surface-area equality to accumulated QEM. For an interior
edge `(u,v)`, every surviving changed face contains `u` at the new position
`x`, and its cross product is affine in `x`; hence the affected-star area
`A_new(x)` is a sum of Euclidean norms of affine vectors. APQS solves

```text
min_x  [x;1]^T Q [x;1]     subject to     A_new(x) = A_old
```

using eight fixed sequential quadratic programming iterations, linearizing the
area equality and applying the closed-form three-dimensional KKT projection at
each iteration. An edge is queued only if the final relative area residual is
at most `1e-8`; no unconstrained fallback is used. Existing link, orientation,
duplicate-face, boundary-lock, and triangle-quality guards are retained.

Scoring used 24 fixed non-scoring views at 32x32 with flat headlight shading,
20,000-sample bidirectional surface statistics, and exact area/Cauchy checks.

## Results

| Arm | Faces | Image PSNR (dB) | Image MSE | Silhouette XOR | Chamfer L1 mean | Normal agreement | Surface area | Relative area error | Cauchy mean projected area | Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | 1,152 | - | - | - | - | - | 9.739843538 | 0 | 2.434960885 | - |
| ProgressiveQEM | 768 | 31.9219 | 0.00064241 | 0.001506 | 0.011112 | 0.991080 | 9.745112799 | +5.41e-4 | 2.436278200 | 0.53 |
| APQS | 768 | 31.7823 | 0.00066339 | **0.001139** | 0.011164 | 0.990960 | 9.739843540 | **2.20e-10** | 2.434960885 | 10.39 |

APQS passed the exact target count, closed-torus topology audit (zero
boundary/nonmanifold/degenerate/duplicate faces, consistent orientation), fold
and minimum-area guards, and exact area/Cauchy preservation: final area error
was `2.14e-9`, maximum per-constraint residual `8.77e-9`, with 4,432 queued
constraint evaluations and 2,777 nonconverged candidate skips. Its minimum
face quality dropped from `0.442` to `0.255`.

The image/geometry gate failed despite the improved silhouette XOR. PSNR and
MSE regressed, Chamfer L1 increased from `0.011112` to `0.011164`, maximum
sampled bidirectional distance increased from `0.038944` to `0.039368`, and
normal consistency decreased from `0.991080` to `0.990960`. QEM's own area
error was only `+0.054%`; forcing exact local area preservation therefore spent
placement freedom on a small scalar correction and slightly worsened local
surface accuracy and triangle quality.

## Closure

The Cauchy identity gives a clean view-sphere interpretation of the exact
area conservation, but it is not sufficient to clear the image/surface gate.
Changing SQP tolerances, iterations, or combining area with other objectives on
this fixture would be post-hoc tuning. The tested APQS configuration is closed.

## Artifacts and reproduction

- Candidate card:
  [AREA_PRESERVING_QUADRIC_SIMPLIFICATION_CANDIDATE_CARD_20261224.md](AREA_PRESERVING_QUADRIC_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
- Prototype:
  [probe_area_preserving_quadric_simplification.py](probe_area_preserving_quadric_simplification.py)
- Create-only receipt: `out/apqs-torus-20261224.json`

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_area_preserving_quadric_simplification.py `
  --output out/apqs-torus-replay.json
```

No production C++, held-out asset, hardware timing, or SIGGRAPH claim follows.

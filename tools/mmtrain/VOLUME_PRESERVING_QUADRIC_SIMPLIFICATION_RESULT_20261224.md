# Volume-Preserving Quadric Simplification: torus development result, 2026-12-24

**Decision.** Close the tested VPQS development prototype on the exposed closed
torus fixture under the pre-registered gate. VPQS produced a small positive
image signal and preserved signed volume to `1.89e-16` relative error, but its
PSNR gain was only `+0.042 dB` and image-MSE reduction `0.96%`, below the
required `+0.5 dB` or `10%`, and normal consistency and sampled tail distance
regressed slightly. Do not tune the constraint residual tolerance, candidate
selection, or fallback behavior after observing this result.

## Tested configuration

The [candidate card](VOLUME_PRESERVING_QUADRIC_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
adds an exact affine local signed-volume constraint to standard accumulated
QEM. For an interior edge `(u,v)`, the new affected-star determinant sum is
`c_uv . x`; the old sum is `s_uv`. VPQS solves

```text
min_x  [x;1]^T Q [x;1]     subject to     c_uv . x = s_uv
```

through the closed-form KKT projection of the unconstrained QEM optimum onto
the volume-preserving plane. Only edges with a nonsingular `A` and nonzero
constraint denominator are queued, so the accepted collapse sequence does not
fall back to unconstrained QEM on this closed fixture. The existing link,
orientation, duplicate-face, boundary-lock, and triangle-quality guards were
retained.

Scoring used 24 fixed non-scoring views at 32x32 with flat headlight shading,
20,000-sample bidirectional surface statistics, and exact signed-volume
checking.

## Results

| Arm | Faces | Image PSNR (dB) | Image MSE | Silhouette XOR | Chamfer L1 mean | Normal agreement | Signed volume | Volume error | Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | 1,152 | - | - | - | - | - | 1.174734609810 | 0 | - |
| ProgressiveQEM | 768 | 31.9219 | 0.00064241 | 0.001506 | 0.011112 | 0.991080 | 1.175485641764 | +0.000751 | 1.27 |
| VPQS | 768 | **31.9636** | **0.00063627** | **0.001424** | **0.011028** | 0.990930 | 1.174734609810 | **2.22e-16** | 4.73 |

VPQS passed the exact target count, closed-torus topology audit (zero
boundary/nonmanifold/degenerate/duplicate faces, consistent orientation),
fold and triangle-quality guards, and volume preservation: relative signed
volume error was `1.89e-16` over 192 collapses, with maximum per-constraint
residual `8.33e-17`. Its minimum face quality improved from `0.442` to `0.606`.

The gate failed on quality magnitude and surface non-regression. PSNR improved
by `0.042 dB` and MSE by `0.96%`, not the required `0.5 dB` or `10%`; normal
consistency decreased from `0.991080` to `0.990930`, and maximum sampled
bidirectional distance increased from `0.038944` to `0.042827`. The small image
gain is therefore not a cleared method result and does not justify a second
asset, meshopt comparison, or production integration.

## Closure

The volume constraint is exact and mathematically clean, but this local scalar
integral is not sufficient to beat QEM's image/surface gate at the tested
budget. Changing the constraint tolerance, allowing unconstrained fallback, or
mixing volume with another objective on this fixture would be post-hoc tuning.
The tested VPQS configuration is closed.

## Artifacts and reproduction

- Candidate card:
  [VOLUME_PRESERVING_QUADRIC_SIMPLIFICATION_CANDIDATE_CARD_20261224.md](VOLUME_PRESERVING_QUADRIC_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
- Prototype:
  [probe_volume_preserving_quadric_simplification.py](probe_volume_preserving_quadric_simplification.py)
- Create-only receipt: `out/vpqs-torus-20261224.json`

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_volume_preserving_quadric_simplification.py `
  --output out/vpqs-torus-replay.json
```

No production C++, held-out asset, hardware timing, or SIGGRAPH claim follows.

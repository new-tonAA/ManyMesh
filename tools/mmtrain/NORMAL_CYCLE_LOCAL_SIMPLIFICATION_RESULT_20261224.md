# Normal-Cycle Local Simplification: torus development result, 2026-12-24

**Decision.** Close the tested NCLS development prototype on the exposed torus
fixture. The full face-edge-vertex normal-cycle atom energy matched the exact
target face count and passed topology, orientation, and fold guards, but failed
the pre-registered quality gate: PSNR fell from 31.92 to 29.77 dB, image MSE
increased by 64.3%, and silhouette XOR, surface distance, and normal agreement
all regressed. Do not tune the atom weights, kernel bandwidths, or candidate
placements after observing this result.

## Tested configuration

The [candidate card](NORMAL_CYCLE_LOCAL_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
builds a nondimensionalized full normal-cycle atom measure for each affected
star:

- face atoms `A_f / A_bar` at the face centroid with the oriented face normal;
- edge atoms `l_e theta_e / L_bar` at the edge midpoint with the bisector
  curvature normal;
- vertex atoms from the angle defect `2 pi - sum angles` with the
  angle-weighted vertex normal.

The discrepancy is the RKHS norm of the signed old-minus-new atom measure with
fixed position bandwidth `L_bar` (median source edge length) and normal
bandwidth `0.5`. Each active edge is evaluated at `p_u`, `p_v`, their midpoint,
and the old atom-mass barycenter; the lowest-energy legal candidate is selected
as the collapse placement and queue cost. Existing link, duplicate-face,
orientation, and triangle-quality guards are retained.

Scoring used 24 fixed non-scoring views at 32x32 with flat headlight shading
and 20,000-sample bidirectional surface statistics.

## Results

| Arm | Faces | Image PSNR (dB) | Image MSE | Silhouette XOR | Orientation consistent | Min face quality | Surface Chamfer mean | Normal agreement | Time (s) |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| ProgressiveQEM | 768 | 31.9219 | 0.00064241 | 0.001506 | yes | 0.442 | 0.011112 | 0.991080 | 0.59 |
| NCLS | 768 | 29.7658 | 0.00105540 | 0.002686 | yes | 0.550 | 0.011304 | 0.990367 | 73.25 |

NCLS passed the closed-torus topology audit (768 faces, 384 vertices, zero
boundary/nonmanifold/degenerate/duplicate faces, consistent orientation),
had zero folds by the orientation guard, and improved minimum triangle quality
from 0.442 to 0.550. Those structural gains do not rescue the image/surface
gate.

## Failure mechanism and closure

The RKHS discrepancy compares unnormalized old and new atom masses, so every
removed face contributes a mass-loss floor that is not a pure geometric error
increment. The selected collapses preserved the nondimensionalized kernel
distribution and regular triangle quality while allowing larger geometric
deviation from the source surface. This produced worse sampled Chamfer
distance, worse normal agreement, more silhouette XOR, and a 64.3% image-MSE
increase. Curvature-aware state and better triangle quality were not sufficient
to beat QEM's plane-distance objective on this fixture.

The pre-registered gate required a >= 0.5 dB PSNR gain or >= 10% MSE reduction,
no XOR/surface regression, legal topology with zero folds, exact target, and
<= 120 seconds. NCLS passed topology, guard, exact-budget, and time conditions
(73.25 s, 33,452 normal-cycle evaluations) but failed the PSNR/MSE, XOR, and
surface conditions. The face-edge-vertex atom kernel and evaluated placement
set are closed as a local collapse mechanism; changing kernel bandwidths,
weights, or placements on this fixture would be post-hoc.

## Artifacts and reproduction

- Candidate card:
  [NORMAL_CYCLE_LOCAL_SIMPLIFICATION_CANDIDATE_CARD_20261224.md](NORMAL_CYCLE_LOCAL_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
- Prototype:
  [probe_normal_cycle_local_simplification.py](probe_normal_cycle_local_simplification.py)
- Create-only receipt: `out/ncls-torus-20261224.json`

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_normal_cycle_local_simplification.py `
  --output out/ncls-torus-replay.json
```

No production C++, held-out asset, hardware timing, or SIGGRAPH claim follows.

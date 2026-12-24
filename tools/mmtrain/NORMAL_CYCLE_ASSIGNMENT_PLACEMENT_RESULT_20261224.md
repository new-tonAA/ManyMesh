# Normal-Cycle Assignment Placement: torus development result, 2026-12-24

**Decision.** Close the tested NCAP development prototype on the exposed
torus fixture. The fixed-topology two-iteration nearest-assignment plus
quadratic placement failed the pre-registered gate: PSNR fell from 31.92 to
26.91 dB, image MSE increased by 217.1%, and silhouette XOR, surface distance,
and normal agreement all regressed. Do not tune the assignment normal weight,
plane weight, or regularizers after observing this result.

## Tested configuration

The [candidate card](NORMAL_CYCLE_ASSIGNMENT_PLACEMENT_CANDIDATE_CARD_20261224.md)
keeps the legal `ProgressiveQEM` topology at exactly 768 faces from the
1,152-face torus source and applies two outer iterations of:

- nearest-cost source-to-target assignment with dimensionless face-atom cost
  `||c_i-c_j||^2 / D^2 + 0.25 (1 - n_i.n_j)`;
- area-weighted assigned source centroid and normalized source normal per
  target face;
- a sparse quadratic over free vertex positions combining centroid fitting
  (`alpha = 0.25` normal-plane term), edge regularization
  (`beta = 0.05 * mean(m_j)`), and a small position prior
  (`gamma = 1e-6 * mean(m_j)`).

Scoring used 24 fixed non-scoring views at 32x32 with flat headlight shading
and 20,000-sample bidirectional surface statistics.

## Results

| Arm | Faces | Image PSNR (dB) | Image MSE | Silhouette XOR | Folded faces | Surface Chamfer mean | Normal agreement | Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ProgressiveQEM | 768 | 31.9219 | 0.00064241 | 0.001506 | 0 | 0.011112 | 0.991080 | 0.78 |
| NCAP | 768 | 26.9098 | 0.00203715 | 0.003418 | 0 | 0.011300 | 0.987891 | 2.09 |

The NCAP output passed the closed-torus topology audit (exactly 768 faces,
384 vertices, no boundary/nonmanifold/duplicate/degenerate faces) and had no
folded faces (`minOrientationCosine = 0.9845`). Those structural checks do not
rescue the pre-registered image and surface gate.

## Failure mechanism and closure

The hard nearest assignment covered 764 target faces in iteration 0 and only
728 in iteration 1, leaving 40 target faces without direct assigned mass at
the final iteration. The area-weighted source centroids and linearized
normal-plane targets are therefore discontinuous local surrogates rather than
a transport plan or an exact surface correspondence. Pulling the fixed
topology toward those targets moved vertices by up to 0.0782 world units and
degraded the local surface and rendered silhouette; the quadratic solve and
edge prior did preserve legal topology and orientation.

The pre-registered gate required a >= 0.5 dB PSNR gain or >= 10% MSE reduction,
no XOR/surface regression, legal topology, zero folds, and <= 120 s. NCAP
failed the PSNR/MSE, XOR, and surface conditions while passing topology,
guard, and time conditions. Nearest-face placement and local face-atom
assignment are therefore closed as placement mechanisms under this tested
formulation; tuning weights or iteration count on this fixture would be
post-hoc. A genuinely different operation or guarantee needs a new candidate
card.

## Artifacts and reproduction

- Candidate card:
  [NORMAL_CYCLE_ASSIGNMENT_PLACEMENT_CANDIDATE_CARD_20261224.md](NORMAL_CYCLE_ASSIGNMENT_PLACEMENT_CANDIDATE_CARD_20261224.md)
- Prototype:
  [probe_normal_cycle_assignment_placement.py](probe_normal_cycle_assignment_placement.py)
- Create-only receipt: `out/ncap-placement-20261224.json`

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_normal_cycle_assignment_placement.py `
  --output out/ncap-placement-replay.json
```

No production C++, held-out asset, hardware timing, or SIGGRAPH claim follows.

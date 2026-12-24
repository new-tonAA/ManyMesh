# Normal-Cycle OT Placement: torus development result, 2026-12-24

**Decision.** Close the tested NCOTP development prototype on the exposed
torus fixture. After fixing a QP linear-term sign error in the first run, the
corrected three-iteration Sinkhorn-plus-quadratic placement still failed the
pre-registered gate: PSNR fell from 31.92 to 11.58 dB, 75 faces folded, and
silhouette and surface metrics regressed. Do not tune epsilon, the normal
weight, or the edge regularizer after observing this result.

The first receipt (create-only) is retained as the sign-error diagnostic; the
decision uses the corrected `-v2` receipt.

## Tested configuration

The [candidate card](NORMAL_CYCLE_OT_PLACEMENT_CANDIDATE_CARD_20261224.md)
keeps the legal QEM topology at exactly 768 faces from the 1,152-face torus
source and applies three outer iterations of:

- area-normalized face-atom OT with cost
  `||c_i-c_j||^2 / D^2 + 0.25 (1 - n_i.n_j)`;
- 50 Sinkhorn iterations at `epsilon = 0.05`;
- centroid-barycenter quadratic placement with edge regularization
  `beta = 0.05 * mean(m_j)` and position prior
  `gamma = 1e-6 * mean(m_j)`.

Scoring used 24 fixed non-scoring views at 32x32 with flat headlight shading
and 20,000-sample bidirectional surface statistics.

## Results

| Arm | Faces | Image PSNR (dB) | Image MSE | Silhouette XOR | Folded faces | Surface Chamfer mean | Normal agreement |
|---|---:|---:|---:|---:|---:|---:|---:|
| ProgressiveQEM | 768 | 31.9219 | 0.00064241 | 0.001506 | 0 | 0.011112 | 0.991080 |
| NCOTP (corrected) | 768 | 11.5839 | 0.06943981 | 0.165731 | 75 | 0.083309 | 0.814001 |

Both output face sets passed the closed-torus topology audit (exactly 768
faces, no boundary/nonmanifold/duplicate/degenerate faces), but the geometric
placement is unusable.

## Failure mechanism

The Sinkhorn plan at `epsilon = 0.05` is diffuse relative to the
normalized local face cost (whose nearby-face scale is around
`10^-3`). The resulting target face barycenters are local averages
rather than local correspondences; their mean center shift was about 0.119
world units, comparable to the torus thickness scale. A centroid-only
quadratic term with the fixed edge weight then folded 75 faces and moved
vertices by up to 0.366 world units. This is a mechanism/parameterization
failure of the declared entropic/centroid surrogate, not a topology bug.

An exact or much sharper OT plan, orientation-aware placement constraints, or
a different legal edit class would be a new candidate and must have its own
pre-registered gate. Nearest-face placement is already the closed CF-QL
proxy; changing Sinkhorn epsilon on this fixture after observing the result
would be post-hoc tuning.

## Artifacts and reproduction

- Candidate card:
  [NORMAL_CYCLE_OT_PLACEMENT_CANDIDATE_CARD_20261224.md](NORMAL_CYCLE_OT_PLACEMENT_CANDIDATE_CARD_20261224.md)
- Prototype:
  [probe_normal_cycle_ot_placement.py](probe_normal_cycle_ot_placement.py)
- Receipts: `out/ncotp-placement-20261224.json` (first run with
  QP sign error) and `out/ncotp-placement-20261224-v2.json` (corrected
  decision receipt), both create-only.

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_normal_cycle_ot_placement.py \
  --output out/ncotp-placement-replay.json
```

No production C++, held-out asset, hardware timing, or SIGGRAPH claim follows.

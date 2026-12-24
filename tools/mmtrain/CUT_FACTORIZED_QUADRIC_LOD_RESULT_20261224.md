# Cut-Factorized Quadric LOD: Monkey falsification result, 2026-12-24

**Decision.** Close the tested **Cut-Factorized Quadric LOD (CF-QL)**
fixed-correspondence construction on the exposed Monkey cut. The Schur
elimination identity was verified to machine precision, and seam relaxation
improved the quadratic proxy and sampled surface distance over the original
cut. However, no tested coarse shape-regularization setting met the
pre-registered guard and comparison gate simultaneously: weak regularization
produced folded faces and normal regression, while strong regularization
eliminated most folds but made seam relaxation lose to interior-only
optimization. Do not tune this proxy further.

This tests one fixed-correspondence point/face quadratic on one reused
fixture. It is not a negative result for every possible cut-factorized
quadratic representation. Reopening requires a genuinely different energy
state (for example, QEM quadrics tracked through the collapse history rather
than nearest-face correspondence) and a fresh pre-registered gate.

## Mechanism tested

The pre-registered
[candidate card](CUT_FACTORIZED_QUADRIC_LOD_CANDIDATE_CARD_20261224.md)
stores per-node quadratic energies, reduces each node to a boundary Schur
complement plus an affine interior response, and solves the assembled seam
system for a legal cut. The prototype uses:

- forward fixed correspondence from each source-face centroid to its closest
  barycentric point on the original cut;
- reverse fixed correspondence from each cut-face centroid to its closest
  point on the source surface;
- per-node edge-vector preservation with weight
  `edge_relative * median_positive_data_diagonal`;
- a tiny position prior for numerical positive definiteness.

All reported runs use exact 7,872-face topology, 168 locked external-boundary
vertices, 1,653 free seam vertices, and the same source reference.

## Algebra check

For every run, the assembled seam solve reproduced the direct global sparse
quadratic solution:

| Run | Seam vs direct relative position error | Energy error |
|---|---:|---:|
| `edge_relative = 0.02` | `1.46e-15` | `1.20e-15` |
| `edge_relative = 0.1` | `8.51e-16` | `1.48e-15` |
| `edge_relative = 0.5` | `8.51e-16` | `7.22e-16` |
| `edge_relative = 2.0` | `4.86e-16` | `6.94e-18` |

Thus the cut-composability/order-independence part of the mechanism is sound.
The failure is in the quality/guard comparison, not the Schur algebra.

## Quality gate results

The primary metric is the area-weighted bidirectional mean point-to-surface
distance normalized by the source bounding-box diagonal. The original cut is
`5.77258e-4`; its normal error is `6.9523e-3`.

| `edge_relative` | Interior-only mean | Seam-relaxed mean | Improvement vs original | Improvement vs interior-only | Folded faces | Seam normal error |
|---:|---:|---:|---:|---:|---:|---:|
| 0.02 | `3.36515e-4` | `3.16733e-4` | 45.13% | 5.88% | 22 | `1.1447e-2` |
| 0.1 | `3.38480e-4` | `3.21598e-4` | 44.29% | 4.99% | 19 | `9.5220e-3` |
| 0.5 | `3.50703e-4` | `3.42479e-4` | 40.67% | 2.34% | 7 | `7.7896e-3` |
| 2.0 | `3.80802e-4` | `3.87160e-4` | 32.93% | -1.67% | 2 | `6.9050e-3` |

The frozen gate required all of: exact Schur equivalence, improvement over
original at least 5%, improvement over interior-only at least 2%, no folded or
degenerate faces, and no normal-agreement regression. Every row fails at
least one condition:

- `0.02/0.1/0.5` pass both improvement margins but fold faces and regress
  normal agreement.
- `2.0` nearly eliminates folds and clears normal agreement, but seam
  relaxation is worse than interior-only and still has two folded faces.

An earlier unregularized plane-energy prototype (receipts
`out/cut-factorized-quadric-lod-20261224.json` and
`out/cut-factorized-quadric-lod-20261224-v2.json`) produced hundreds of
folded faces and was discarded as an unstable energy, not used to reopen or
close the mechanism by itself.

## Why the proxy failed

The fixed nearest-face correspondence is not the quadric state of a real
simplification history. Plane terms leave tangential directions weak and can
reduce quadratic energy by flattening or rotating faces; point correspondences
are better conditioned but still pull different patch regions toward
conflicting nearest points. A shape regularizer strong enough to remove
nearly all folds then contributes most of the stiffness, so freeing seam
variables loses its advantage. This is a concrete obstruction to using
nearest-face correspondence as a substitute for tracked QEM quadrics.

## Artifacts and reproduction

The prototype is
[probe_cut_factorized_quadric_lod.py](probe_cut_factorized_quadric_lod.py).
The create-only receipts are:

- `out/cut-factorized-quadric-lod-20261224-v3.json` (edge 0.02);
- `out/cut-factorized-quadric-lod-20261224-e010.json` (edge 0.1);
- `out/cut-factorized-quadric-lod-20261224-e050.json` (edge 0.5);
- `out/cut-factorized-quadric-lod-20261224-e200.json` (edge 2.0).

Reproduce one arm from the repository root:

```powershell
python -I tools/mmtrain/probe_cut_factorized_quadric_lod.py \
  --output out/cut-factorized-quadric-lod-replay.json --edge-relative 0.5
```

No production C++, renderer, held-out cohort, or image-quality result was
produced. The overall SIGGRAPH method goal remains open.


# Source-Aware VSIE Local Simplification: torus development result, 2026-12-24

**Decision.** Close the tested Source-Aware VSIE local collapse priority on
the exposed torus fixture. It failed the pre-registered gate against
`ProgressiveQEM`: PSNR fell from 31.92 to 12.39 dB, image MSE rose
by about 89.8x, silhouette XOR rose from 0.0015 to 0.107, and surface metrics
regressed. Do not tune the source-patch mapping, local quadrature, or
placement after observing this result.

This closes the source-referenced local-priority configuration. Together with
the earlier old/new VSIE local result, local view-sphere image priorities have
not produced a viable simplifier on this fixture.

## Tested configuration

The [candidate card](SOURCE_AWARE_VSIE_LOCAL_CANDIDATE_CARD_20261224.md)
starts from the 1,152-face torus source and uses legal `ProgressiveQEM`
topology operations to exact target 768 faces. For each candidate collapse:

- the affected current faces are mapped to a local source patch by the nearest
  source-face centroid per affected face;
- the priority is
  `E_VSIE(source, new_patch) - E_VSIE(source, old_patch)` under 12
  fixed Fibonacci views and an 8x8 local z-buffer grid;
- one legal placement per edge is chosen from the QEM target and midpoint;
- final scoring uses 24 fixed non-scoring views at 32x32 and 20,000-sample
  bidirectional surface statistics.

## Results

| Arm | Faces | Image PSNR (dB) | Image MSE | Silhouette XOR | Surface Chamfer mean | Normal agreement | Collapse seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| ProgressiveQEM | 768 | 31.9219 | 0.00064241 | 0.001506 | 0.011112 | 0.991080 | 0.53 |
| Source-Aware VSIE | 768 | 12.3902 | 0.05767352 | 0.107015 | 0.049156 | 0.909893 | 60.06 |

Both output face sets passed the closed-torus topology audit (exactly 768
faces, no boundary/nonmanifold/duplicate/degenerate faces). The failure is
image/surface quality and cost, not topology.

## Interpretation and limits

The nearest-source-face patch mapping is a local approximation and does not
track the exact source preimage of a collapsed current patch. A nearest-face
source patch can have a different spatial extent from the current patch; the
delta then over-rewards collapses that happen to reduce the local image
difference while losing global geometric correspondence. The result is
consistent with the earlier local VSIE failure: patch-only view-sphere image
similarity is not a sufficient simplification priority.

This is one exposed fixture, one coarse local quadrature, and one
source-patch mapping. It does not test exact source correspondence, an
orientation-aware residual, or a meshopt control. A successor would need a
genuinely new state or solver (for example, exact source-region tracking with
an orientation/coverage certificate), not a sweep of this local cost.

## Artifacts and reproduction

- Candidate card:
  [SOURCE_AWARE_VSIE_LOCAL_CANDIDATE_CARD_20261224.md](SOURCE_AWARE_VSIE_LOCAL_CANDIDATE_CARD_20261224.md)
- Prototype:
  [probe_source_aware_vsie_local.py](probe_source_aware_vsie_local.py)
- Receipt: `out/source-aware-vsie-local-20261224.json` (create-only)

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_source_aware_vsie_local.py
```

No production C++, held-out asset, hardware timing, or SIGGRAPH claim follows.

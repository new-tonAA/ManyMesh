# VSIE-guided local simplification: torus development result, 2026-12-24

**Decision.** Close the tested VSIE-guided local collapse priority on the
exposed torus fixture. It failed the pre-registered gate against the
repository's `ProgressiveQEM` baseline: image PSNR fell by 0.99 dB, MSE
rose by 25.5%, silhouette XOR and surface metrics regressed, and the VSIE
run was about 226x slower. Do not tune quadrature, grid, placement, or
thresholds after observing this result.

This closes the tested local collapse-priority configuration, not all possible
uses of a view-sphere image energy. The exchange-metric rank result remains a
positive development signal; the exchange exact-budget selection and the
local-priority prototypes both failed their full quality gates.

## Tested configuration

The [candidate card](VSIE_LOCAL_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
uses the repository's legal Python `ProgressiveQEM` on
`out/filter-real-candidates/torus.json` (1,152 source faces, 576
vertices) and replaces the queue priority with the VSIE local patch energy:

- 16 fixed Fibonacci view directions and 12x12 local patch rasters for the
  collapse priority;
- the best VSIE score among the standard four QEM placement candidates;
- the inherited link, orientation, and triangle-quality legality guards;
- exact target 768 faces;
- final scoring from 24 fixed non-scoring views at 32x32 with the same
  orthographic flat-headlight shading and 20,000-sample surface metrics.

## Results

| Arm | Faces | Image PSNR (dB) | Image MSE | Silhouette XOR | Surface Chamfer mean | Normal agreement | Time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Source reference | 1,152 | - | 0 | 0 | - | - | - |
| ProgressiveQEM | 768 | 31.9219 | 0.00064241 | 0.001506 | 0.011281 | 0.990247 | 0.68 s |
| VSIE local priority | 768 | 30.9356 | 0.00080619 | 0.002604 | 0.011379 | 0.990153 | 153.96 s |

Both outputs preserved exactly 768 faces and passed the closed-torus topology
audit (no boundary, nonmanifold, duplicate, or degenerate faces). The failure
is quality and cost, not legality.

1. PSNR change: **-0.9863 dB**.
2. Image MSE change: **increase of 25.49%**.
3. Silhouette XOR: **+0.00110** (worse).
4. Surface Chamfer and normal agreement: both worse than QEM.
5. Collapse stage time: **153.96 s vs 0.68 s** for VSIE vs QEM (the full
   receipt run, including shared scoring, was 199.5 s).

## Interpretation and limits

VSIE includes spatial projected overlap and shading, and it ranked exchange
groups well on the frozen Monkey trace (mean Spearman 0.4255). As a local
edge-collapse priority it overprefers collapses whose local patch images are
similar in the view-sphere integral, while losing the global geometric
correspondence that QEM preserves through accumulated quadrics. The result is
consistent with the exchange-selection finding: local view-sphere image
similarity alone is not enough to satisfy the full surface/silhouette
contract.

This is one exposed fixture, a placement-selection restriction (best VSIE
among QEM placement candidates), and one quadrature/grid configuration. It
does not test a meshopt control, another asset, or a different legal edit
class. A successor would need a genuinely different solver/representation,
not a parameter sweep of this local priority.

## Artifacts and reproduction

- Candidate card:
  [VSIE_LOCAL_SIMPLIFICATION_CANDIDATE_CARD_20261224.md](VSIE_LOCAL_SIMPLIFICATION_CANDIDATE_CARD_20261224.md)
- Prototype:
  [probe_vsie_local_simplification.py](probe_vsie_local_simplification.py)
- Receipt: `out/vsie-local-simplification-20261224.json` (create-only)

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_vsie_local_simplification.py
```

No production C++, held-out asset, hardware timing, or SIGGRAPH claim follows.

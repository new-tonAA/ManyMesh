# Scene LOD allocation: source-level prior-art delta (2026-12-25)

## Scope

This note checks whether scene-level allocation is a defensible algorithmic
distinction for the current Coverage-Calibrated Equal-MSE LOD (CCEM-LOD)
direction. It records a source-level comparison, not a novelty claim or a new
experiment.

## Closest sources

1. Sun et al., *Efficient Four-Level LOD Simplification for Single- and
   Multi-Mesh 3D Scenes Towards Scalable BIM/GIS/Digital Twin Integration*,
   ISPRS IJGI 15(2), 61 (published 2026-01-30),
   <https://doi.org/10.3390/ijgi15020061>.
   The paper builds cumulative QEM edge-collapse-loss curves, merges per-model
   collapse records into a scene curve, chooses scene-level simplification
   targets, and assigns model-specific rates to meet those targets
   (Sections 3.2-3.3 and 4.2). This directly occupies automatic heterogeneous
   multi-mesh simplification allocation based on aggregated per-object curves.
2. Gobbetti and Bouvier, *Time-critical multiresolution rendering of large
   complex models*, Computer-Aided Design 32(13), 785-803 (2000),
   <https://doi.org/10.1016/S0010-4485(00)00068-3>. The paper optimizes
   per-object mesh resolutions to maximize scene image quality under a frame
   time constraint.
3. US Patent Application 2023/0162445 A1, *Systems and methods for generating
   a simplified polygonal mesh*,
   <https://patents.google.com/patent/US20230162445A1/en>. Its optimization
   stage selects per-submesh LODs using a triangle-budget knapsack and a
   rendering-fidelity benefit estimate.

## Mechanism comparison

| Property | CECL multi-mesh method | CCEM-LOD direction |
|---|---|---|
| Per-object response | QEM collapse loss accumulated along a simplification sequence | Measured whole-image PSNR response at candidate face counts, calibrated per asset/material and coverage |
| Scene operation | Merge collapse-loss records, derive scene reduction targets, assign model-specific rates | Select per-object discrete ladder rungs under an additive whole-image MSE target |
| Resource contract | Prescribed scene simplification rate and four LOD tiers | Smallest measured face selection satisfying a target PSNR, with a conservative held-out margin |
| Direct overlap | Generic scene-level multi-mesh allocation and aggregated object curves | Same broad allocation task; different response signal and target contract |

The distinction that remains testable is the **response and guarantee**:
whole-image PSNR is coverage-scaled, per-asset/material calibrated, and used
to meet an explicit image-quality target with a held-out margin. The scene
allocation operation by itself, use of per-object curves, and heterogeneous
budget sharing are established. The current evidence does not establish that
the CCEM response contract is novel, nor that the complete method is
SIGGRAPH-level.

## Decision and next work

- Remove generic scene-level allocation from any novelty statement.
- Keep the CCEM-LOD target-attainment core as an empirically supported
  development result, with its calibration, hardware, metric, and asset limits.
- Do not reopen failed equal-face, global-QEM, or power-law configurations.
- The current new-mechanism search should prioritize geometry-feasible
  exchange construction. It needs an operation that generates exact-savings
  patch alternatives with continuous-surface non-inferiority, then a frozen
  comparison against QEM, meshoptimizer, and the current exchange selector.
  No such operation has yet survived prior-art review; do not label a selector
  or ordinary patch fit as a new candidate.

## Reproduction / source audit

The MDPI article was read in HTML, including its abstract, method sections
3.2-3.3, and multi-mesh allocation section 4.2. The two earlier sources were
checked from their indexed/full text in this pass. These checks are bounded;
they do not establish exhaustive prior art or legal patent status.

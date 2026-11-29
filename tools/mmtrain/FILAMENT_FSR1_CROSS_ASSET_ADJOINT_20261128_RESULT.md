# Cross-asset FSR1 geometry-direction estimator check

Status: **original derivative receipt invalidated by candidate OBJ attribute loss and a base-capture replay discrepancy.** Its statistics do not certify the estimator at the actual rendering input. A later corrected five-arm gate retained attributes, refreshed source/base captures, and passed four arms but failed the Poly Haven QEM control; see the [corrected result](FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_RESULT_20261129.md). No quality gain was measured. See the [attribute-preservation audit](FILAMENT_FSR1_OBJ_ATTRIBUTE_PRESERVATION_AUDIT_20261128.md) and [base replay result](FILAMENT_FSR1_OBJ_ATTRIBUTE_BASE_REPLAY_RESULT_20261128.md).

The frozen midpoint CPU FSR1 estimator predicted actual Filament FSR1 loss changes on the 6,546-face `crystalline_iceplant` ManyMesh cut. This is a second geometry for estimator development, not independent asset confirmation: the asset belongs to the reused 21-model development cohort. The renderer used Vulkan llvmpipe CPU software, so this is not hardware GPU or mobile evidence.

## Frozen checks and results

The test used the 12 frozen 3.3-radius views, with views 0 to 7 as the primary aggregate and views 8 to 11 reported separately. It compared 32 geometry-only-selected, serialized-valid signed directions. Each direction preserved the face list and locked one-face-boundary vertices, moved by no more than 0.001 source radii, and retained the required oriented face-normal ratio. The primary bootstrap resampled directions (2,000 resamples), not correlated frames.

| Gate | Result | Required | Outcome |
| --- | ---: | ---: | --- |
| Base CPU-to-Filament FSR mean RGB RMSE | 0.002058 | <= 0.015 | pass |
| Maximum per-view RGB RMSE | 0.002419 | <= 0.030 | pass |
| Mean per-view Pearson RGB correlation | 0.995647 | >= 0.990 | pass |
| Training-view directional Spearman rho (views 0 to 7) | 0.8054 | >= 0.50 | pass |
| 2,000-resample direction-bootstrap 95% lower bound | 0.5169 | > 0 | pass |
| Training-view direction sign agreement | 96.9% (31/32) | >= 70% | pass |
| View-held-out diagnostic Spearman rho (views 8 to 11) | 0.6686 | diagnostic | not applicable |
| View-held-out diagnostic sign agreement | 75.0% (24/32) | diagnostic | not applicable |

All 131 source, base, and signed-variant captures completed. The capture receipt records the source and candidate meshes, cameras, renderer source and binary, workspace and WSL checkout revisions, Python environment, and all frame hashes. The final decision was `advance_to_frozen_two_asset_optimizer_feasibility_protocol`.

## Interpretation and next gate

The original receipt's statistics are retained as a trace but are not valid
directional-estimator transfer evidence for the source appearance, because the
signed candidates dropped the base mesh's normals, UV records, and material
reference. The corrected five-arm gate now covers this asset and its equal-face
controls using fresh frames. It passes MMLG and meshoptimizer but fails QEM, so
the all-arm optimizer gate stops. It establishes no lower held-out image loss,
quality improvement, hierarchy-level advantage, independent-asset
generalization, mobile performance, or novelty. The reserved 30-model
confirmation pool remains untouched.

No optimizer experiment is permitted under the failed all-arm directional gate. A new method or estimator would need a separate frozen protocol and must pass its complete matched-control feasibility gates before any quality scoring. Independent confirmation remains unavailable until a development candidate passes.

Prior work already includes differentiable mesh simplification and image-driven optimization; this estimator check makes no novelty claim. See the bounded [research direction](../../SIGGRAPH_2027_DIRECTION.md) and [research status](../../MANYMESH.md).

## Reproduction artifacts

- [Frozen protocol](FILAMENT_FSR1_CROSS_ASSET_ADJOINT_20261128_PROTOCOL.md)
- [Execution amendment](FILAMENT_FSR1_CROSS_ASSET_ADJOINT_EXECUTION_AMENDMENT_20261128.md)
- [Geometry preflight](preflight_fsr1_cross_asset_adjoint.py)
- [Direction freezer](freeze_fsr1_cross_asset_directions.py)
- [Capture and scoring runner](run_fsr1_cross_asset_adjoint.py)
- [Machine receipt](filament_fsr1_cross_asset_adjoint_20261128.json)
- Raw frames and per-capture receipts are retained under the ignored local `out/fsr1-cross-asset-adjoint-20261128/render_v1/` directory.

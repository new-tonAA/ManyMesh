# Filament FSR1 multi-cut secant optimizer: gate result

Status: **stopped before held-out quality scoring**.

## Decision

The midpoint FSR1 derivative gate passed on all three shared DAG cuts, all
three exact-face controls, and the pooled DAG score. The fixed graph-preconditioned
update found a legal shared MMLG step at multiplier 1/4 and a legal QEM control
step at 1/8. It did not find a legal training-loss-decreasing step for either
meshoptimizer control. The frozen protocol requires stopping in that case, so
no held-out image metrics were computed.

## Training line search

| Entity | Baseline MSE | Result |
|---|---:|---|
| Shared MMLG, pooled 3 cuts | 0.004769416 | 1/4 step accepted at 0.00476411123 |
| meshoptimizer, 2,286 faces | 0.00469016415 | Legal 1/4 and 1/8 steps did not lower loss |
| meshoptimizer, 5,290 faces | 0.00453297421 | All four steps violated the normal-ratio floor |
| QEM, 7,934 faces | 0.00479319788 | 1/8 step accepted at 0.00475198256 |

The 1 and 1/2 multipliers violated the normal-ratio floor on the shared DAG
and the controls. The 1/4 shared step passed structural checks. Meshoptimizer
at 2,286 faces was structurally legal at 1/4 and 1/8, but neither step improved
its training loss. The 5,290-face meshoptimizer control failed the normal gate
at every multiplier. QEM was legal and improved training loss only at 1/8.
An independent audit confirmed all four accepted candidate meshes preserve
their face lists and boundaries; all 1,697 union-locked shared vertices have
exactly zero displacement.

## Directional derivative gate

All gates passed before the update was proposed. Primal CPU FSR1 parity had mean
RMSE 0.00391991, maximum RMSE
0.005319, and mean RGB correlation
0.99911. The renderer was Vulkan under
WSL2 on this workstation; this is not hardware GPU or mobile evidence.

| Group | Spearman ρ | Bootstrap 95% lower | Sign agreement |
|---|---:|---:|---:|
| mmlg_0.25 | 0.723 | 0.371 | 87.5% |
| mmlg_0.50 | 0.946 | 0.797 | 96.9% |
| mmlg_0.75 | 0.960 | 0.901 | 96.9% |
| control_0_2286 | 0.767 | 0.438 | 87.5% |
| control_1_5290 | 0.978 | 0.935 | 100.0% |
| control_2_7934 | 0.919 | 0.775 | 87.5% |
| mmlg_pooled | 0.812 | 0.606 | 90.6% |

## Reproduction artifacts

- Frozen protocol: [protocol](FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_PROTOCOL.md)
- Geometry preflight: [receipt](filament_fsr1_multicut_secant_optimizer_20261128_PREFLIGHT_FROZEN_V3.json)
- Directional probes and gate: [receipt](filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json)
- Training line search: [partial receipt](../../out/fsr1-multicut-secant-optimizer-20261128-image-probes/optimizer-v4/line_search.partial.json)
- Accepted candidate topology audit: [receipt](filament_fsr1_multicut_secant_optimizer_20261128_CANDIDATE_AUDIT_FINAL.json)
- Final machine-readable result: [receipt](filament_fsr1_multicut_secant_optimizer_20261128_RESULT.json)

No candidate held-out image was scored or inspected. The pooled training decrease
does not establish generalization or a quality improvement. This closes only
the frozen one-step shared-DAG secant configuration.

## Geometry-eligibility correction

A later audit recomputed normal ratios from all saved OBJ coordinates and found
45 of 384 signed perturbations below the required `0.20` floor after
serialization (minimum `0.19984176`). The derivative gates above were computed
on all 32 directions per group, so they no longer certify a geometry-qualified
sample set. Treat this optimizer trace as exploratory; no held-out images were
scored. See the [serialized-geometry audit result](FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_RESULT.md),
[protocol](FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_PROTOCOL.md), and
[receipt](../../out/fsr1-serialized-geometry-audit-20261128/result.json).

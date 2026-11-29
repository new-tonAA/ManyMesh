# FSR1 perturbation serialized-geometry audit

Completed 2026-11-28. **The frozen multi-cut derivative screen's 32-direction
geometry-eligibility claim does not survive serialization.** This is a
geometry-integrity correction; no rendered images were opened and no quality
metrics were computed.

## Findings

The audit checked all 384 signed candidate OBJ files against their pinned
hashes, frozen face lists, locked coordinates, normal-ratio floor, and
displacement cap. The OBJ hashes, face lists, locked coordinates, and
displacement limits passed. However, 45 of 384 signed meshes (11.7%) fell below
the required `0.20` oriented-normal ratio after nine-significant-digit OBJ
serialization. The minimum recomputed ratio was `0.19984176`; the corresponding
pre-serialization receipt was `0.20000000` to the displayed precision.

| Arm | Eligible `+/−` direction pairs | Invalid direction-pair indices |
|---|---:|---|
| MMLG 2,286 faces | 32/32 | none |
| MMLG 5,290 faces | 32/32 | none |
| MMLG 7,934 faces | 23/32 | 4, 7, 10, 19, 20, 22, 27, 29, 31 |
| meshoptimizer 2,286 faces | 26/32 | 3, 12, 18, 19, 20, 21 |
| meshoptimizer 5,290 faces | 16/32 | 0, 1, 4, 6, 9, 10, 15, 18, 21, 22, 23, 24, 25, 26, 30, 31 |
| QEM 7,934 faces | 18/32 | 1, 3, 5, 6, 7, 8, 9, 15, 17, 18, 20, 23, 24, 30 |

The shared MMLG intersection contains 23 valid pairs. The smallest matched
budget across the three shared cuts and all three controls is therefore 16
pairs, limited by the 5,290-face meshoptimizer control.

## Consequences

The original multi-cut derivative receipt reports derivative correlations on
32 directions per group, but its geometry preflight evaluated normal ratios
before OBJ serialization. Those derivative gates are no longer valid as proof
that all sampled perturbations satisfy the frozen geometry constraints. Treat
the old correlations as exploratory only. The one-step secant optimizer and
the geometry-safe step-size diagnostic used directions derived from that
receipt; neither produced held-out quality scores, and neither should be cited
as a geometry-qualified comparative result.

This does not invalidate the separate boundary-locked single-cut derivative
study, whose protocol performs its eligibility bisection on serialized OBJ
coordinates. It also does not provide evidence for or against a quality win.
The next direct-search screen can use the first 16 serialized-geometry-valid
pairs per arm, with one shared valid direction/sign across MMLG cuts, but still
requires a frozen, equal-budget protocol and an all-controls training gate.

## Reproduction and limits

- [Geometry-only audit protocol](FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_PROTOCOL.md)
- [Audit runner](audit_fsr1_serialized_geometry.py)
- [Raw machine-readable receipt](../../out/fsr1-serialized-geometry-audit-20261128/result.json)
- [Original multi-cut derivative receipt](filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json)
- [Original multi-cut protocol](FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_PROTOCOL.md)

The audit is one reused Thingi10K asset and checks geometry only. It does not
recompute derivative correlations, open training or held-out images, measure
rendering cost, or support any hardware, mobile, generalization, or novelty
claim.

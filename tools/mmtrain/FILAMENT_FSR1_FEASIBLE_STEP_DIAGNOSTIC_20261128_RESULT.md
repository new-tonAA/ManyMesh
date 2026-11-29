# Filament FSR1 geometry-feasible step diagnostic

Completed 2026-11-28. **The scale range explained part, but not all, of the
frozen optimizer's control failure.** This is a training-only diagnostic. It
does not authorize held-out scoring and is not a quality or contribution
result.

## Frozen test

The previous secant directions and graph preconditioner were kept unchanged.
For each arm, a geometry-only scan over 1,024 points and 50-step bisection
found the first normal-ratio boundary at or above 0.20. The serialized maximum
and its fixed half and quarter scales were captured through the same Vulkan
software-rendered input path. The objective was CPU FSR1 MSE on training views
0–7 against the original-source 4x-MSAA targets. The runner did not read or
score held-out views 8–11.

## Results

| Arm | Largest geometry-safe scalar | Baseline training MSE | Best tested MSE | Training descent? |
|---|---:|---:|---:|---|
| Shared MMLG, pooled 3 cuts | 0.369237 | 0.004769416 | 0.004762456 | Yes |
| meshoptimizer, 2,286 faces | 0.374401 | 0.004690164 | 0.004695892 | **No** |
| meshoptimizer, 5,290 faces | 0.106954 | 0.004532974 | 0.004507584 | Yes |
| QEM, 7,934 faces | 0.125957 | 0.004793198 | 0.004750825 | Yes |

At the largest safe MMLG scale, each cut's training loss decreased: 0.25 cut
`0.004781681 → 0.004780126`, 0.50 cut `0.004749060 → 0.004733684`, and 0.75
cut `0.004777507 → 0.004773557`. At its quarter-safe scale, the 0.25 cut
slightly regressed, so the per-cut audit was retained rather than relying only
on the pooled mean.

The prior fixed search used multipliers down to 0.125. That was too coarse for
the 5,290-face control: its largest geometry-safe scalar is about 0.107, and
all three tested scales below that boundary reduced training loss. The 2,286-
face meshoptimizer control did not improve at any of its three geometry-safe
scales, including the smallest one. Therefore the training-data result still
fails the frozen all-controls feasibility condition. **Do not score held-out
views or the confirmation pool.**

## Interpretation and limits

This result separates a step-size-range problem from a direction/objective
problem: finer geometry-limited scaling recovers descent for MMLG, the 5,290-
face meshoptimizer cut, and the QEM control, but not the 2,286-face
meshoptimizer control. It does not show that the MMLG update improves unseen
views or beats a control. The MMLG pooled training decrease is about 0.15%; the
best QEM training decrease is about 0.88%. All data come from the same reused
Thingi10K training asset and views. The renderer is Vulkan llvmpipe; there is
no hardware-GPU or phone result.

## Reproduction and provenance

- [Frozen protocol](FILAMENT_FSR1_FEASIBLE_STEP_DIAGNOSTIC_20261128_PROTOCOL.md)
- [Runner](diagnose_fsr1_feasible_step.py)
- [Raw machine-readable receipt and captures](../../out/fsr1-feasible-step-diagnostic-20261128/result.json)
- Closed source optimizer protocol:
  [multi-cut secant protocol](FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_PROTOCOL.md)
- Closed source derivative receipt:
  [derivative data](filament_fsr1_multicut_secant_optimizer_20261128_DERIVATIVES.json)

The exact `mm_bench` SHA-256 was
`955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31`.
The source mesh SHA-256 was
`b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c`.
The result receipt records the protocol, runner, geometry archive, camera,
preflight, and derivative-receipt hashes. Runtime was 317.4 seconds, including
candidate captures. No Windows-built test executable, CUDA, or Android device
was used.

The independent [audit runner](audit_fsr1_feasible_step_diagnostic.py) passed:
it matched all candidate OBJ hashes and camera parameter rows, rechecked the
locked-vertex, face-list, normal, and displacement constraints, and recomputed
all 144 training losses within `1e-10` of the result receipt. It opened only
training views. The [audit receipt](../../out/fsr1-feasible-step-diagnostic-20261128/audit.json)
records `audit_pass`, `all_mmlg_cuts_have_training_descent: true`, and
`all_exact_face_controls_have_training_descent: false`.

**Subsequent geometry-eligibility correction:** this diagnostic reused the
multi-cut secant proposal computed from a derivative pool that included
serialized perturbations below the frozen normal floor. Its training losses
remain recorded, but the optimizer direction is not supported by a fully
geometry-qualified derivative set. Do not treat this diagnostic as valid
comparative optimizer evidence; see the
[serialized-geometry audit](FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_RESULT.md).

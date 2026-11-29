# Filament FSR1 operator derivative screen

Status: **derivative gate failed; no geometry optimizer was scored.**

## Result

The 32 eligible geometry directions were applied symmetrically to the frozen
50%-face `crystalline_iceplant` mesh. For each sign and direction, the local
Vulkan Filament path produced 320x180 postprocessed inputs and 640x360 FSR
outputs across 12 fixed views. The CPU PyTorch FSR image gradient was chained
with the measured centered difference of the renderer inputs, then compared
with the centered finite difference of actual Filament FSR losses against the
paired full-source 4x-MSAA reference.

| Gate | Result | Required | Outcome |
| --- | ---: | ---: | --- |
| CPU FSR mean RGB RMSE at base | 0.002048 | <= 0.015 | pass |
| CPU FSR maximum view RMSE | 0.002419 | <= 0.030 | pass |
| CPU FSR mean Pearson correlation | 0.995703 | >= 0.990 | pass |
| Direction-averaged Spearman rho | 0.0594 | >= 0.50 | fail |
| 95% direction-bootstrap lower bound | -0.3556 | > 0 | fail |
| Direction sign agreement | 46.9% (15/32) | >= 70% | fail |

All 1,536 positive/negative input and FSR PNGs exist, their SHA-256 hashes
were recorded, and every capture's 12 camera poses match the frozen pose list.
See the [machine-readable score](filament_fsr1_geometry_direction_gradient_20261128_v2_corrected.json),
[image hash and camera audit](filament_fsr1_geometry_direction_gradient_20261128_v2_corrected_IMAGES.json),
and [raw capture directory](../../out/filament-fsr1-geometry-direction-gradient-20261128-v2-corrected/).
The current benchmark binary's unperturbed output was also rechecked: its CPU
FSR replay still passes the frozen primal thresholds. The WSL checkout commit
diff remains unavailable because of a local Git proxy fetch failure; relevant
renderer source files match bytewise. See the
[build provenance audit](FILAMENT_FSR1_BUILD_PROVENANCE_20261128.md).
An earlier partial run was interrupted after six directions when its chain-rule
sum mistakenly used a pixel mean. Its captures remain under the separate
`v2/` directory with an invalid-run marker and were excluded from scoring.

This closes the tested CPU-autograd-to-Filament-FSR derivative path. The good
primal match is insufficient: its image gradient did not predict the actual
renderer finite differences. The result does not establish that every
FSR-aware geometry optimizer fails, because this screen uses one asset,
8-bit standalone input captures, Vulkan llvmpipe, and renderer-measured input
finite differences rather than a differentiable rasterizer. It does mean the
current FSR-aware optimizer pilot is ineligible for candidate-quality scoring.

## Same-operator diagnosis

Using the captured base and positive/negative input images, CPU autograd was
also compared with finite differences of the same CPU FSR implementation. Over
five finite-difference scales (1.0 to 0.0001), direction-level Spearman rho
ranged from 0.389 to 0.440, sign agreement from 65.6% to 71.9%, and median
absolute derivative difference stayed near `7.4e-6`. Agreement did not improve
consistently as the step shrank. This is a diagnostic, not a pass/fail gate.
The current autograd gradient is therefore not a reliable finite-step
predictor even before comparison with Filament. EASU's piecewise edge
classification and gather neighborhood may contribute, but this is not a
proven sole cause. See the [same-operator directional comparison](filament_fsr1_cpu_autograd_directional_fd_20261128.json),
[step-size sweep](filament_fsr1_cpu_autograd_local_step_sweep_20261128.json),
and [diagnostic script](audit_fsr1_cpu_autograd_local_step_sweep.py).

The first 32-direction attempt had stopped earlier at geometry eligibility;
that pre-score failure is kept separately in
[`geometry preflight`](FILAMENT_FSR1_GEOMETRY_DIRECTION_PREFLIGHT_20261128.md).
The corrected execution follows the frozen [v2 protocol](FILAMENT_FSR1_GEOMETRY_DIRECTION_GRADIENT_20261128_V2_PROTOCOL.md).

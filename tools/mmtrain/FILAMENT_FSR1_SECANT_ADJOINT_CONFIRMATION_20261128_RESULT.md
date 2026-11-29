# Filament FSR1 midpoint secant-adjoint confirmation

Status: **directional-estimator gate passed; no geometry optimizer or quality result.**

The preregistered run used 64 candidate directions from NumPy seed `20261130`
and selected the first 32 geometry-eligible directions without rendering or
loss inspection. It reused the frozen `crystalline_iceplant` geometry and 12
camera poses. For each direction, the midpoint of the positive/negative
320x180 postprocess-only inputs was used to sample the CPU FSR1 loss gradient.
That gradient was projected onto the captured input secant and compared with
the centered derivative of actual Filament 640x360 FSR1 output loss against the
paired full-source 4x-MSAA reference.

| Gate | Result | Required | Outcome |
| --- | ---: | ---: | --- |
| CPU FSR mean RGB RMSE at base | 0.002048 | <= 0.015 | pass |
| CPU FSR maximum view RMSE | 0.002419 | <= 0.030 | pass |
| CPU FSR mean Pearson correlation | 0.995703 | >= 0.990 | pass |
| Midpoint directional Spearman rho | 0.7878 | >= 0.50 | pass |
| 2,000-resample direction-bootstrap 95% lower bound | 0.5482 | > 0 | pass |
| Direction sign agreement | 78.1% (25/32) | >= 70% | pass |

The selection protocol, seed, and thresholds were frozen before this run.
All 1,536 positive/negative input and output PNGs were SHA-256 audited, and all
captured camera manifests matched the frozen poses. The audit found no missing
frames or camera mismatches. The score receipt records source revision
`825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`, the Filament binary SHA-256, the
protocol and runner hashes, and the selected direction hash.

This advances only to a separately frozen development-optimizer study. It is
one reused asset and camera ring, with Vulkan llvmpipe software rendering and
8-bit standalone input captures. Geometry-to-image derivatives are still
sampled along finite perturbation directions; there is no differentiable
rasterizer here. No mesh was optimized, no PSNR/SSIM/FLIP quality comparison
was made, and no mobile or hardware performance was measured. A pass therefore
does not establish an image-quality gain or a SIGGRAPH contribution.

See the [frozen protocol](FILAMENT_FSR1_SECANT_ADJOINT_CONFIRMATION_20261128_PROTOCOL.md),
[machine-readable result](filament_fsr1_secant_adjoint_confirmation_20261128.json),
[1,536-image and camera audit](filament_fsr1_secant_adjoint_confirmation_20261128_IMAGES.json),
[runner](probe_filament_fsr1_secant_adjoint_confirmation.py), and
[audit script](audit_filament_fsr1_secant_adjoint_confirmation.py). Raw captures
are under `../../out/filament-fsr1-sec-adjoint-confirm-20261128/`.

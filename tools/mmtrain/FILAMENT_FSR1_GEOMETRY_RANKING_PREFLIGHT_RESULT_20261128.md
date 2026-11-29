# Filament FSR1 geometry-ranking preflight result: 320x180

The corrected frozen capture completed on all 21 reused development assets
(16 source groups), at two distances and 12 views per distance. It used the
full source mesh with 4x MSAA as the reference, and exact-face ManyMesh, QEM,
and meshoptimizer candidates with either full-resolution 4x MSAA or half-
resolution 4x MSAA followed by Filament FSR1 EASU+RCAS.

| Paired delta: ManyMesh minus control | FSR1 PSNR | PSNR interaction | FSR1 LDR-FLIP | FLIP interaction |
| --- | ---: | ---: | ---: | ---: |
| vs QEM | +0.0215 dB [+0.0023, +0.0446] | +3.915 dB [+2.917, +4.875] | -0.000128 [-0.000166, -0.000095] | -0.000478 [-0.000616, -0.000335] |
| vs meshoptimizer | +0.0126 dB [-0.0032, +0.0305] | +6.644 dB [+5.433, +7.878] | -0.000106 [-0.000139, -0.000073] | -0.000636 [-0.000770, -0.000501] |

Intervals are 95% bootstrap intervals over the 16 source groups. The
preregistered interaction screen passed against both controls and triggered
the 640x360 follow-up. This preflight is not independent confirmation or a
method-quality win.

Two earlier captures are explicitly invalid and excluded from all scores: the
partial attempt stopped on an incorrect camera-hash assertion, and the first
complete attempt applied AA/upscaling only to the DAG rendering path. The
corrected harness applies options to both ordinary-mesh and DAG paths and
rejects identical FSR/full-resolution images before scoring. Details and
receipts are in the [frozen protocol and capture history](FILAMENT_FSR1_GEOMETRY_RANKING_PREFLIGHT_20261128.md).

The valid capture and follow-up both ran on Vulkan llvmpipe software
rendering. No GPU timing, mobile performance, equal-time comparison, or human
perceptual preference was measured. See the
[valid preflight receipt](filament_fsr1_quality_verified_20261128.json),
[invalid complete-capture receipt](filament_fsr1_quality_complete_20261128.json),
and [640x360 result](FILAMENT_FSR1_GEOMETRY_RANKING_640X360_RESULT_20261128.md).

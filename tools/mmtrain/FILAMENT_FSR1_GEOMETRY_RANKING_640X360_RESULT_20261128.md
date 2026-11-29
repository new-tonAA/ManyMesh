# Filament FSR1 geometry-ranking follow-up: 640x360

Status: **preregistered interaction screen passed; method gate not tested.**
This is image-quality evidence on reused development data. It is not a
geometry-method win, a performance result, or independent confirmation.

## Result

The capture covers 21 Poly Haven assets in 16 source groups, two distances,
12 views per distance, and exact 50% face-retention controls. The reference is
each asset's full source mesh rendered at 640x360 with 4x MSAA. Candidate arms
use ManyMesh, border-preserving QEM, or meshoptimizer geometry at matched face
counts, rendered either at full resolution with 4x MSAA or at 320x180 with 4x
MSAA followed by Filament FSR1 EASU+RCAS. All arms are compared to the same
full-source reference using PSNR, SSIM, LDR-FLIP, and silhouette XOR. The
machine receipt retains per-asset, per-distance, and per-view scores.

| Paired delta: ManyMesh minus control | Full-resolution MSAA | Half-resolution FSR1 | Operator interaction |
| --- | ---: | ---: | ---: |
| PSNR vs QEM (dB) | -4.012 [-4.991, -2.999] | +0.002 [-0.013, +0.016] | +4.014 [+2.998, +4.998] |
| LDR-FLIP vs QEM | +0.000301 [+0.000131, +0.000457] | -0.000103 [-0.000139, -0.000072] | -0.000404 [-0.000555, -0.000249] |
| PSNR vs meshoptimizer (dB) | -6.872 [-8.160, -5.614] | -0.004 [-0.020, +0.009] | +6.868 [+5.602, +8.163] |
| LDR-FLIP vs meshoptimizer | +0.000559 [+0.000413, +0.000707] | -0.000090 [-0.000116, -0.000065] | -0.000649 [-0.000795, -0.000501] |

Brackets are 95% percentile bootstrap intervals over the 16 source groups.
Positive PSNR is better; negative FLIP is better. The interaction is
`(ManyMesh_FSR - control_FSR) - (ManyMesh_MSAA - control_MSAA)`. Both controls
meet the frozen FSR non-regression margins, and both PSNR interaction intervals
exceed the preregistered 0.25 dB magnitude threshold without crossing zero.
Thus the operator changes the relative geometry ranking on this cohort. Under
FSR, ManyMesh is near-tied with the controls on PSNR and has lower FLIP, but
SSIM is slightly lower against both and silhouette XOR is mixed. This does not
establish an overall image-quality advantage.

## Limits and decision

The 320x180 preflight also passed the interaction screen; see the
[preflight protocol and capture history](FILAMENT_FSR1_GEOMETRY_RANKING_PREFLIGHT_20261128.md)
and [preflight receipt](filament_fsr1_quality_verified_20261128.json). The
640x360 follow-up meets its frozen continuation gate, so one FSR-aware
hierarchy-optimization pilot may now be frozen on development data. Keep
cluster boundaries locked, use exact-face QEM and meshoptimizer controls,
validate topology and shared-boundary identity, and hold out whole view-sphere
regions. Do not score the reserved confirmation pool until the method,
parameters, renderer, and costs are frozen and the development gate passes.

Both captures used Vulkan llvmpipe software rendering in D-drive WSL. They
support image-quality analysis only: no GPU timing, phone performance,
equal-frame-time, user preference, temporal behavior, or SIGGRAPH contribution
was measured. The 21 models were already used during development. Existing
negative image-fit configurations remain closed; this result only motivates a
distinct experiment against a different final reconstruction operator.

## Reproduction artifacts

- [Frozen 640x360 protocol](FILAMENT_FSR1_GEOMETRY_RANKING_640X360_FOLLOWUP_PROTOCOL_20261128.md)
- [Machine-readable receipt](filament_fsr1_quality_640x360_20261128.json)
- Raw captures: `out/filament-fsr1-quality-640x360-20261128/`
- Runner: `run_filament_fsr1_quality_screen_640x360.py`

The receipt pins the asset manifest, runner, benchmark binary, geometry exports,
camera manifests, image hashes, commands, software/device strings, raw metric
rows, and grouped bootstrap summaries. The capture records benchmark SHA-256
`f626613141371b6059b27abe2730d4013bee0d2114d50a28151d2a464acfc9fb`. That
exact executable is no longer present in the WSL build outputs; the current
rebuilt release executable is `618fc2d11180b3faef5673c2e941f2a26a94d23bbb20a94e7215f8eb51812c44`.
The checked source copy has SHA-256
`d9f1169eab6f4bf1bd801b1c91a4aa709f2d203c741543fd6c7e1f91f91a9dc3` in both
the Windows workspace and WSL, but the receipt does not contain a source-file
hash. The raw capture and receipt remain auditable, but exact-binary replay and
capture-binary-to-source identity are not verified; a new capture with the
source hash recorded is required for strict executable-level reproduction.

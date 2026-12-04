# Fixed-topology projective fitting: cross-asset hardware screen

Date: 2026-12-04

This is the third development-asset check of the fixed-topology projective-RGB
fitter. It uses the same CPU runner, meshoptimizer initializers, three-view
Iris Xe/D3D12 harness, and fixed displacement/normal constraints as the
[armchair/cabinet screen](FIXED_LOD_PROJECTIVE_FIT_HARDWARE_SCREEN_20261204.md).

## Result

| bronze cut | faces | CPU PSNR delta | CPU FLIP delta | hardware PSNR delta | hardware SSIM delta | hardware FLIP delta |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| meshoptimizer → fit | 716 | +1.472 dB | -0.000263 | -0.403 dB | -0.000201 | +0.000162 |
| meshoptimizer → fit | 744 | +1.646 dB | -0.000267 | -1.394 dB | -0.000348 | +0.000343 |

The CPU projective proxy improved its own held-out score, but the real
hardware raster result moved in the opposite direction at both budgets. At
744 faces the fitted pass had a lower p50 timestamp (0.039505 ms versus
0.045781 ms), but it failed every declared image-quality direction and the
measurement is an offscreen mesh-pass timing, not a complete-frame result.
It cannot be counted as a performance win.

## Decision

Close this fixed-topology fitting configuration across the three development
assets now tested. The CPU objective is not a reliable proxy for the target
hardware image metrics under the current renderer/material/normals path. Do
not retune its weights, move it to the confirmation pool, or call it a
quality-preserving performance method. Reopening would require a newly frozen
hardware-matched objective, stronger baselines, topology/normal audits, and a
held-out asset gate; it is not part of the single active cost-aware selector
branch.

## Limits and receipts

These are reused development assets, three fixed views, and an Iris Xe
offscreen harness. There is no phone, complete-frame timing, power result,
MSAA/upscaler objective, or held-out confirmation evidence. CPU receipts are
`fixed_lod_fit_0.35.json` and `fixed_lod_fit_0.45.json`; the hardware receipt is
`out/bronze-ray-quality-frontier-20261210/fitted_hardware.json`.

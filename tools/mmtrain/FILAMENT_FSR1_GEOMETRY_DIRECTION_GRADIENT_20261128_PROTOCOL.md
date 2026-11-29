# Filament FSR1 geometry-direction derivative screen

Status: **frozen before perturbed-render scoring.** This tests the derivative
of the FSR1 image operator along real rendered geometry perturbations. It does
not test a differentiable geometry optimizer.

## Frozen question and inputs

Does autograd through the CPU transcription of Filament mobile EASU+RCAS
predict how the actual Filament FSR image loss changes when the same mesh is
perturbed and rendered by the local Vulkan path?

- Reuse the 50%-face `crystalline_iceplant` `manymesh.obj` export and the
  paired full-source 4x-MSAA references, FSR outputs, and 12 azimuth cameras
  from the 2026-11-28 640x360 replay. The OBJ SHA-256 is
  `7789583b17436746330cc2b0e639250a464567530afe8f1a35ab4d4e3affb07f`;
  the full-source OBJ SHA-256 is
  `c9dbd3d248ae5a4f0b62c056f05f4cccfc0c792f344f1f00cb8b9a0d2efdcd49`.
- Reuse the paired 320x180, 4x-MSAA `--postprocess-only` ManyMesh inputs for
  the base geometry. These are 8-bit PNG captures from the standalone input
  viewport; this limitation is inherited from the forward preflight.
- Generate 32 Rademacher directions on unique, exactly coincident OBJ
  positions, using NumPy seed `20261129`. Apply the same vector to duplicated
  OBJ vertices so UV/normal seams do not split geometrically. Normalize each
  direction to maximum per-position length 1.
- For each direction, use 40-step bisection to choose the largest symmetric
  world-space epsilon at most `0.001 * source bounding-sphere radius` that
  keeps every oriented face-normal ratio at least 0.20 for both signs. Require
  epsilon >= `0.0001 * radius`; otherwise stop before rendering.
- Render plus/minus OBJ variants at the same 12 cameras, no shadows, 4x MSAA.
  Capture 320x180 LDR inputs with `--postprocess-only` and 640x360 actual FSR
  outputs with `--fsr-upscale`. Compare the camera pose rows against the frozen
  manifests. Do not tune epsilon or discard directions after viewing scores.

## Objective, prediction, and gate

For each view, define loss as mean squared decoded-sRGB RGB error between the
candidate 640x360 FSR image and the paired full-source 640x360 4x-MSAA image.
At the unperturbed input, differentiate this scalar through CPU PyTorch FSR1.
Predict each geometry-direction derivative by taking the dot product of that
image gradient with the centered finite difference of the actual Filament
320x180 input images. The measured derivative is the centered finite
difference of the actual Filament FSR losses for the paired plus/minus OBJ
renders. Average derivatives over the 12 fixed views before comparing the 32
directions.

Require the base CPU FSR outputs to pass the already frozen primal thresholds
(mean RMSE <= 0.015, maximum view RMSE <= 0.03, mean Pearson >= 0.99). Then
require across the 32 direction-averaged derivatives: Spearman rho >= 0.50,
sign agreement >= 70%, and a 2,000-resample direction bootstrap 95% lower
bound for rho above zero. Preserve all per-view and per-direction values,
images, commands, and hashes. Any primal, capture, or eligibility failure
stops derivative scoring.

A pass qualifies only the FSR operator's contribution to a renderer-observed
geometry perturbation. It does not validate the CPU rasterizer's geometry
gradient, establish a quality gain, or authorize confirmation scoring. The
single asset, reused cameras, software Vulkan renderer, 8-bit input capture,
and direction bootstrap do not support asset-generalization or mobile claims.

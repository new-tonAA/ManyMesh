# Filament FSR1 geometry-direction derivative screen, v2

Status: **frozen before perturbed-render scoring.** V2 changes only how
geometry-ineligible directions are handled after the first frozen set failed
before rendering. The previous failure is reported in
`FILAMENT_FSR1_GEOMETRY_DIRECTION_PREFLIGHT_20261128.md`.

Reuse the v1 frozen asset, cameras, renderer, LDR MSE objective, image-gradient
chain rule, primal thresholds, and derivative thresholds. Generate 64
Rademacher candidate directions with NumPy seed `20261129` over the exactly
welded OBJ positions. Run the same 40-step epsilon bisection, `0.001 * radius`
cap, `0.0001 * radius` minimum, and 0.20 minimum oriented face-normal ratio.
Select the first 32 eligible directions in generator order, based only on this
geometry preflight. Preserve all 64 directions and eligibility records. If
fewer than 32 are eligible, stop without rendering. Do not inspect rendered
images or losses during selection.

For each selected direction, render its positive and negative OBJ variants at
the frozen 12 views, capturing 320x180 `--postprocess-only` inputs and actual
640x360 `--fsr-upscale` outputs. The CPU FSR output must first pass mean RMSE
<= 0.015, maximum view RMSE <= 0.03, and mean Pearson >= 0.99 against the
paired actual baseline. Predict each output-loss directional derivative by
chaining the CPU PyTorch FSR image gradient with the actual renderer's centered
input-image finite difference. Compare with the centered finite difference of
actual Filament FSR losses against the paired full-source 4x-MSAA references.

The unchanged derivative gate over 32 selected directions, averaged over 12
views, is Spearman rho >= 0.50, sign agreement >= 70%, and a 2,000-resample
direction bootstrap 95% lower bound for rho above zero. Keep every per-view
and per-direction score, hash, and image. This validates the FSR operator
derivative chained with measured renderer input changes only; it does not test
a differentiable rasterizer or geometry optimizer. Software renderer, one
reused asset, and 8-bit input captures remain explicit limits.

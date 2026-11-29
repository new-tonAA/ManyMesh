# Filament FSR1 mobile CPU forward preflight

Status: **frozen feasibility check; no geometry fitting or quality ranking.**

## Question

Can a CPU PyTorch implementation of the exact Filament `QualityLevel::HIGH`
path (mobile EASU plus RCAS) reproduce its final image from the corresponding
320x180 4x-MSAA input closely enough to justify the later gradient-fidelity
study? This tests the operator implementation only; it does not test geometry
gradients, optimization, generalization, or contribution novelty.

## Frozen inputs and comparison

- Use the already reused `crystalline_iceplant` ManyMesh 50%-face export,
  source-bound distance 3.3, original initial eye/target, and all 12 camera
  directions from the 640x360 FSR replay receipt.
- Capture the same geometry at 320x180 with 4x MSAA and no upscaling. The
  captured camera indices, eye/target/up values, and field of view must match
  the paired 640x360 FSR manifest exactly. The final width/height fields are
  expected to differ because the render resolutions differ. Enable
  `mm_bench --postprocess-only` so the input includes Filament's LDR
  post-processing while leaving TAA and dynamic-resolution upscaling disabled.
- Use the paired 640x360 FSR screenshots as targets. Implement Filament's
  `fsr_easu_mobile.mat` / `ffx_fsr1_mobile.fs` path, followed by the opaque RCAS
  path and the existing 0.9 dynamic-resolution sharpness setting. Do not use
  the full-quality non-mobile EASU shader or tune per-image constants.
- Convert decoded RGB PNG samples to `[0,1]` sRGB values. Compare all 12 full
  frames with normalized RGB RMSE, Pearson correlation, PSNR, and SSIM. Preserve
  every per-frame row and input/output hash.

## Feasibility gate

Advance to a separately frozen gradient-fidelity experiment only if, over all
12 paired frames, mean normalized RGB RMSE is at most 0.015 and mean Pearson
correlation is at least 0.99, with no frame RMSE above 0.03. Otherwise close
this CPU port for the tested Filament path. Passing is only a primal operator
feasibility result. Autograd-versus-finite-difference checks on the CPU port do
not count as gradients of Filament's actual geometry-to-image pipeline.

## Reproduction scope

Run on the existing D-drive WSL2 environment with its CPU PyTorch environment
and current `mm_bench` binary. Record benchmark, relevant shader, runner, input,
output, and source revision hashes. This is one asset and a reused development
view set, Vulkan llvmpipe only; no hardware, mobile, complete-frame cost, or
held-out evidence is produced.

## Invalid exploratory attempt

The first 12-view CPU run used a 320x180 capture without
`--postprocess-only`. Source inspection showed that this disabled Filament
post-processing, so those pixels were not the LDR input consumed by FSR. Its
raw metrics and images are retained under
`out/fsr1-mobile-forward-preflight-20261128/` with machine receipt status
`ineligible_input_pipeline`; they are not scored against the gate. The
corrected capture uses a separate directory and retains the original thresholds.

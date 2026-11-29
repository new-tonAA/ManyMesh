# Filament mobile FSR1 CPU forward replay

Status: **forward-operator feasibility passed; geometry gradients remain unverified.**

The frozen 12-view `crystalline_iceplant` replay compared a CPU PyTorch
transcription of Filament `DynamicResolutionOptions::HIGH` (mobile EASU plus
RCAS at sharpness 0.9) against the local Vulkan FSR output at 640x360. Inputs
were captured at 320x180 with 4x MSAA and `mm_bench --postprocess-only`, so
Filament LDR post-processing was enabled while TAA and upscaling were off.
Camera pose rows matched all 12 paired views.

| Metric | Result | Frozen threshold | Outcome |
| --- | ---: | ---: | --- |
| Mean normalized RGB RMSE | 0.002195 | <= 0.015 | pass |
| Maximum per-view RMSE | 0.002590 | <= 0.030 | pass |
| Mean RGB Pearson correlation | 0.995009 | >= 0.990 | pass |
| Mean PSNR | 53.24 dB | diagnostic | — |
| Mean SSIM | 0.995082 | diagnostic | — |

The result qualifies this CPU transcription for a separately frozen derivative
study. It does **not** validate gradients through geometry, predict held-out
quality, show an optimization gain, or provide hardware-GPU/mobile timing.
The benchmark ran on Vulkan llvmpipe. The captured input PNGs quantize the
internal render target to 8 bits; the exact pre-FSR GPU texture was not
exported. The 320x180 input used a standalone 1.0x viewport with the same
camera poses, rather than the actual dynamic-resolution render target.

The first attempt omitted `--postprocess-only` and is retained as
`ineligible_input_pipeline`; it is not scored. Thresholds were not changed.

Reproduction artifacts:

- [Frozen protocol](FILAMENT_FSR1_MOBILE_CPU_FORWARD_PREFLIGHT_20261128_PROTOCOL.md)
- [Machine-readable score and per-view hashes](FILAMENT_FSR1_MOBILE_CPU_FORWARD_POSTPROCESSED_20261128.json)
- [CPU implementation](fsr1_mobile_torch.py)
- Runner: `probe_fsr1_mobile_forward_postprocessed.py`
- Raw images: `out/fsr1-mobile-forward-preflight-20261128/`

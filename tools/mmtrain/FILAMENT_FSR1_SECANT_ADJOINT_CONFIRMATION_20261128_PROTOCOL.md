# Filament FSR1 midpoint secant-adjoint confirmation protocol

Status: **preregistered follow-up; not yet run.** This tests whether midpoint
gradient sampling generalizes beyond the directions that suggested it. It is
not a candidate-geometry or image-quality experiment.

## Frozen question and rejection rule

For a legal symmetric geometry perturbation, does the CPU FSR1 gradient sampled
at the arithmetic midpoint of the two captured postprocess inputs predict the
actual Filament FSR1 loss derivative across a fresh set of perturbation
directions?

The midpoint estimator passes only if all three existing derivative thresholds
hold over 32 eligible directions: Spearman rho at least 0.50, a 2,000-resample
direction-bootstrap 95% lower bound above zero, and at least 70% sign agreement.
Any failed threshold closes this midpoint-estimator configuration. There is no
asset, direction, or threshold substitution after outcomes are inspected.

## Data and capture

- Reuse `crystalline_iceplant` only as a development diagnostic. Keep the
  existing welded source mesh, 12 camera poses, 640x360 full-source 4x-MSAA
  references, and Vulkan `mm_bench` path. Record all hashes and software
  renderer limitations.
- Generate 64 Rademacher directions with NumPy seed `20261130` over the welded
  source positions. Normalize each direction as in the v2 derivative protocol.
  Select the first 32 that pass the same symmetric epsilon bisection, maximum
  displacement cap, minimum displacement, and 0.20 oriented-normal-ratio
  constraint. Eligibility is decided without rendering or inspecting image
  losses. If fewer than 32 qualify, stop as an eligibility failure.
- Capture positive and negative 320x180 postprocess-only inputs and actual
  640x360 FSR1 outputs for all 32 directions at the frozen camera poses. The
  runnable Filament binary and relevant source hashes must be recorded before
  capture. Preserve every raw image, command log, camera manifest, and hash.
- For each direction and view, compute the CPU FSR1 input gradient at the
  arithmetic midpoint `(input_plus + input_minus) / 2`, project it onto the
  centered captured-input secant, and compare the 12-view mean prediction with
  the centered finite difference of actual Filament FSR1 losses against the
  paired full-source MSAA reference. Evaluate base-gradient and endpoint-average
  predictions as secondary diagnostics only.

## Interpretation limits

This is one asset, one camera path, and a software-renderer derivative check.
Passing validates only this directional estimator under these conditions. It
does not establish a geometry optimizer, independent asset generalization,
PSNR/SSIM/FLIP improvement, hierarchy consistency, cost benefit, or mobile
performance. A later optimizer experiment must be separately frozen and must
beat matched-face QEM and meshoptimizer on held-out assets and views before any
quality claim.

# Filament FSR1 geometry-ranking preflight

Status: **protocol frozen before scoring; exploratory development screen.** The
question is whether the bundled Filament FSR1 EASU+RCAS path changes the relative
image quality of the existing equal-face ManyMesh, border-preserving QEM, and
meshoptimizer controls. This is a prerequisite check for the retained A+B
research line, not a new candidate method or a contribution claim.

## Frozen inputs and comparison

- Use all 21 assets and their existing exact-face exports from
  `polyhaven_quality_cohort_20261124.json`. These assets already informed the
  development screen, so this is reused development data, not independent
  confirmation. The separately reserved confirmation pool stays untouched.
- Verify each source and geometry export against the manifest SHA-256 values,
  exact face count, and existing topology / boundary eligibility receipt before
  rendering. The full `reference.obj` is always the reference mesh.
- For each model, render 12 azimuths at two frozen camera distances (3.3 and
  5.2 times half the source bounding-box diagonal), with the eye elevation and
  start azimuth derived from the same normalized direction `(0.8, 0.55, 1.8)`.
  Use the identical explicit camera list for every arm.
- Render at 320x180 with the same Filament material, exposure, Vulkan backend,
  and disabled shadows. The reference arm is the source at full output
  resolution with 4x MSAA. Each equal-face geometry arm (ManyMesh, QEM, and
  meshoptimizer) is rendered both at full resolution with 4x MSAA and at fixed
  half resolution with 4x MSAA followed by Filament's HIGH-quality FSR1 EASU
  and the default RCAS sharpening pass (sharpness 0.9). Both candidate modes
  resolve to 320x180.
- Compare each candidate image with the same full-source 4x-MSAA reference.
  Report pooled-MSE PSNR, SSIM, LDR-FLIP at 67 pixels/degree, and silhouette
  XOR. Lower FLIP and XOR are better; higher PSNR and SSIM are better. Report
  every asset and camera pair, and use the 16 frozen collection groups for
  descriptive paired bootstrap intervals. Exact-zero MSE is represented as
  120 dB in machine-readable summaries to keep JSON finite; no simplified arm
  is expected to reach this cap.
- The decision quantity is the operator interaction for each control:
  `(ManyMesh_FSR - control_FSR) - (ManyMesh_fullres_MSAA - control_fullres_MSAA)`.
  Report all metrics and signs. A descriptive interaction of at least 0.25 dB
  PSNR or 0.0001 FLIP with a group-bootstrap interval excluding zero is enough
  to justify a separately frozen, higher-resolution follow-up. It is not a
  pass for the A+B method. If neither primary metric reaches that screen, do
  not prioritize FSR-specific fitting on this cohort.

## Resource and interpretation limits

This run measures image quality only. It does not compare equal frame time,
complete frame cost, or mobile performance. The authorized D-drive WSL Vulkan
path is software llvmpipe; its timings are invalid as GPU-performance evidence.
The reduced 320x180 output is a preflight; even a positive interaction must be
rechecked at the established 640x360 screen scale and then on held-out assets
before supporting a research claim. Existing source-vs-control scores and all
assets are development evidence. No learned parameters or geometry are fit to
this screen.

## Reproduction

The runner records the manifest, input, binary, runner, camera, and output
hashes; the exact command per arm; device and driver strings; metrics; and
paired resampling results:

```sh
python3 tools/mmtrain/run_filament_fsr1_quality_screen.py \
  --data-root /mnt/e/ManyMesh \
  --manifest /mnt/e/ManyMesh/tools/mmtrain/polyhaven_quality_cohort_20261124.json \
  --bench /root/ManyMesh-build/samples/mm_bench \
  --raw-dir /mnt/e/ManyMesh/out/filament-fsr1-quality-verified-20261128 \
  --receipt /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_quality_verified_20261128.json
```

The initial uncaptured pilot was a single Monkey render used only to confirm
that EASU executes. The first frozen-run attempt captured all seven arms for
one asset-distance pair, then stopped at a runner assertion that incorrectly
expected distinct camera hashes; the seven manifests were byte-identical. It
was not scored. A second capture completed all 21 assets, but a path audit
found that the harness only applied the MSAA and FSR options in its DAG branch;
the ordinary-mesh captures ignored both options and the paired PNG hashes were
identical. Those invalid scores are not evidence and are preserved under
`out/filament-fsr1-quality-complete-20261128/` and
`tools/mmtrain/filament_fsr1_quality_complete_20261128.json`. The camera-check
pilot is preserved under
`out/filament-fsr1-quality-20261128/` and
`tools/mmtrain/filament_fsr1_quality_20261128.json`. The complete rerun uses
fresh output paths, applies AA/scaling options in both render paths, and stops
before scoring if all FSR and full-resolution outputs are byte-identical.

The C++ option enabling this path is isolated to the research `mm_bench`
sample. It sets fixed 0.5 dynamic resolution and `QualityLevel::HIGH`; the
renderer resolves the 4x-MSAA image and invokes its bundled mobile-optimized
FSR1 EASU material followed by RCAS at the API default sharpness of 0.9. The
local smoke was completed on llvmpipe before freezing this multi-model screen.

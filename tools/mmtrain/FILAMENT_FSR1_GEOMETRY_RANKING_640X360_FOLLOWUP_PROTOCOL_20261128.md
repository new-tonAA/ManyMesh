# Filament FSR1 geometry-ranking 640x360 follow-up

Status: **frozen before the higher-resolution scores.** The 320x180 preflight
passed its predeclared interaction screen: for both QEM and meshoptimizer,
ManyMesh's relative PSNR and LDR-FLIP changed materially under FSR1, with the
source-group 95% intervals excluding zero. This follow-up asks whether that
operator interaction persists at the established 640x360 screen scale. It does
not fit geometry or test a new simplifier.

## Frozen comparison

- Reuse exactly the same 21 Poly Haven assets, exact-face exports, geometry
  hashes, and 16 uncertainty groups from
  `polyhaven_quality_cohort_20261124.json`. This remains development data; no
  independent-confirmation or generalization claim is allowed.
- Render 12 azimuths at source-bounds distances 3.3 and 5.2, with the frozen
  `(0.8, 0.55, 1.8)` camera direction, identical explicit camera manifests,
  same material, exposure, Vulkan backend, and disabled shadows.
- Render the source `reference.obj` at 640x360 with full-resolution 4x MSAA.
  Render ManyMesh, QEM, and meshoptimizer at the same exact face count, each
  both at 640x360 with 4x MSAA and at fixed 320x180 internal resolution with
  4x MSAA, followed by Filament `QualityLevel::HIGH` FSR1 EASU and the default
  RCAS pass at sharpness 0.9. Require each FSR output to differ bytewise from
  its same-geometry full-resolution output before scoring.
- Score each candidate against the same full-source 640x360 4x-MSAA reference
  using pooled-MSE PSNR, SSIM, LDR-FLIP (67 pixels/degree), and silhouette XOR
  at an 8/255 RGB threshold. Preserve per-asset, per-distance, per-view rows;
  bootstrap the 16 source groups, not correlated images.
- Compute the predeclared interaction
  `(ManyMesh_FSR - control_FSR) - (ManyMesh_fullres_MSAA - control_fullres_MSAA)`
  against both controls. The FSR-conditioned A+B question remains eligible for
  a separately frozen optimization only if at least one primary interaction
  (PSNR >= 0.25 dB or FLIP >= 0.0001 in absolute magnitude) has a group CI
  excluding zero, and against each FSR control the ManyMesh mean PSNR delta
  is at least -0.25 dB and its mean FLIP delta is at most +0.0001. Otherwise close this
  FSR-specific follow-up for the tested assets and operator.

## Limits

This is an image-quality study on the reused development cohort, rendered by
Vulkan llvmpipe in D-drive WSL. It makes no GPU-time, equal-frame-time, phone,
human-preference, or SIGGRAPH-contribution claim. The 640x360 scale removes the
320x180 preflight's resolution limitation but not its reused-asset limitation.
Even a pass only earns a separately frozen FSR-aware geometry optimization
study and independent confirmation; it is not itself a method result.

## Reproduction

```sh
python3 tools/mmtrain/run_filament_fsr1_quality_screen_640x360.py \
  --data-root /mnt/e/ManyMesh \
  --manifest /mnt/e/ManyMesh/tools/mmtrain/polyhaven_quality_cohort_20261124.json \
  --bench /root/ManyMesh-build/samples/mm_bench \
  --raw-dir /mnt/e/ManyMesh/out/filament-fsr1-quality-640x360-20261128 \
  --receipt /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_quality_640x360_20261128.json
```

The runner rechecks each frozen export's hash and face count, captures the
7-arm comparison for all 21 assets at both distances, checks camera identity
and FSR/full-resolution image distinction, and writes raw metrics and grouped
bootstrap results to the receipt.

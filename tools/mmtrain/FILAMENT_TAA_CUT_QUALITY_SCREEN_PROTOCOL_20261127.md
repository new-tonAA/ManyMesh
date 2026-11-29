# Filament TAA / ManyMesh cut quality screen protocol

Frozen 2026-11-27 before the paired captures and quality scoring. This is a
single-asset desktop/WSL feasibility screen, not a novel method claim or a
generalization test.

## Question and stop rule

On a continuous camera path that causes repeated real DAG-cut changes, does
Filament TAA change the image error of a ManyMesh cut relative to the same
antialiasing operator on the full source mesh, and how does that compare with
native sampling and 4x MSAA? Stop before adding temporal correspondence or
other renderer code if the capture conditions cannot be matched or if the
paired result shows no useful transition-local signal.

## Frozen input and path

- Source commit: `825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`.
- Asset: `assets/models/monkey/monkey.obj`, SHA-256
  `7b754119aa286ff618b9ac30038c8aa9a093e2820242913728c8b20d8000ca88`.
- Development-selected path: `--auto-frame --views 1 --frames 32 --pan 24`,
  320x180, 30 Hz fixed timestep, 0 warmup and 1 measured render per capture.
  The development path produced four logged cut changes; it is selected to
  exercise transitions, not treated as an independently held-out path.
- Same source material, camera settings, lighting, exposure, and resolution
  across every arm. Shadows are disabled. Every run emits its camera manifest;
  compare its hash with the first arm and reject any mismatch.
- Distance LOD threshold: 1.5 px. The full-source control uses `--original`
  while retaining `--dag --distance-lod`, so the renderer draws the source
  mesh while the same camera path and cut controller remain active.

## Arms and pairing

Run each arm with the same path and mesh:

1. Full source, native sampling (`--original`, no AA flag).
2. Full source, Filament TAA (`--original --taa`).
3. Full source, 4x MSAA (`--original --msaa 4`).
4. ManyMesh distance-LOD cut, native sampling (no AA flag).
5. ManyMesh distance-LOD cut, Filament TAA (`--taa`).
6. ManyMesh distance-LOD cut, 4x MSAA (`--msaa 4`).

The three cut arms are each paired against the full-source arm with the same
AA mode. Report the actual source and selected triangle counts and every cut
change. If Filament rejects an AA configuration, record it as unavailable and
do not silently substitute another mode.

## Metrics and analysis

- Score each paired frame with PSNR, window-map-averaged SSIM, and LDR-FLIP
  (RGB PNG inputs, `inputsRGB=true`, `applyMagma=false`, 67 pixels per degree).
- Report every frame, median, minimum, and values at each cut-change frame and
  the adjacent frames. Treat frames as repeated measures of this one asset,
  not independent samples; do not calculate an asset-level confidence
  interval from them.
- Build lossless 30 fps clips from the exact PNG sequences and score paired
  source/cut clips with CGVQM-5 using the repository's validated OpenCV/FFmpeg
  adapter, mean patch pooling, patch scale 4, CPU inference, and four threads.
  Keep its adapter-based status explicit; do not compare absolute scores with
  published human-rating values.
- Record CPU and reported GPU timing for completeness only. Vulkan llvmpipe is
  a CPU software device, so no timing from this screen is a hardware or
  equal-frame-time comparison.

## Decision scope

This screen can establish whether the existing renderer yields a measurable
TAA/MSAA quality signal around the selected cut transitions on Monkey. It
cannot establish a method gain, broad asset transfer, human preference,
mobile performance, or a SIGGRAPH contribution. Any next method must be
compared against the same AA operator on unoptimized geometry, plus native,
4x-MSAA, SMAA, and an available upscaler at matched complete frame time on
hardware. Existing CGVQM measurements on an isolated dynamic-LOD renderer are
not evidence for this Filament TAA path.

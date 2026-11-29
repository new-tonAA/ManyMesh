# Multi-asset Filament AA / ManyMesh cut screen protocol

Frozen 2026-11-27 before rendering or scoring this extension. This is a
development robustness screen over repository fixtures, not an independent
confirmation set or a novel-method claim.

## Question

Does the mixed native/TAA/4x-MSAA metric ranking in the Monkey pilot persist
across different source meshes when each AA operator is paired with its own
full-source reference? The screen does not test custom geometry fitting or
history correspondence.

## Asset inclusion and split

Include **every** OBJ directly under `assets/models/<name>/` with at least 500
triangles after triangulating each OBJ polygon. This source-only threshold is
the eligibility rule; do not replace an asset if it fails to load, simplify,
or produce cut transitions. The current rule selects eight assets: camera,
cloth, material_sphere, monkey, rounded_cube, shapes, sphere, and torus. The
exact source revision, per-file hashes, polygon and triangle counts, and
excluded sub-threshold OBJ files are in the frozen
[asset manifest](FILAMENT_MULTI_ASSET_AA_SCREEN_ASSETS_20261127.json).

All eight are existing ManyMesh repository fixtures that may have influenced
earlier development. Treat them as development assets; do not describe this
screen as asset-held-out or use its intervals as confirmation evidence.

## Frozen capture conditions

For each included asset, run the same six arms:

1. Full source under native sampling.
2. Full source under Filament TAA.
3. Full source under 4x MSAA.
4. ManyMesh distance-LOD cut under native sampling.
5. ManyMesh distance-LOD cut under Filament TAA.
6. ManyMesh distance-LOD cut under 4x MSAA.

Use `--auto-frame --views 1 --frames 32 --pan 24`, 320x180, 30 Hz fixed
timestep, zero warmup, one measured frame per pose, shadows disabled, and a
1.5 px distance-LOD threshold. Every run writes a camera manifest. Within
each asset, all six camera manifests must match byte-for-byte; otherwise
reject that asset's paired scores and preserve the failed records. The source
control retains the distance cut controller but draws the full source mesh.

The TAA path and threshold were first exercised on Monkey. Applying them
unchanged to the other meshes is a transfer check, not a camera-path
generalization claim. Record actual cut-change frames per asset; do not tune
the path or screen-error threshold per model. The initial cut selection at
frame 0 is not a moving transition.

## Metrics and aggregation

- Compare each cut frame with the full source frame rendered under the same
  AA operator. Report every frame's PSNR, window-map-averaged SSIM, and
  LDR-FLIP 1.7 (RGB, `inputsRGB=true`, `applyMagma=false`, 67 ppd).
- Report all-frame and transition-local summaries per asset. Transition-local
  frames are the switch frame and its immediate neighbors for logged moving
  cut changes; if an asset has no such changes, mark transition-local quality
  unavailable rather than borrowing another asset's event frames.
- Encode the exact six image sequences per asset as FFV1 level 3 `bgr0` at
  30 fps and verify pixel-exact round trip, frame count, and dimensions before
  scoring CGVQM-5. Use the validated OpenCV/FFmpeg adapter, mean patch pool,
  scale 4, CPU inference, and four threads.
- Aggregate frames within each asset first. For AA-mode deltas and confidence
  intervals, the resampling unit is the asset, not frames, views, or switch
  events. With only eight existing fixtures, bootstrap intervals are
  exploratory and do not establish transfer to unseen assets.
- Record the Vulkan backend. Exclude software-renderer CPU/GPU timings from
  performance comparisons; this protocol has no equal-frame-time or mobile
  measurement.

## Decision gate

Use the per-asset paired differences to decide whether a repeatable
transition-local temporal signal exists across these fixtures. Mixed metrics,
missing asset outputs, or a result dependent on one model/path do not justify
custom TAA-history code. Any positive signal still requires fresh licensed
confirmation assets, strong AA/upscaler controls, and a hardware cost match.

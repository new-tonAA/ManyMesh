# Filament TAAU moving-camera screen (2026-12-18)

**Disposition: do not advance Filament TAAU at 0.75 render scale as a way to
repair ManyMesh geometry.** The test adds a moving-camera path to the earlier
static TAAU screen. ManyMesh remains substantially behind the same-face
meshoptimizer control under both native 4x MSAA and TAAU. This is a one-asset
desktop diagnostic, not a general temporal-reconstruction result or a new
algorithm.

## Frozen comparison

- Asset: Bronze Ray Statue, source 1,844 faces; ManyMesh and meshoptimizer
  cuts are both 922 faces. The source-relative asset and cuts are the same
  files used by the [static TAAU screen](FILAMENT_TAAU_MMGEO_SCREEN_RESULT_20261213.md).
- Six arms: source, meshoptimizer, and ManyMesh, each with native 4x MSAA or
  Filament TAAU at 0.75 render scale.
- 640x360 output; 48 ordered camera samples over a 4-degree pan and 0.05-unit
  lateral translation; fixed timestep 1/60 s; identical camera manifest across
  arms; no shadows; linear diagnostic output. Each sample used two warmup and
  one measured frame before readback.
- Hardware: Iris Xe through WSLg D3D12, Mesa 26.0.8, Filament OpenGL feature
  level 1. The current `mm_bench.cpp` SHA-256 is
  `950b79c3bcb9b4c0c3c70e41720c483e004b4b7660e0172bb9452e45444d0593`.
  The rebuilt current-source `mm_bench` SHA-256 is
  `056f6aebae4b6a44fd2a7ae241c3b4be5a14996c038bef1821baeea44f57c993`;
  a 60-sample smoke render selected the Iris Xe and reported 8.126 ms GPU
  median. The six-arm capture used the pre-build binary with SHA-256
  `d2ad606ac731c8c6614045ec017db810d006e886c4aa81b2ee21da071b215bdc`,
  previously built from that same `mm_bench.cpp` source hash.
- Every captured arm has 48 frames. All camera-manifest SHA-256 values match:
  `f12d2eaa9daca8da92b6fd0feccbbbc118e69c4bc94d84fe1aa8be4599b7a0dc`.
  The six RGB videos were encoded with FFV1 and decoded pixel-exactly before
  CGVQM scoring.
- PSNR and SSIM are framewise means over the 48 matched path samples. CGVQM-5
  uses the IntelLabs implementation at commit
  `c4f1222c978e2c853609cf38d240920cfb92d15e`, four CPU threads, mean patch
  pooling, patch scale 4; higher scores are better. Since captures are evenly
  spaced camera-path samples rather than a verified constant-rate recording,
  CGVQM is treated as a path-sequence diagnostic, not a fixed-frame-rate video
  claim.
- LDR-FLIP is reported at 67 pixels/degree using the Linux `flip_evaluator`
  implementation. LPIPS was not measured because the configured WSL metrics
  environment lacks the LPIPS package. Do not infer user preference from these
  objective metrics alone.

## Results

| Candidate vs reference | Reconstruction | PSNR mean (dB) | SSIM mean | LDR-FLIP mean | CGVQM-5 | GPU median / p99 (ms) |
|---|---|---:|---:|---:|---:|---:|
| Source reference run | Native 4x MSAA | identity | 1.000000 | 0 | n/a | 5.186 / 93.907 |
| meshoptimizer vs source | Native 4x MSAA | 48.537 | 0.993642 | 0.005038 | 98.533 | 5.893 / 17.848 |
| ManyMesh vs source | Native 4x MSAA | 36.183 | 0.988403 | 0.008565 | 96.023 | 4.681 / 21.409 |
| Source TAAU vs source | TAAU 0.75 vs native 4x MSAA | 42.242 | 0.990201 | 0.007577 | 97.507 | 5.917 / 17.600 |
| meshoptimizer TAAU vs source TAAU | TAAU 0.75 | 48.860 | 0.993662 | 0.005059 | 98.390 | 6.068 / 20.451 |
| ManyMesh TAAU vs source TAAU | TAAU 0.75 | 36.787 | 0.988128 | 0.008936 | 96.116 | 5.381 / 24.324 |

For a direct cross-operator check against source/native MSAA, meshoptimizer
TAAU scored 42.032 dB / 0.989982 SSIM / 0.007759 LDR-FLIP and ManyMesh TAAU
scored 36.003 dB / 0.986559 SSIM / 0.009893 LDR-FLIP. ManyMesh native MSAA
scored 36.183 dB / 0.988403 SSIM / 0.008565 LDR-FLIP against that same
reference. Thus TAAU did not improve the usual image metrics for ManyMesh on
this path. The operator-matched CGVQM scores are 96.116 for
ManyMesh TAAU and 96.023 for ManyMesh native MSAA, a small mixed-direction
difference across distinct reference operators. One asset and one path do not
support a gain claim or uncertainty estimate.

The 48-sample GPU timings are one run per arm and contain large p99 readback
outliers. Treat them as exploratory; they do not establish a frame-time win.
The fresh-build 60-sample smoke timing is a build/device check and is not
directly comparable to the six-arm camera-path timings.

## Decision and scope

This screen does not pass the quality-constrained-cost gate: the one-run GPU
medians are lower for ManyMesh, but its image metrics regress substantially
and the timings are not repeated. It closes only this Bronze/TAAU-0.75
configuration as a proposed geometry-error repair. It does not test a temporal
neural upscaler, a mobile GPU, moving LOD selection, or user preference. No
SIGGRAPH novelty claim follows. Reopening the direction requires a distinct
mechanism and a multi-asset, paired quality-cost result that clears the
same-face meshoptimizer/MSAA controls.

Raw captures, lossless videos, and metric receipts are kept in
`out/filament-taau-motion-20261218/` and are not tracked. The tracked capture
runner verifies the source and asset hashes and refuses to overwrite its
output directory. Reproduce the screen from the configured WSL distro with:

```sh
wsl -d ManyMesh-Ubuntu-D -u root --exec /bin/bash -lc \
  'cd /mnt/e/ManyMesh && tools/mmtrain/run_filament_taau_motion_screen.sh out/filament-taau-motion-repro'
wsl -d ManyMesh-Ubuntu-D -u root --exec /bin/bash -lc \
  'cd /mnt/e/ManyMesh && /root/manymesh-metrics/bin/python tools/mmtrain/score_filament_taau_motion_screen.py --capture-root out/filament-taau-motion-repro --output out/filament-taau-motion-repro/quality.json'
python tools/mmtrain/encode_cgvqm_filament_motion_screen.py \
  --capture-root out/filament-taau-motion-repro \
  --video-dir out/filament-taau-motion-repro/videos \
  --output-dir out/filament-taau-motion-repro/cgvqm
```

The last command uses the local Windows Python/OpenCV FFV1 path and the pinned
CGVQM source and weights in `out/deps`; it takes several minutes on CPU. Full-
resolution source and cut hashes are:

- source PLY: `ac547f100f124ebd366766f80525690daaa4f7bd472f3ffd372ffa2b5b8a612ca`
- meshoptimizer 922-face PLY: `1f30a2978d01d4d787c7a53bfad306988c4bada6be8c332d45c1fa016efe7a94`
- ManyMesh 922-face PLY: `47bac73229c19f0f9f15281ca841250d1927fd113e698f860ab89d5dd8785e79`

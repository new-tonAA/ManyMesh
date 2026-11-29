# Filament AA and ManyMesh cut: eight-model quality screen

Updated 2026-11-27. **Development robustness screen only; no method,
performance, mobile, or held-out generalization claim.**

## Question and result

The frozen question was whether the Monkey pilot's mixed AA ranking persisted
across the eight repository OBJ fixtures selected before capture. For each
asset, the same moving camera path rendered the full source and the same
distance-LOD cut with native sampling, Filament TAA, and 4x MSAA. Each cut was
compared to the full source rendered with the same AA mode.

The result remains metric-dependent. Across assets, TAA raised cut-vs-source
PSNR by 2.30 dB over native, but worsened LDR-FLIP by 0.000989. Against TAA,
4x MSAA improved PSNR by 1.02 dB and LDR-FLIP by 0.000997, while SSIM was
0.000527 lower. Asset-bootstrap intervals for those all-frame contrasts exclude
zero, but only eight development fixtures were sampled. On the four assets
with moving cut changes, MSAA's PSNR lead over TAA was uncertain (95% interval
crosses zero); its LDR-FLIP was lower by 0.001154. This supports keeping 4x
MSAA as a strong quality control, but it does not answer equal-frame-time
value or identify a new ManyMesh method.

## Per-model results

Values are mean per-frame PSNR in dB / mean LDR-FLIP, averaged over each
asset's 32 frames. Higher PSNR and lower FLIP are better. “Source / cut” is the
full source triangle count and the initial distance-LOD cut count. The cut
changes later along the path on the four assets with listed transition frames.

| Asset | Source / cut triangles | Moving cut frames | Native PSNR / FLIP | TAA PSNR / FLIP | 4x MSAA PSNR / FLIP |
|---|---:|---:|---:|---:|---:|
| camera | 590 / 378 | none | 39.87 / 0.00216 | 42.75 / 0.00339 | 43.94 / 0.00208 |
| cloth | 74,976 / 31,468 | 6, 14, 20, 27 | 44.69 / 0.00322 | 47.18 / 0.00411 | 46.86 / 0.00323 |
| material_sphere | 9,428 / 4,870 | 7, 31 | 42.54 / 0.00371 | 44.51 / 0.00536 | 45.27 / 0.00369 |
| monkey | 15,744 / 7,270 | 7, 20, 27 | 43.19 / 0.00295 | 44.93 / 0.00428 | 46.17 / 0.00302 |
| rounded_cube | 1,200 / 576 | none | 42.28 / 0.00194 | 45.89 / 0.00287 | 48.23 / 0.00184 |
| shapes | 73,728 / 13,120 | none | 58.79 / 0.00103 | 59.65 / 0.00114 | 59.52 / 0.00108 |
| sphere | 8,064 / 4,282 | 11, 21 | 50.37 / 0.00087 | 53.28 / 0.00172 | 54.62 / 0.00089 |
| torus | 1,152 / 678 | none | 46.21 / 0.00230 | 48.12 / 0.00323 | 49.84 / 0.00229 |

## Aggregate image metrics

Each row below is the mean of the eight per-asset means; the paired
uncertainty resamples assets, not frames. Intervals are exploratory percentile
bootstrap 95% intervals.

| Contrast | PSNR delta (dB) | SSIM delta | LDR-FLIP delta |
|---|---:|---:|---:|
| TAA minus native | +2.297 [1.736, 2.847] | +0.001316 [0.000726, 0.001920] | +0.000989 [0.000692, 0.001267] |
| 4x MSAA minus native | +3.316 [2.303, 4.303] | +0.000789 [0.000427, 0.001169] | -0.000008 [-0.000046, 0.000028] |
| 4x MSAA minus TAA | +1.019 [0.428, 1.580] | -0.000527 [-0.000827, -0.000266] | -0.000997 [-0.001284, -0.000671] |

For the switch-local subset, which contains only cloth, material_sphere,
monkey, and sphere, the 4x-MSAA minus TAA PSNR delta was +0.633 dB with a
95% interval of [-0.088, 1.332] dB. Its LDR-FLIP delta was -0.001154
[-0.001456, -0.000861]. Thus the metric trade-off persists near observed cut
changes; the four assets are too few to establish broad transfer.

## Video metric

CGVQM-5 compared each cut video against its matching full-source video under
the same AA operator. The per-mode mean scores across assets were 98.854
(native), 99.465 (TAA), and 99.120 (4x MSAA), higher being better. The three
modes use different reference videos, so these means are descriptive and must
not be ranked as if they shared a common reference. The per-asset paired scores
and hashes are in the [CGVQM receipt](FILAMENT_MULTI_ASSET_AA_CGVQM_20261127.json).

All 48 videos were encoded as FFV1 level 3 `bgr0` at 30 fps. OpenCV/FFmpeg
decoded every video to 32 frames at 320x180, each pixel-identical to its source
PNG sequence. See the [video validation receipt](FILAMENT_MULTI_ASSET_AA_VIDEO_VALIDATION_20261127.json).

## Capture and scoring protocol

The frozen [protocol](FILAMENT_MULTI_ASSET_AA_SCREEN_PROTOCOL_20261127.md)
and [asset manifest](FILAMENT_MULTI_ASSET_AA_SCREEN_ASSETS_20261127.json)
were recorded before this batch. Inclusion was every repository OBJ with at
least 500 triangulated faces; no model was replaced after results. The eight
assets are existing development fixtures and are not an untouched confirmation
set. Each arm used 320x180, 32 frames, 24-degree pan, fixed 1/60 s step, one
measured frame per pose, no warmup or shadows, and 1.5 px screen-space LOD
error. All six arms per asset had byte-identical camera manifests and the same
logged cut-change frames. Four assets had moving cut changes; the other four
remain valid for all-frame quality but have no switch-local score.

Build/capture provenance:

- Source commit: `825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`.
- `samples/mm_bench.cpp` SHA-256: `2ef0c4475641a3f57f6ce8c4b3127aa9e96b9afc602ea8e842e307250e9b294f`.
- Release `mm_bench` SHA-256: `9b9459ea207100d00451ddbdf899874d27184e22cf110b16041f64b34262cb05`.
- D-drive WSL2, Ubuntu, Clang 21.1.8, Intel Core i7-13700H; Vulkan reported
  llvmpipe Mesa 26.0.8 (CPU software renderer). These are quality captures,
  not hardware rendering-time measurements.
- Capture command template: `mm_bench --headless --window-size 320x180
  --fixed-timestep 0.0166667 --out <run>/frame.png --auto-frame --views 1
  --frames 32 --pan 24 --camera-out <run>/cameras.txt --warmup 0 --measure 1
  --no-shadows --dag --distance-lod --screen-error 1.5 [--taa | --msaa 4]
  [--original] assets/models/<asset>/<asset>.obj`. The `--original` source arm
  retained the distance selector but drew the full source mesh.
- The reusable [capture runner](run_filament_multi_asset_aa_screen.sh) refuses
  to overwrite arm directories. Raw captures and logs used here remain in the
  local D-drive WSL output root; the tracked JSON receipt includes every PNG
  SHA-256 and each camera/log hash.
- PSNR/SSIM/FLIP scoring: [scorer](score_filament_multi_asset_aa_screen.py).
  CGVQM-5: [batch scorer](score_filament_multi_asset_cgvqm.py) and the
  repository's OpenCV/FFmpeg adapter, IntelLabs CGVQM commit
  `c4f1222c978e2c853609cf38d240920cfb92d15e`, CPU inference, four threads,
  mean patch pooling, scale 4.

## Limits and decision

This is not an equal-frame-time comparison: native, TAA, and MSAA costs were
not measured on a hardware GPU. It has no SMAA, upscaler, phone, human
preference study, independent asset set, temporal-history method, or custom
geometry fit. The fixed camera path samples only a short orbit and does not
cover diverse lighting/materials. CGVQM is a proxy and scores each operator
against its own full-source reference.

The result does not support custom TAA-history code or a new silhouette method.
Retain PSNR, SSIM, LDR-FLIP, and CGVQM as complementary measures; the trade-off
means no single one should be presented as “the image-quality score.” Before
claiming a quality-cost advantage, run frozen candidate methods against the
same strong controls on independently licensed, category-balanced assets and
measure total frame time on actual graphics hardware.

## Artifacts

- [Frozen protocol](FILAMENT_MULTI_ASSET_AA_SCREEN_PROTOCOL_20261127.md)
- [Frozen asset manifest](FILAMENT_MULTI_ASSET_AA_SCREEN_ASSETS_20261127.json)
- [Per-frame static metric receipt](FILAMENT_MULTI_ASSET_AA_SCREEN_20261127.json)
- [FFV1 pixel-exact validation receipt](FILAMENT_MULTI_ASSET_AA_VIDEO_VALIDATION_20261127.json)
- [Per-asset CGVQM-5 receipt](FILAMENT_MULTI_ASSET_AA_CGVQM_20261127.json)
- [TAA/LOD pilot report](FILAMENT_TAA_CUT_QUALITY_SCREEN_20261127.md)

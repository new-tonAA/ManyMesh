# Filament TAA / ManyMesh cut quality screen

Updated 2026-11-27. **One-asset paired baseline; mixed metrics; no method or performance claim.**

## Frozen comparison

The [protocol](FILAMENT_TAA_CUT_QUALITY_SCREEN_PROTOCOL_20261127.md) was frozen before paired captures and scoring. On the same 32-frame, 24-degree Monkey camera path, the full source mesh and a ManyMesh distance-LOD cut were each rendered under native sampling, Filament TAA, and 4x MSAA. All runs used 320x180, 30 Hz, 1.5 px screen error, no shadows, and the same camera manifest. The full-source control retained the DAG selector but drew all 15,744 source triangles.

The cut began at 7,270 triangles and logged four cut changes including initial selection: frames 0, 7, 20, and 27; the later changes drew 7,270, 7,360, and 7,458 triangles. Every arm produced 32 PNGs and the same 32 camera records. The three post-initial switches were used for transition-local frame scoring (frames 6-8, 19-21, and 26-28).

## Results

Each quality row compares the cut with the full-source reference rendered using the **same AA mode**. PSNR and SSIM are higher-is-better; LDR-FLIP is lower-is-better. CGVQM-5 is a full-reference video score, higher-is-better.

| AA mode | Median PSNR (dB) | Median SSIM | Mean LDR-FLIP | CGVQM-5 |
|---|---:|---:|---:|---:|
| Native | 43.252 | 0.997324 | 0.002952 | 98.4980 |
| Filament TAA | 45.066 | 0.998756 | 0.004283 | 99.1492 |
| 4x MSAA | 46.184 | 0.998133 | 0.003016 | 98.6341 |

On the nine frames adjacent to the three moving cut changes, the pattern remained mixed: median PSNR was 43.291 / 44.907 / 46.223 dB and mean LDR-FLIP was 0.002920 / 0.004243 / 0.003007 for native / TAA / 4x MSAA. CGVQM-5 gave the TAA pair the highest score, while static LDR-FLIP favored native and MSAA over TAA. These are descriptive scores from one path; frames are not independent assets, and the per-mode CGVQM pairs use each mode's own full-source reference.

The metrics disagree about how the temporal filter changes the residual. This pilot does not identify a clear winner, and the small residual does not yet justify adding a custom history-correspondence method. It also does not compare complete frame time: the renderer was Vulkan llvmpipe on a CPU software device. Reported CPU/GPU medians are excluded from performance claims.

## Reproduction and evidence

- The machine-readable [receipt](FILAMENT_TAA_CUT_QUALITY_SCREEN_20261127.json) contains all per-frame PSNR, SSIM, and LDR-FLIP values, capture hashes, camera manifests, FFV1/CGVQM video hashes, and model-weight hashes.
- The scorer is [score_filament_taa_cut_quality.py](score_filament_taa_cut_quality.py); it verifies all six arms have 32 frames, identical camera manifests, and the frozen cut-change frames before scoring.
- Raw PNGs, logs, and camera files are retained in the D-drive WSL distro under `/root/manymesh-taabuild/out/taa-cut-quality-screen-20261127/`. FFV1 videos and CGVQM run outputs are under the ignored local `out/taa-cut-quality-screen-20261127/` directory.
- The six FFV1 videos decoded to the original PNG pixels exactly at 320x180, 30 fps, 32 frames. CGVQM-5 used the repository's OpenCV/FFmpeg adapter, IntelLabs commit `c4f1222c978e2c853609cf38d240920cfb92d15e`, mean pooling, scale 4, CPU inference, and four threads.

This is one reused Monkey asset and one development-selected path. It has no asset-level uncertainty interval, no held-out generalization, no SMAA or upscaler arm, no equal-time measurement, no phone measurement, and no user study. It is not evidence for SIGGRAPH readiness.

## Decision

Keep custom TAA-history correspondence unimplemented. First repeat the frozen camera and metric protocol on several other models, including thin-feature and textured assets, to see whether the metric disagreement or transition-local signal persists. If no repeatable residual survives strong standard AA controls, close this direction before writing renderer code. Any positive result still needs fresh confirmation assets and a real hardware cost comparison.

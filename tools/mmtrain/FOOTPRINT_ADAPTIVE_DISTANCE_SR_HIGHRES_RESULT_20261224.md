# Higher-resolution near-field tiny SR on torus (32 -> 64) with FSR1 control

**Decision.** On the exposed torus, a locally trained 3,060-parameter 2x SR
network at `32x32 -> 64x64` improves held-out-view quality by `+1.993 dB` over
bicubic and `+3.208 dB` over the repository's Filament FSR1 CPU transcription
on the pure source image; it also improves the 288-face mesh by `+2.183 dB` /
`+3.326 dB` over bicubic / FSR1. CPU inference is `0.82 ms` for `32x32->64x64`
and `8.86 ms` for `320x180->640x360` on 4 CPU threads (`5.84 ms` on 14
threads), versus `201 ms` for the FSR1 CPU transcription at 360p. This
strengthens the near-field SR feasibility story on the exposed fixture; it is
still below native rendering at 288 faces (`29.705` vs `31.064 dB`) and
remains a single-asset CPU-proxy prototype.

## Setup

- Source: exposed torus `out/filter-real-candidates/torus.json` (1,152 faces,
  576 vertices); smooth area-weighted-vertex-normal CPU renderer, 64x64 output,
  32x32 internal resolution, 16 Fibonacci views (12 train / 4 validation).
- Geometry budgets: `ProgressiveQEM` at exact `1152, 288, 72` faces.
- Network: same 3x3 conv 16-channel + PixelShuffle(2) residual CNN over a
  bicubic base; `3,060` parameters; 600 iterations, batch 16, L1 + 0.1
  gradient L1 loss; `12.77 s` CPU training.
- Controls: bicubic 2x; Filament mobile FSR1 CPU transcription
  (`tools/mmtrain/fsr1_mobile_torch.py`, 3-channel replica, sharpness 0.9,
  clamped to [0,1]); native rendering of the same budget mesh at 64x64; source
  rendering at 64x64.

## Results (held-out views, mean)

Pure source 2x resolution reconstruction (no geometry loss):

| Arm | PSNR (dB) | SSIM | XOR |
|---|---:|---:|---:|
| Bicubic | 28.115 | 0.9503 | 0.0757 |
| FSR1 CPU transcription | 26.899 | 0.9570 | 0.0334 |
| Tiny SR (3,060 params) | **30.108** | **0.9789** | **0.0134** |

Budget arms against the high-resolution source reference:

| Faces | Bicubic PSNR | FSR1 PSNR | Tiny PSNR | Native PSNR | Tiny vs bicubic | Tiny vs FSR1 | Tiny XOR | Native XOR |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1152 | 28.115 | 26.899 | 30.108 | infinite | +1.993 | +3.208 | 0.0134 | 0.0000 |
| 288 | 27.522 | 26.378 | 29.705 | 31.064 | +2.183 | +3.326 | 0.0135 | 0.0081 |
| 72 | 21.403 | 20.779 | 21.594 | 21.029 | +0.191 | +0.815 | 0.0294 | 0.0304 |

At 288 faces the low-resolution + tiny SR path remains `1.359 dB` below
native-resolution rendering at the same exact face budget; at 72 faces the
learned prior slightly exceeds native (`+0.565 dB`) while absolute quality is
low (`~21.6 dB`). Tiny SR consistently beats bicubic and FSR1 on these held-out
views, but FSR1's result is a CPU transcription of the shader, not a Filament
GPU timing or quality capture.

## Local CPU feasibility

- Parameters: `3,060`; training `12.77 s` CPU.
- Tiny inference (PyTorch CPU, 4 threads): `32x32->64x64` median `0.82 ms`
  (p95 `1.36 ms`); `320x180->640x360` median `8.86 ms` (p95 `9.36 ms`), 14
  threads `5.84 ms` (p95 `6.63 ms`).
- FSR1 CPU transcription (`fsr1_mobile_torch.fsr1_mobile`) at `320x180->640x360`:
  one measured run `201 ms` on CPU (not a Filament GPU comparison).

## Limits and next gate

Single exposed torus, synthetic smooth grayscale proxy, no textures/materials/
shadows, no Filament GPU or mobile timing, template/val share the same asset,
and 64x64 output is small. The 288-face result still loses to native rendering;
the near-field SR role is a resolution/quality-speed trade-off, not a
replacement for geometry. Next: joint distance/footprint + SR regime policy,
multi-asset SR training and test, then Filament/GPU and phone cost evidence.

Receipt: `out/footprint-distance-highres-sr-20261224.json`; checkpoint:
`out/footprint-distance-sr-highres-torus-20261224.pt`.

```powershell
python -I tools/mmtrain/probe_footprint_distance_lod_highres_sr.py
```

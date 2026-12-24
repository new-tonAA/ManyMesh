# Footprint distance LOD + tiny SR: Monkey second-asset check (2026-12-24)

**Decision.** On the exposed Monkey fixture (7,958 vertices, 15,744 faces,
meshoptimizer v1.3 `LockBorder` ladder at exact `7872/3936/1968/984/492`
faces), the footprint law reproduces cleanly: with fixed 32x32 output and
frame scales `0.25/0.5/0.75/1.0`, projected source area is
`27.5/111.4/249.4/443.9 px^2`, the minimum face budgets meeting the frozen
`PSNR >= 30 dB` and relative XOR `<= 5%` floors are
`492/984/1968/3936`, and the mean face footprint at those budgets is
`0.056/0.113/0.127/0.113 px^2` (roughly constant near `0.1 px^2`). The distance
and pixel-footprint mechanism therefore transfers to a second asset.

The locally trained 3,060-parameter 2x SR network transfers in-asset at
`16x16 -> 32x32` (`+0.835 dB` on source, `+0.775 dB` at 3,936 faces) with
`<10 ms` CPU inference for 360p, but the torus-trained model transfers
negatively to Monkey (`-0.40` to `-0.82 dB`), and 16x16 low-resolution + tiny
SR is still far below native rendering at 3,936 faces (`20.14` vs `32.69 dB`).
This is an honest two-asset direction check, not a cleared SIGGRAPH method.

## Distance/footprint results

Renderer: CPU smooth interpolated area-weighted vertex normals, 32x32 output,
8 Fibonacci views, fixed frame with object frame scale varied. Metrics are
against the 15,744-face source at the same frame scale.

| Frame scale | Projected px | Min budget (PSNR>=30, rel-XOR<=5%) | Footprint at min (px^2) | PSNR at min (dB) | Relative XOR at min |
|---:|---:|---:|---:|---:|---:|
| 0.25 | 27.5 | 492 | 0.056 | 32.11 | 0.032 |
| 0.50 | 111.4 | 984 | 0.113 | 31.81 | 0.012 |
| 0.75 | 249.4 | 1968 | 0.127 | 31.74 | 0.009 |
| 1.00 | 443.9 | 3936 | 0.113 | 33.44 | 0.002 |

The minimum budget scales monotonically with projected area (`492 -> 3936`,
`8x` for a `16x` projected-area increase), and the footprint at the threshold
is approximately constant at `0.1 px^2`; this is the expected
`F_foot ~ A_px / tau` regime before shape/curvature error forces extra faces
at the near end. Budgets `246` produced meshoptimizer duplicate faces on this
asset and were excluded rather than silently pillow-repaired.

## Local tiny SR results

Network: the same 3,060-parameter 2x residual PixelShuffle CNN from the torus
prototype; 16 Fibonacci directions (12 train / 4 validation), 600 iterations,
batch 16, L1 + 0.1 gradient loss; `7.5 s` CPU training. Internal grid
`16x16` -> output `32x32`; budgets `15744/3936/984/492`.

| Face budget | Bicubic PSNR | Monkey-trained tiny | Gain | Native high-res PSNR | Native XOR |
|---:|---:|---:|---:|---:|---:|
| 15744 (source) | 19.385 | 20.220 | +0.835 dB | infinite | 0.0 |
| 3936 | 19.369 | 20.144 | +0.775 dB | 32.692 | 0.0005 |
| 984 | 19.471 | 19.632 | +0.162 dB | 24.721 | 0.0068 |
| 492 | 18.473 | 18.387 | -0.086 dB | 20.012 | 0.0178 |

Pure source 2x operator: bicubic `19.385 dB`, Monkey-trained tiny `20.220 dB`
(`+0.835 dB`), XOR `14.21% -> 3.78%`, SSIM `0.8828 -> 0.8878`. The torus-trained
checkpoint applied unchanged to Monkey gives `-0.681/-0.748/-0.816/-0.400 dB`
across the four budgets: the tiny model has a strong asset-specific prior and
does not transfer across these fixtures without multi-asset training or
fine-tuning. At 16x16 internal resolution, SR cannot recover Monkey's missing
geometry/shading detail, so near-field use requires higher internal resolution
or a stronger local model.

## CPU feasibility and limits

- Parameters: `3,060`; training `7.5 s` CPU.
- Inference (PyTorch CPU, 4 threads): `16x16 -> 32x32` median `0.60 ms`
  (p95 `0.77 ms`); `320x180 -> 640x360` median `9.71 ms` (p95 `11.67 ms`),
  14 threads median `7.45 ms` (p95 `8.96 ms`).
- Scope: one second asset, smooth CPU proxy, no textures/materials/shadows,
  no GPU/Filament timing, no phone, no temporal frames, fixed 16x16 SR input;
  source and SR validation share the asset (view split only).

Receipt: `out/footprint-distance-lod-monkey-20261224.json`; checkpoint:
`out/footprint-distance-sr-monkey-tiny-20261224.pt`.

```powershell
python -I tools/mmtrain/probe_footprint_distance_lod_monkey.py
```

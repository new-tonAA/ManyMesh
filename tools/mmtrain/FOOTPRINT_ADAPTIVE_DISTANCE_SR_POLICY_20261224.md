# Footprint-adaptive distance LOD + local tiny SR: policy summary (2026-12-24)

**Decision.** Combine the three asset checks and the high-resolution SR results
into a concrete policy. The footprint law is supported as a *scaling rule*:
far objects need fewer faces in proportion to projected screen area, and the
threshold footprints are subpixel. It is not a universal constant: the
observed median `tau = A_px / F_min` is `1.12 px^2` on torus, `0.113 px^2` on
Monkey (range `0.056..0.127`), and `2.87 px^2` on rounded_cube (range
`1.14..6.13`), with discrete LOD ladders and one-sample rendering causing
quantization/aliasing. The policy should therefore fix a reference budget
`F_ref` at a reference scale (meeting the quality floor) and scale it with
projected area, checking the measured LOD error curve rather than assuming a
universal `tau`.

## Asset summary

| Asset | Median tau (px^2) | Far/near face ratio | Far/near scales |
|---|---:|---:|---|
| torus (1,152, QEM) | 1.12 | 0.50 | `288/576` |
| Monkey (15,744, meshopt) | 0.113 | 0.125 | `492/3936` |
| rounded_cube (1,200, meshopt) | 2.87 | 0.339 | `38/112` |

Monkey's clean monotone ladder (`492/984/1968/3936` for projected area
`27.5/111.4/249.4/443.9 px^2`) is the strongest scaling evidence; the other
two assets expose quantization and near-end noise that must be handled by a
calibrated reference budget and anti-aliased metrics.

## Near-field SR actions (torus, smooth CPU, `32x32 -> 64x64`)

| Faces | Native PSNR | Bicubic PSNR | FSR1 CPU PSNR | Tiny PSNR | Tiny vs bicubic | Tiny vs FSR1 |
|---:|---:|---:|---:|---:|---:|---:|
| 1152 | infinite | 28.115 | 26.899 | 30.108 | +1.99 dB | +3.21 dB |
| 288 | 31.064 | 27.522 | 26.378 | 29.705 | +2.18 dB | +3.33 dB |
| 72 | 21.029 | 21.403 | 20.779 | 21.594 | +0.19 dB | +0.82 dB |

The 3,060-parameter tiny SR runs in `0.82 ms` (`32->64`, 4 threads) and
`8.86 ms` for 360p on 4 threads (`5.84 ms` on 14); FSR1 CPU transcription is
`201 ms` at 360p. Tiny SR beats bicubic/FSR1 in held-out views but remains
`1.36 dB` below native rendering at 288 faces; it is a resolution/quality
speed trade-off, not a replacement for geometry. The torus-trained checkpoint
fails cross-asset on Monkey (`-0.40..-0.82 dB`), so near-field SR requires
multi-asset training or per-asset fine-tuning before deployment.

## Policy rule

For a mesh at projected area `A_px` and reference budget `F_ref` at a
reference scale `A_ref` meeting a frozen quality floor:

1. **Far/mid object:** estimate `F = clamp(round(F_ref * A_px / A_ref), F_min,
   F_max)` and verify the measured LOD error curve at that budget; render at
   native resolution with no SR. This is the regime where subpixel footprints
   allow large face reductions.
2. **Near object:** keep enough faces for the output silhouette/depth (SR
   cannot restore missing geometry); evaluate the tiny SR only at reduced
   internal render resolution `r` (e.g., 0.5) when the measured tiny gain over
   bicubic/FSR1 and local latency meet the frozen image and time budgets.
3. **Operator floor:** require the target output quality floor to account for
   the SR operator error; at `r=0.5` on the torus 288-face case the policy
   accepts a 1.36 dB deficit versus native only if the pixel/compute saving is
   worth that quality margin.
4. **Model constraint:** the SR model must be trained/fine-tuned for the task
   domain; the 3,060-parameter CPU model is locally runnable, but single-asset
   training does not generalize across torus/Monkey at this scale.

## Limits and next tests

All numbers are smooth grayscale CPU proxies on exposed fixtures; no
textures/materials/shadows, no Filament GPU or phone measurement, no temporal
frames, and no held-out asset for SR. Next: add anti-aliased multi-sample
metrics, a finer continuous face-budget sweep, multi-asset SR training, and a
real renderer/GPU cost comparison.

Receipts: `out/footprint-distance-policy-20261224.json`,
`out/footprint-distance-lod-monkey-20261224.json`,
`out/footprint-distance-lod-rounded-cube-v2-20261224.json`,
`out/footprint-distance-highres-sr-20261224.json`.

```powershell
python -I tools/mmtrain/analyze_footprint_distance_policy.py
```

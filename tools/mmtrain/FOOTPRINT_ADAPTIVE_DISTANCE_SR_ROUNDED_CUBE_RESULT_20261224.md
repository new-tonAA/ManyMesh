# Footprint distance LOD: rounded_cube third-asset check (2026-12-24)

**Decision.** On the exposed rounded_cube fixture (602 vertices, 1,200 faces,
meshoptimizer LockBorder ladder at actual faces
`900/750/600/450/300/224/150/112/74/56/38/28/18`), the fixed 32x32 smooth CPU
proxy gives projected areas `43.2/175.0/393.2/686.8 px^2` at frame scales
`0.25/0.5/0.75/1.0` and minimum budgets meeting `PSNR >= 30 dB` / relative
XOR `<= 5%` of `38/56/150/112` faces. The far/near face ratio is `0.339`, so
the direction of the motion (far needs fewer faces) holds, but the ramp is
not monotone at the near end (`150` at 0.75 vs `112` at 1.0) because of the
coarse discrete LOD ladder and one-sample-per-pixel silhouette aliasing. This
is a third-asset sanity check, not a universal constant.

## Results

| Frame scale | Projected px | Min budget | Footprint (px^2) | PSNR (dB) | Relative XOR |
|---:|---:|---:|---:|---:|---:|
| 0.25 | 43.2 | 38 | 1.14 | 30.77 | 0.017 |
| 0.50 | 175.0 | 56 | 3.12 | 34.02 | 0.008 |
| 0.75 | 393.2 | 150 | 2.62 | 30.18 | 0.016 |
| 1.00 | 686.8 | 112 | 6.13 | 32.85 | 0.004 |

The `0.75`/`1.0` inversion is caused by the measured image error crossing the
floor between discrete budgets and pixel-grid alignment, not by a monotone
footprint threshold. At scale 0.25, `38` faces have 1.14 px^2 mean footprint;
the same budget fails at near scales. The `75` target returned `74` faces
(and `225` returned `224`); the script records the actual counts rather than
forcing exact requested quotas.

## Scope and next gate

One exposed simple fixture, smooth grayscale CPU proxy, no materials/textures/
GPU/mobile timing; one-sample-per-pixel rendering makes low-poly silhouette
metrics sensitive to grid alignment. The next footprint evaluation should use
multi-sample anti-aliasing and a finer continuous budget sweep, and calibrate
a reference budget `F_ref` at a reference scale rather than assuming a
universal footprint constant `tau`. Receipt:
`out/footprint-distance-lod-rounded-cube-v2-20261224.json`.

```powershell
python -I tools/mmtrain/probe_footprint_distance_lod_rounded_cube.py
```

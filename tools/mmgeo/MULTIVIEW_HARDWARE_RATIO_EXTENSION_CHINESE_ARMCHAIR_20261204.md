# Multi-budget ratio extension on Chinese armchair — 2026-12-04

## Decision question

Can a coarser legal ManyMesh cut recover a useful performance point that the
matched 1,337-face screen missed?  This is a preregistered extension of the
existing armchair hardware screen, not a new hierarchy construction.  The
candidate cuts use the same 150-node DAG, boundary rules, attribute QEM, corner
seams, and normal-parity protocol; only the uniform target ratio changes.

The candidate passes only if it is non-inferior to the matched-face
meshoptimizer control on mean and worst-view PSNR, SSIM, LDR-FLIP, and
silhouette XOR, while reducing p50 offscreen GPU time by at least 5%.

## Frozen protocol

- Asset: PolyHaven `chinese_armchair`, 2,675 source triangles.
- Candidate ratios: 0.55, 0.60, and 0.65, generated in one DAG build.
- Comparator: the existing 1,337-face meshoptimizer cut.
- Reference: the same 2,675-face source mesh for every row.
- Views: the three fixed armchair eyes; 256x256 grayscale, MSAA 4x,
  three batches of 16 timestamped frames.
- Hardware: Intel Iris Xe Graphics, D3D12, driver `31.0.101.4502`.
- Normals: area-weighted reconstruction applied identically to source,
  meshoptimizer, and all ManyMesh PLYs.

## Result

| Mesh | Faces | Mean PSNR (dB) | Worst PSNR (dB) | Mean SSIM | Mean LDR-FLIP | Worst silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,337 | **39.1457** | **38.5951** | **0.996912** | 0.007875 | 0.0717% | **0.127266** |
| ManyMesh ratio 0.55 | 1,469 | 33.3993 | 33.1656 | 0.991618 | 0.011548 | 0.2579% | 0.131276 |
| ManyMesh ratio 0.60 | 1,603 | 37.9817 | 37.4254 | 0.996673 | **0.007346** | 0.0626% | 0.132865 |
| ManyMesh ratio 0.65 | 1,737 | 38.7475 | 37.6094 | 0.997197 | **0.006724** | **0.0443%** | 0.134427 |

The best coarser cut for image metrics is ratio 0.65, but it is **0.3982 dB
below** meshoptimizer in mean PSNR and **5.63% slower** in p50 GPU time.  Ratio
0.60 improves mean FLIP and worst silhouette XOR, but is **1.1640 dB below**
meshoptimizer and **4.40% slower**.  Ratio 0.55 is both lower quality and
slower.  Therefore **0/3 candidates pass** the frozen quality/cost gate.

This closes the tested uniform-ratio extension.  It does not close a new
hierarchy construction or a complete-frame tile-aware controller; those would
need a different mechanism and the same hardware protocol.  The result is an
offscreen desktop GPU measurement, not a phone result.

## Reproduction

Generate all three candidates from one build:

```sh
/root/ManyMesh-build/tools/mmgeo/mmgeo \
  /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj \
  --out /mnt/e/ManyMesh/out/armchair-cost-aware-screen-20261204-v1 \
  --mode dag --levels 10 --ratio 0.55 \
  --target-ratio-cut 0.55,0.60,0.65 --dump-format ply --write-dag 1 \
  --attribute-qem 1 --corner-seam 1 --corner-split-uv 1 --quality-gate 1 \
  --tier balanced
```

Normalize normals and run the multiview harness:

```sh
python tools/mmgeo/recompute_ply_normals.py <input.ply> <fair.ply>
python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate source=<source_fair.ply> \
  --candidate meshoptimizer=<meshopt_fair.ply> \
  --candidate mm55=<mm55_fair.ply> \
  --candidate mm60=<mm60_fair.ply> \
  --candidate mm65=<mm65_fair.ply> \
  --output hardware.json --frames 16 --batches 3
```

| Artifact | SHA-256 |
|---|---|
| Hardware receipt | `90A25DDF34455A8212D857A48CCE10E0F01B2C8B02F12771E5FB176326A4539E` |
| DAG JSON | `0A2CA78518A91076A45C5E613A792FB7C8B98C6084D5B99A19344600C330D63C` |
| Multiview harness | `CA747FD3BFF425C0EEBDC07B65BA0C7967BB523934D06C8AE40FAB7DEF14C6A9` |
| Normalization helper | `90F12B0918736A36DF94A337F56162F9EC1C18DCA4B3F31C56E8D379F77CDCDF` |


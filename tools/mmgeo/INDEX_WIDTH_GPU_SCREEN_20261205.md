# GPU index-width screen (2026-12-05)

## Question

Can an otherwise identical mesh use 16-bit index elements instead of 32-bit
elements, cutting index-buffer bandwidth without changing image quality? This
is a representation baseline for small meshes, not a new hierarchy or a
production `.mmb` change.

## Frozen protocol

- Inputs: the existing 12-bit selected-cut PLYs for `chinese_armchair` (1,337
  faces, 931 vertices) and `bronze_ray_statue` (922 faces, 695 vertices).
- The vertex buffer, index values, shader, camera, lighting, 4x MSAA, and
  raster target are identical. Only the index element type changes from
  `uint32` to `uint16`.
- Each mesh is rendered as 22,500 instances (150x150), at 256x256, from the
  three fixed calibration eyes. Each arm uses 48 timestamped frames in five
  batches on Intel Iris Xe/D3D12, driver `31.0.101.4502`.
- The `uint32` image is the reference. PSNR/SSIM/FLIP/silhouette are therefore
  equality checks, not source-quality scores.

## Result

| Asset | Index bytes | Image delta vs uint32 | GPU p50 delta | Submit/readback p50 delta |
|---|---:|---|---:|---:|
| Chinese armchair | -50.0% (16,044 to 8,022) | exact (`inf` PSNR, 1.0 SSIM, 0 FLIP, 0 silhouette XOR) | **+0.579%** (+0.1230 ms) | -2.773 ms |
| Bronze ray | -50.0% (11,064 to 5,532) | exact (`inf` PSNR, 1.0 SSIM, 0 FLIP, 0 silhouette XOR) | **-0.326%** (-0.0489 ms) | -6.553 ms |

The representation is lossless for these meshes and halves index-buffer bytes,
but the GPU deltas are inconsistent, far below the frozen 5% performance gate,
and opposite in sign across the two assets. The submit/readback numbers are
not complete-frame measurements and are not used as a performance claim.
Keep this as an exact-quality memory/bandwidth option only; it does not reopen
the SIGGRAPH method line or justify a public format change.

## Reproduction

```powershell
python -I tools/mmgeo/bench_index_width_gpu.py `
  --input out/cluster-quant-sidecar-armchair-20261204/cluster_q12.ply `
  --output out/gpu-index16-armchair-22500-20261205-long.json `
  --asset chinese_armchair_q12 --size 256 --frames 48 --batches 5 --columns 150

python -I tools/mmgeo/bench_index_width_gpu.py `
  --input out/cluster-quant-sidecar-bronze-20261215/cluster_q12.ply `
  --output out/gpu-index16-bronze-22500-20261205-long.json `
  --asset bronze_ray_q12 --size 256 --frames 48 --batches 5 --columns 150
```

| Artifact | SHA-256 |
|---|---|
| Benchmark script | `dc8734f1bec9802867bfb8b4e06729d06c8a265c44c42f623f583c2d41b24731` |
| Armchair receipt | `30f6684dc51b03d1f5fe2d176455ea495c1e7f2695ba47740f3c16e6269728fe` |
| Bronze receipt | `d1aeffd59c392799eff0398e4a344fa306f47209b7646a521955edc9ebf5b1e2a` |


# Iris Xe hardware quality/cost curve

This is a strong-baseline negative control for the quality-constrained
selector. It compares legal ManyMesh DAG cuts with whole-mesh meshoptimizer at
the same face counts on the local Intel Iris Xe/D3D12 adapter.

## Protocol

- One pirate development asset, one fixed camera from the existing WGPU
  offscreen harness, 256x256 grayscale render.
- Three batches of 16 timestamped MSAA GPU samples per mesh; report p50 and p95.
- `meshopt_simplify.cjs` uses the pinned meshoptimizer JavaScript module with
  `LockBorder` and the exact target face count.
- Quality is measured against the full 5,010-face source with PSNR, SSIM,
  achromatic LDR-FLIP, and silhouette XOR.
- The hardware adapter is `Intel(R) Iris(R) Xe Graphics`, D3D12, driver
  `31.0.101.4502`.

## Result

| Faces | Arm | GPU p50 (ms) | PSNR (dB) | SSIM | LDR-FLIP | Silhouette XOR |
|---:|---|---:|---:|---:|---:|---:|
| 3,034 | ManyMesh screen-error 8 px | 0.0452 | 36.7838 | 0.993914 | 0.008620 | 0.1282% |
| 3,034 | meshoptimizer | 0.0475 | **46.4797** | **0.999253** | **0.001488** | **0.0046%** |
| 2,756 | ManyMesh ratio 0.55 | 0.0483 | 32.2462 | 0.985900 | 0.014145 | 0.3265% |
| 2,756 | meshoptimizer | 0.0512 | **45.2499** | **0.998813** | **0.002460** | **0.0107%** |
| 3,006 | ManyMesh ratio 0.60 | 0.0544 | 33.6466 | 0.990334 | 0.011583 | 0.2136% |
| 3,006 | meshoptimizer | **0.0450** | **46.4598** | **0.999252** | **0.001494** | **0.0046%** |

The ManyMesh cuts are not eligible under the fixed quality floor. The small
GPU-time differences at 3,034 and 2,756 faces do not compensate for 9.7–13.0
dB lower PSNR and substantially worse FLIP. At 3,006 faces ManyMesh is slower
as well. This closes the tested threshold/ratio variant against the strong
baseline; it is not evidence that every future cost-aware selector fails.

## Limits

This is one asset, one camera, and a 256x256 desktop raster pass. It is not a
held-out study, complete-frame-time measurement, power measurement, or phone
result. The selector hypothesis remains open only for a new method that can
produce a quality-preserving cost reduction on untouched assets.

## Reproduction and hashes

```powershell
python tools/mmgeo/bench_quality_curve_gpu.py `
  --candidate source=out/selector-threshold-cuts-20261204/source.ply `
  --candidate mmgeo_px8=out/selector-threshold-cuts-20261204/selected_px_8.ply `
  --candidate meshopt_3034=out/selector-threshold-cuts-20261204/meshopt_3034.ply `
  --candidate mmgeo_ratio055=out/selector-threshold-cuts-20261204/selected_ratio_0.55.ply `
  --candidate meshopt_2756=out/selector-threshold-cuts-20261204/meshopt_2756.ply `
  --output out/selector-threshold-cuts-20261204/hardware_curve_with_meshopt.json
```

| Artifact | SHA-256 |
|---|---|
| Hardware benchmark script | `b27ed35694dda31613ab287a448011ddf1bb41aac486dbf07edf288bb66f91db` |
| Hardware receipt | `4ebe28a69206aad3939798c9a999c7d6c95498fcacde4fd9354f58b01283a56d` |
| Pinned meshoptimizer wrapper | `074f04627ad00372403c98a20ac306626a162f474cc27e5a97806cbc76e03136` |


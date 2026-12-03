# Index-cache reorder screen — 2026-12-04

## Question

Can the project lower GPU cost without changing geometry or image quality by
applying meshoptimizer's triangle vertex-cache reorder to an existing
quality-competitive cut? This is an engineering control, not a proposed
SIGGRAPH method. A useful result would require a repeatable GPU-time decrease
with byte-identical quality metrics and no topology change.

## Protocol

- Asset: CC-BY-4.0 Khronos GlassBrokenWindow development asset.
- Geometry: the same 491-face meshoptimizer cut before and after reorder;
  vertex-fetch remapping compacts only referenced vertices.
- Adapter: Intel(R) Iris(R) Xe Graphics, D3D12, driver `31.0.101.4502`.
- Three fixed eyes, 256×256 grayscale MSAA4, five batches of 32 timestamped
  frames per mesh.
- Quality: source-relative PSNR, SSIM, achromatic LDR-FLIP, silhouette XOR.

## Result

| Mesh | Faces | p50 GPU (ms) | p95 GPU (ms) | Mean PSNR | Mean SSIM | Mean FLIP |
|---|---:|---:|---:|---:|---:|---:|
| Original meshoptimizer cut | 491 | **0.099375** | **0.102240** | 41.2896 dB | 0.995433 | 0.003526 |
| Cache-reordered cut | 491 | 0.100104 | 0.102656 | 41.2896 dB | 0.995433 | 0.003526 |

The reorder is **0.73% slower** at p50 and 0.41% slower at p95. All quality
metrics are exactly equal, as expected, but there is no performance gain.
The short 3×16 screen showed the same direction (+0.15%); the longer screen
therefore closes this index-only route on this asset and adapter.

## Reproduction

```powershell
node tools/mmgeo/meshopt_reorder_indices.cjs `
  out/khronos-glass-multiview-20261204/meshopt_491_indices.json `
  out/khronos-glass-multiview-20261204/meshopt_491_reordered_indices.json
python tools/mmgeo/reorder_ply_indices.py `
  out/khronos-glass-multiview-20261204/meshopt_491_fair.ply `
  out/khronos-glass-multiview-20261204/meshopt_491_reordered_indices.json `
  out/khronos-glass-multiview-20261204/meshopt_491_reordered.ply
python tools/mmgeo/bench_multiview_quality_floor_gpu.py `
  --candidate source=out/khronos-glass-multiview-20261204/source.ply `
  --candidate meshopt=out/khronos-glass-multiview-20261204/meshopt_491_fair.ply `
  --candidate reordered=out/khronos-glass-multiview-20261204/meshopt_491_reordered.ply `
  --output out/khronos-glass-multiview-20261204/reorder_hardware_long.json `
  --frames 32 --batches 5
```

| Artifact | SHA-256 |
|---|---|
| Reorder module | `970EEDBBDBE959990177EEDCC7EE1B13A75D04B7AB8C09697EB9BC5538D74A55` |
| PLY reorder script | `D2BDB3A55DC10E7C4CD2F4DDD13EDEF09E86E4142A9D10E955A64324C55CD825` |
| Reordered PLY | `FA0CE58ADE20A47FCAB854385C5A0185B863931DEF452050BD21EF1C2D15DD1F` |
| Long hardware receipt | `7A0BD8FBC777CAECD9A324DF808E31F66CE4DE1A25CDCB25229945452B42A635` |

## Decision

Close index-cache reorder as a contribution candidate. The remaining active
question must change hierarchy construction, batching, or the measured cost
model; it cannot be another local reorder or threshold tweak.

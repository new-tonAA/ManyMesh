# Vertex-fetch layout screen (2026-12-05)

This is a zero-quality-loss engineering control, not a new simplification
algorithm. The tracked meshoptimizer 0.18 vertex-fetch remap was applied to
renderer PLYs: referenced vertices are reordered and unreferenced vertices are
removed, while indices, positions, normals, UVs, materials, and submesh IDs
remain unchanged.

## Frozen hardware check

- Hardware: Intel Iris Xe, D3D12 driver `31.0.101.4502`.
- Raster: 256x256, 4x MSAA, three fixed eyes, 16 frames, five timing batches.
- Metrics: mean PSNR, SSIM, LDR-FLIP, silhouette XOR, and p50 GPU pass time.
- The first candidate in each receipt is the original source reference; CPU
  remap time and upload are not included in GPU timestamps.

## Results

### Chinese armchair, 1,336-face stock cut

The unoptimized level file retained the 1,451-entry source vertex table even
though only 777 vertices were referenced. Vertex-fetch remap reduced the PLY
from 74,802 B to 53,233 B (28.835%) and preserved every reported image metric.
It did not reduce GPU time: p50 changed from 0.132292 ms to 0.132552 ms
(0.20% slower, within this screen's noise).

The boundary-preserve level had the same exporter artifact: 1,451 entries but
786 referenced vertices. Remapping reduced 74,823 B to 53,542 B (28.442%),
preserved the image exactly, and changed p50 from 0.136198 ms to 0.136667 ms
(0.34% slower).

| Arm | Faces | Vertices before/after | Bytes before/after | Mean PSNR | Mean SSIM | Mean FLIP | p50 before/after ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Stock | 1,336 | 1,451 / 777 | 74,802 / 53,233 | 36.1505 / 36.1505 | 0.993596 / 0.993596 | 0.011269 / 0.011269 | 0.132292 / 0.132552 |
| Boundary-preserve | 1,337 | 1,451 / 786 | 74,823 / 53,542 | 38.3763 / 38.3763 | 0.995982 / 0.995982 | 0.008781 / 0.008781 | 0.136198 / 0.136667 |

### Chinese cabinet, 7,834-face stock cut

The canonical meshoptimizer PLY already had every one of its 7,215 vertices
referenced. Vertex-fetch remap left its 395,708 B payload unchanged and
preserved the complete three-view image metrics. The p50 GPU pass changed from
0.164167 ms to 0.164323 ms (0.095% slower).

## Decision

This closes vertex-fetch layout as a standalone GPU-performance method for the
current assets. It can still be used as a lossless export hygiene step when a
research PLY carries unused source vertices, but that byte reduction is an
export/residency correction, not a frame-time or mobile result. The canonical
meshoptimizer cuts already have compact vertex tables, and the Iris Xe timing
shows no repeatable GPU win. It does not reopen the closed hierarchy branches
or create a SIGGRAPH contribution.

## Reproduction

```powershell
node tools/mmgeo/optimize_vertex_fetch_ply.js `
  --input out/armchair-official-clod-20261204/level-1.ply `
  --output out/armchair-official-clod-20261204/level-1-vfetch.ply

python tools/mmgeo/bench_multiview_quality_floor_gpu.py `
  --asset chinese_armchair_vfetch --device "Iris(R) Xe" --backend D3D12 `
  --candidate source=out/armchair-quality-frontier-20261210/source_fair.ply `
  --candidate stock=out/armchair-official-clod-20261204/level-1.ply `
  --candidate stock_vfetch=out/armchair-official-clod-20261204/level-1-vfetch.ply `
  --candidate boundary=out/clusterlod-boundary-screen-20261214/p8/level-1.ply `
  --candidate boundary_vfetch=out/clusterlod-boundary-screen-20261214/p8/level-1-vfetch.ply `
  --output out/clusterlod-boundary-screen-20261214/p8/vfetch-hardware.json `
  --size 256 --frames 16 --batches 5
```

The same command was repeated for the cabinet stock cut using
`out/chinese-cabinet-frontier-20261212/vfetch-hardware.json`.

| Artifact | SHA-256 |
|---|---|
| Remap script | `DB2B0396BB020900C981C2942D2F95FE0D5C596CDA78BEA6A31B8B3A44193E0D` |
| Armchair hardware receipt | `FFC52ED4683FDE76DCD86846693EB24243A06F85F38ABD5F93CC612D1364BF93` |
| Cabinet hardware receipt | `FC30A5B072648E06C835324F39D49CFA850BCA3216EA6773A550AC166507F5A8` |
| Stock armchair remapped PLY | `709E7D8EAC564B7FC523D975C75F90FAE2C56E5EAEF5D65F0BB3D6B54A3A8729` |
| Boundary armchair remapped PLY | `8ADC257C7C24E0AE70597912E6CE1687E79A2DEDF944F8E7AFA8EE0B1E11E68F` |
| Cabinet remapped PLY | `871551853C72201B1CC9D7F11207A0BBCBB0E1BB5E048CE415830DE1486CE7A8` |

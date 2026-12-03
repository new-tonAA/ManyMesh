# Cross-asset multi-view hardware screen — 2026-12-04

## Purpose and eligibility

This screen checks whether the multi-view hardware receipt behaves the same
outside the pirate calibration mesh. It uses the CC-BY-4.0 Khronos
`GlassBrokenWindow` asset (source OBJ receipt: 987 triangles) and compares the
current ManyMesh DAG cut with a same-face pinned meshoptimizer cut. The asset
has appeared in earlier repository development screens, so this is **cross-
asset development evidence, not held-out confirmation**.

- Adapter: Intel(R) Iris(R) Xe Graphics, D3D12, driver `31.0.101.4502`.
- Raster: 256×256 grayscale MSAA4, three batches of 16 timestamped frames.
- Eyes: the three fixed views used by the multi-view calibration harness.
- Reference: the 987-face source OBJ converted to a renderer PLY with
  area-weighted vertex normals.
- Both reduced meshes: exactly 487 faces; topology eligibility was checked
  before scoring. The meshoptimizer target was reachable exactly.

## Result

| Mesh | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Worst FLIP | Worst silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| ManyMesh DAG cut | 487 | 21.9016 dB | 21.5439 dB | 0.964348 | 0.044698 | 0.0443% | 0.10339 |
| meshoptimizer | 487 | **34.5761 dB** | **33.7716 dB** | **0.991499** | **0.007400** | **0.0656%** | 0.10138 |

The ManyMesh cut loses 12.67 dB mean PSNR and 12.23 dB at the worst view,
while also being slightly slower. It therefore fails the fixed quality floor;
the result does not support a contribution claim and is not evidence about
phones or complete-frame time. The silhouette XOR ordering is mixed here, so
the quality decision is based on the preregistered full metric bundle rather
than a contour-only story.

## Reproduction and hashes

The source OBJ and CC-BY receipt are retained under
`out/khronos-curated-screen-20261123/GlassBrokenWindow/`. The generated
artifacts are ignored build outputs:

```powershell
python tools/mmgeo/obj_to_render_ply.py `
  out/khronos-curated-screen-20261123/GlassBrokenWindow/geometry.obj `
  out/khronos-glass-multiview-20261204/source.ply
python tools/mmgeo/bench_multiview_quality_floor_gpu.py `
  --candidate source=out/khronos-glass-multiview-20261204/source.ply `
  --candidate mmgeo=out/khronos-glass-multiview-20261204/mmgeo.ply `
  --candidate meshopt=out/khronos-glass-multiview-20261204/meshopt.ply `
  --output out/khronos-glass-multiview-20261204/multiview_hardware.json
```

| Artifact | SHA-256 |
|---|---|
| Source OBJ | `0E89C18F6C9C760C3AB8F7AD7487B912C253C4B2AD415EA1B0475FA1E54F7101` |
| Source PLY | `A37066B873C86DD5EF3F1646B45BA5C9770B50429EF03434EAD4C43DB29EEBD8` |
| ManyMesh PLY | `0EC79C0270ED6A9BC8A1A4ABC9DF0D8ED51CB9A422BD086B05098C9DD82F74BE` |
| meshoptimizer PLY | `0E32AA8A7AA7730C0F3E7157C5C2DD71B51D584B0DD63274D63113B39A47A939` |
| Hardware receipt | `266508CEEB2533CB32151A581E95F9C10361346922AAD69FBA29ED831DA8A7B2` |
| OBJ-to-PLY converter | `32AE989FB8E9BEA981B4FA8E4EE3E6F34CF9FE2AD10327AF0804791E0CD1081D` |

## Decision

This closes the existing ManyMesh DAG/ratio implementation on a second asset
under the multi-view hardware protocol. It does **not** close the new
worst-view selector in general, because no per-node measured quality/cost
receipt has been constructed for this asset. The next experiment must either
produce such a receipt from a genuinely new hierarchy construction or stop
the SIGGRAPH method claim and preserve the benchmark as a negative result.

# Cross-asset multi-view hardware screen — 2026-12-04

## Purpose and eligibility

This screen checks whether the multi-view hardware receipt behaves the same
outside the pirate calibration mesh. It uses the CC-BY-4.0 Khronos
`GlassBrokenWindow` asset (source OBJ receipt: 987 triangles) and compares the
current ManyMesh DAG cut with a same-face pinned meshoptimizer cut. The asset
has appeared in earlier repository development screens, so this is **cross-
asset development evidence, not held-out confirmation**.

The first attempted receipt used the existing position-only adapter, which
filled normals with zeroes. That receipt is invalid for a lit hardware render
and is excluded. Both reduced meshes were rewritten with the same
area-weighted vertex-normal procedure before the result below.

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
| ManyMesh DAG cut | 487 | 38.8077 dB | 38.7110 dB | 0.994820 | 0.004952 | 0.0412% | 0.10263 |
| meshoptimizer | 487 | **41.2896 dB** | **40.5227 dB** | **0.995433** | **0.004037** | **0.0534%** | 0.10047 |

With matched normals, the ManyMesh cut trails meshoptimizer by 2.48 dB mean
and 1.81 dB at the worst view, while its GPU p50 is 2.15% slower. It therefore
still fails the fixed quality floor, although the earlier zero-normal result
must not be used. The silhouette XOR ordering is mixed here, so the quality
decision is based on the preregistered full metric bundle rather than a
contour-only story. This is not evidence about phones or complete-frame time.

As a targeted recheck of the historical CPU exception, the retained
`selected_ratio_0.5` cut was also scored at its exact 491 faces. With the same
normal parity, it reached 38.5814 dB mean / 38.1841 dB worst PSNR versus
meshoptimizer's 41.2896 dB mean / 40.5227 dB worst, and was 0.49% slower in
GPU p50. The earlier narrow CPU win therefore does not transfer to this
hardware multi-view protocol.

## Reproduction and hashes

The source OBJ and CC-BY receipt are retained under
`out/khronos-curated-screen-20261123/GlassBrokenWindow/`. The generated
artifacts are ignored build outputs:

```powershell
python tools/mmgeo/obj_to_render_ply.py `
  out/khronos-curated-screen-20261123/GlassBrokenWindow/geometry.obj `
  out/khronos-glass-multiview-20261204/source.ply
python tools/mmtrain/adapt_position_ply.py `
  --input out/khronos-glass-multiview-20261204/selected.ply `
  --output out/khronos-glass-multiview-20261204/mmgeo.ply `
  --receipt out/khronos-glass-multiview-20261204/mmgeo_adapter.json
python tools/mmgeo/recompute_ply_normals.py `
  out/khronos-glass-multiview-20261204/mmgeo.ply `
  out/khronos-glass-multiview-20261204/mmgeo_fair.ply
python tools/mmgeo/recompute_ply_normals.py `
  out/khronos-glass-multiview-20261204/meshopt.ply `
  out/khronos-glass-multiview-20261204/meshopt_fair.ply
python tools/mmgeo/bench_multiview_quality_floor_gpu.py `
  --candidate source=out/khronos-glass-multiview-20261204/source.ply `
  --candidate mmgeo=out/khronos-glass-multiview-20261204/mmgeo_fair.ply `
  --candidate meshopt=out/khronos-glass-multiview-20261204/meshopt_fair.ply `
  --output out/khronos-glass-multiview-20261204/multiview_hardware_fair.json
```

| Artifact | SHA-256 |
|---|---|
| Source OBJ | `0E89C18F6C9C760C3AB8F7AD7487B912C253C4B2AD415EA1B0475FA1E54F7101` |
| Source PLY | `A37066B873C86DD5EF3F1646B45BA5C9770B50429EF03434EAD4C43DB29EEBD8` |
| ManyMesh PLY with matched normals | `DD65AD71C6FA2A65C0E219CB8050B1615EAD8E8266BFE2DD33FA26AF3F45AF61` |
| meshoptimizer PLY with matched normals | `2C0C77E2CD8F996DB078C452B420EC22133ACECEC764032D59B0D66346996F11` |
| Hardware receipt | `945F0B346C3EB85DC9FBF5102A9EB98128ACA98BD90143BFC206BD4B4A022756` |
| 491-face recheck receipt | `FE0E82A162D5774E4C06D42C70AFF01A893CC09A30036237C520E47C56DB1419` |
| OBJ-to-PLY converter | `32AE989FB8E9BEA981B4FA8E4EE3E6F34CF9FE2AD10327AF0804791E0CD1081D` |
| Normal recomputation script | `E7064CB751A3DD864000D48D6558BE739D53B0F617E33192CCF18118F3957926` |

## Decision

This closes the existing ManyMesh DAG/ratio implementation on a second asset
under the multi-view hardware protocol. It does **not** close the new
worst-view selector in general, because no per-node measured quality/cost
receipt has been constructed for this asset. The next experiment must either
produce such a receipt from a genuinely new hierarchy construction or stop
the SIGGRAPH method claim and preserve the benchmark as a negative result.

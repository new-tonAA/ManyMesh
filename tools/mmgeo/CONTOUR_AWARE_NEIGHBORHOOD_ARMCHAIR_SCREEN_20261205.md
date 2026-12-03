# Contour-aware cut neighborhood screen - Chinese armchair - 2026-12-05

## Decision question

Does a single legal node replacement around the contour-aware exact-budget cut
recover a matched-face quality/cost win without rebuilding the hierarchy? The
screen forces each of the 150 nodes in the saved DAG once, preserves all other
stored choices and boundaries, and measures every resulting whole-scene mesh
directly. The losses are not treated as additive per-node values.

## Frozen protocol

- Asset: PolyHaven `chinese_armchair`, source OBJ SHA-256
  `31ed6ab5cfe394f7607e8a19abc37764514c1a3abfbbd2ac54b080d64d26cd23`.
- DAG and stored contour cut: the saved 128/128, `dag-group=8` graph used by
  the contour-aware screen. The stored cut and meshoptimizer control both have
  1,337 faces.
- Views: the three fixed armchair eyes at 256x256, 45-degree field of view; 4x
  MSAA; three batches of 16 timestamped samples.
- Hardware: Intel Iris Xe, D3D12, driver `31.0.101.4502`.
- Gate: exact 1,337 faces, no worse mean or worst-view PSNR, SSIM, LDR-FLIP,
  or silhouette XOR than meshoptimizer, and at least 5% lower GPU-pass p50.

## Eligibility and result

The 150 forced outputs span 1,173-1,429 faces. Only 31 are exactly 1,337
faces; all 31 have the same normalized geometry SHA
`2891839b83687da6a917f3f70af2e27169b675f8e15464c3d53b2103ea6e3b3d`, so the
single-node neighborhood contains no distinct matched-face alternative. The
other 119 outputs are budget-ineligible and are excluded from quality ranking.

| Arm | Eligible rows | Unique eligible meshes | Mean PSNR | Mean LDR-FLIP | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|
| meshoptimizer | 1 control | 1 | 39.1457 dB | 0.0078751 | 0.127057 |
| contour cut / all 31 eligible rows | 31 | 1 | 38.4901 dB | 0.0043452 | 0.131979-0.134505 |

The exact-budget neighborhood therefore has **0/31 quality passes** and
**0/31 full quality-plus-5%-cost passes**. The contour geometry is 0.6556 dB
below meshoptimizer in mean PSNR; its lower FLIP does not compensate for the
PSNR, SSIM, silhouette, and cost failures. The 119 ineligible outputs are not
quality wins or losses at this budget.

## Decision and limits

Close local single-node selection around the contour-aware cut. Re-running
selector weights on this fixed DAG is not justified: the only matched-face
geometry is the already-screened contour cut, and every distinct forced output
misses the declared face budget. This result does not close a new hierarchy
construction, a context-aware multi-node rebuild, a measured tile-aware cost
model, or a phone/complete-frame study.

## Reproduction and receipts

```powershell
python tools/mmgeo/export_forced_node_cuts.py `
  --graph out/contour-aware-armchair-neighborhood-20261205/contour_graph.json `
  --mmb out/selector-chinese-armchair-20261205/lod_graph.mmb `
  --source-obj out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj `
  --out out/contour-aware-armchair-neighborhood-20261205
```

Normalize `source_fair.ply`, `meshopt_fair.ply`, and every `forced_*.ply` with
`recompute_ply_normals.py`, then pass all normalized candidates to
`bench_multiview_quality_floor_gpu.py` using the three eyes from the contour
screen. The raw hardware receipt is an ignored build artifact.

| Artifact | SHA-256 |
|---|---|
| `export_forced_node_cuts.py` | `0e754fe10c7266265061a12e8b855ed28c8a46139dd8d3ce6dd3aeb8085cffee` |
| Hardware JSON receipt | `546de3807656212e81d3adaf7cbafd712c57a3574095e61c14a39042963628de` |
| Meshoptimizer normalized PLY | `8eaa227f9b50d8972389cd4f2c816047d9d7578f2a0f0bb9564535d162f9ae18` |


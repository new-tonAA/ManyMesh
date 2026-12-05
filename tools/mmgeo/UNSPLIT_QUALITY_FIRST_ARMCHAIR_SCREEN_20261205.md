# Unsplit chart plus quality-first screen (2026-12-05)

## Decision

**Closed.** Enabling the research-only `quality-first` objective on the
cross-chart hierarchy gives a small local image improvement, but it remains
well below the matched meshoptimizer control and is slower. The combination is
not a SIGGRAPH method and does not change the active branch.

## Frozen comparison

- Asset: PolyHaven `chinese_armchair`, original 2,675-triangle source.
- Builder: `mmgeo --mode dag --levels 10 --ratio 0.55`, 128/128 clusters,
  `dag-group=8`, balanced tier, exact 1,337-face target, area-weighted normals.
- Candidate: `splitCharts=0`, attribute QEM and corner seam enabled, with
  `quality-first=1`.
- Control: the same-face meshoptimizer v1.3 cut from the normal-parity screen.
- Raster: 256x256 grayscale, 4x MSAA, three fixed eyes, 16 frames and three
  timing batches.
- Hardware: Intel Iris Xe Graphics, D3D12, driver `31.0.101.4502`.
- Gate: non-inferior PSNR, SSIM, LDR-FLIP and silhouette XOR, plus at least 5%
  lower GPU p50 than meshoptimizer.

## Result

| candidate | faces | mean PSNR (dB) | mean SSIM | mean LDR-FLIP | mean silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,337 | 39.145732 | 0.9969118 | 0.0078751 | 0.0005391 | 0.127135 |
| unsplit + quality-first | 1,337 | 37.501375 | 0.9945231 | 0.0093791 | 0.0015004 | 0.132891 |

Relative to meshoptimizer, the candidate loses **1.644358 dB**, loses
0.0023888 SSIM, increases LDR-FLIP by 0.0015040, increases silhouette XOR by
0.0009613, and is **4.53% slower**. It fails every quality metric and the 5%
cost gate. The graph remains 81 nodes / 7 levels / 1 root, so the objective
changes candidate ranking without creating a new hierarchy geometry.

## Reproduction

Build with the D-drive WSL distro:

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /bin/bash -lc `
  '/root/ManyMesh-build/tools/mmgeo/mmgeo `
  /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj `
  --out /mnt/e/ManyMesh/out/armchair-unsplit-qualityfirst-20261205 `
  --mode dag --levels 10 --ratio 0.55 --target-ratio-cut 0.55 `
  --cluster-verts 128 --cluster-tris 128 --dag-group 8 --tier balanced `
  --split-charts 0 --attribute-qem 1 --corner-seam 1 --quality-first 1 `
  --quality-gate 1 --dump-format ply --write-dag 1 --write-json 1 --dump-obj 1'
```

Normalize the selected PLY with `tools/mmgeo/recompute_ply_normals.py`, then
run `tools/mmgeo/bench_multiview_quality_floor_gpu.py` with the fair source,
the fair meshoptimizer control, and `selected_fair.ply` as candidates.

| artifact | SHA-256 |
|---|---|
| DAG JSON | `1e8c201ce1288d0f048dd03d25979f3d695731324dbb4e6d8ca70fe759618f96` |
| DAG MMB | `8a8317e9c1d81ecd27ac8bc6544c1628aba3dd49181198d88dd9eef54765bbab` |
| normalized candidate PLY | `81ea70621181db85bb831e7304713579d7f4296648f1e202c804531aac8d3c1b` |
| hardware receipt | `3e171751d6c5a7cae63841afe835a04af64f49516eb4f10cf7a936643dd5de01` |

This is one reused desktop development asset and an offscreen GPU-pass
measurement. It is not held-out, complete-frame, phone, or user-preference
evidence.

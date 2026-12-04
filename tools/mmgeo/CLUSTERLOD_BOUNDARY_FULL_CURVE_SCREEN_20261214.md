# Boundary-preserve full-level quality/cost curve (2026-12-14)

This is a follow-up to the boundary-preserve ClusterLOD screen. The earlier
report measured only the 1,337-face level. Here every exported level from the
same frozen research hierarchy is rendered beside the corresponding unmodified
meshoptimizer v1.3 level. This is still development evidence on
`chinese_armchair`; it is not held-out or mobile evidence.

## Frozen comparison

- Source: PolyHaven `chinese_armchair`, 2,675 source triangles, original source
  reference with the same area-weighted normal conversion.
- Candidate: partition size 8, disjoint groups, boundary-preserve triangles;
  levels 0--7. Levels 5--7 are byte-identical 132-face outputs.
- Control: unmodified meshoptimizer v1.3 levels 0--5. Levels 1--4 are within
  one face of the boundary candidate and are the near-face comparison rows.
- Hardware: Intel Iris Xe, D3D12 driver `31.0.101.4502`; 256x256, 4x MSAA,
  three fixed eyes, 16 frames, and three timing batches.
- Metrics: mean PSNR/SSIM/LDR-FLIP/silhouette XOR over the three views and p50
  GPU pass time. This harness does not measure complete frame time, CPU
  selection, upload, power, or phone performance.

## Results

| Level | Boundary faces | Stock faces | Boundary p50 ms | Stock p50 ms | Boundary PSNR dB | Stock PSNR dB | Boundary SSIM | Stock SSIM | Boundary FLIP | Stock FLIP |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1,337 | 1,336 | 0.13469 | 0.13250 | 38.3763 | 36.1505 | 0.995982 | 0.993596 | 0.008781 | 0.011269 |
| 2 | 667 | 668 | 0.12523 | 0.12760 | 30.8308 | 31.6083 | 0.981895 | 0.984740 | 0.022252 | 0.017165 |
| 3 | 332 | 333 | 0.11518 | 0.11641 | 22.9067 | 23.9085 | 0.936308 | 0.954944 | 0.053065 | 0.042679 |
| 4 | 164 | 163 | 0.10130 | 0.10891 | 17.3328 | 20.3438 | 0.874211 | 0.914737 | 0.088809 | 0.062304 |

Level 0 is a source-equivalence sanity row, not a quality ranking: both meshes
contain all source triangles, but their serialized normal details produce tiny
nonzero image differences. Level 5 is not eligible for a matched-budget claim
because the boundary output has 132 faces while stock has 79.

The curve has no quality-preserving cost win. At the only quality-improving
near-face row (level 1), boundary-preserve gains 2.23 dB and lowers FLIP, but
is 1.65% slower, missing the preregistered 5% cost margin. At levels 2--4 it
is 1.05--6.98% faster, but loses at least one reported image metric; level 4's
6.98% speed reduction comes with a 3.01 dB PSNR loss, 0.0405 SSIM loss, and
0.0265 higher FLIP. The construction therefore does not enter the active
quality-floor Pareto frontier.

## Reproduction

The boundary OBJ levels were converted with the tracked normalizing converter,
then all candidates were captured in one invocation so their adapter, views,
MSAA, frame count, and batches were identical:

```powershell
$root = "out/clusterlod-boundary-screen-20261214/p8"
Get-ChildItem $root -Filter "level-*.obj" | ForEach-Object {
  python tools/mmgeo/obj_to_render_ply.py $_.FullName (Join-Path $root ($_.BaseName + ".ply"))
}

python tools/mmgeo/bench_multiview_quality_floor_gpu.py `
  --asset chinese_armchair_boundary_curve --device "Iris(R) Xe" --backend D3D12 `
  --candidate source=out/armchair-quality-frontier-20261210/source_fair.ply `
  --candidate boundary_l0=$root/level-0.ply `
  --candidate boundary_l1=$root/level-1.ply `
  --candidate boundary_l2=$root/level-2.ply `
  --candidate boundary_l3=$root/level-3.ply `
  --candidate boundary_l4=$root/level-4.ply `
  --candidate boundary_l5=$root/level-5.ply `
  --candidate boundary_l6=$root/level-6.ply `
  --candidate boundary_l7=$root/level-7.ply `
  --candidate stock_l0=out/armchair-official-clod-20261204/level-0.ply `
  --candidate stock_l1=out/armchair-official-clod-20261204/level-1.ply `
  --candidate stock_l2=out/armchair-official-clod-20261204/level-2.ply `
  --candidate stock_l3=out/armchair-official-clod-20261204/level-3.ply `
  --candidate stock_l4=out/armchair-official-clod-20261204/level-4.ply `
  --candidate stock_l5=out/armchair-official-clod-20261204/level-5.ply `
  --output $root/full-hardware-curve.json --size 256 --frames 16 --batches 3
```

| Artifact | SHA-256 |
|---|---|
| Hardware receipt | `7BB5F530B93AB5D052E93732F82169F463ACA43C8032066EA3826E431F3EEFCB` |
| GPU harness | `657D1E553766DA7D55060BCE5D9F4F1BC255D35A99F895DF4634F7159E77DD5F` |
| OBJ-to-PLY converter | `32AE989FB8E9BEA981B4FA8E4EE3E6F34CF9FE2AD10327AF0804791E0CD1081D` |
| Boundary level 1 PLY | `A7F9A7ECDB781334CC278D5F0D7332B92324A94F86C5DBCB4A12CFC565A8B187` |
| Stock level 1 PLY | `F3B3934E88821CCC0DF5EFD9203393B75F0D7F6428E42B9FBDC6493D16EB5653` |

This closes the full-level boundary-preserve curve, not every possible new
hierarchy objective. The next candidate would have to change the construction
objective or representation and be preregistered against the same stock
control; another boundary, partition, or ratio toggle is not justified.

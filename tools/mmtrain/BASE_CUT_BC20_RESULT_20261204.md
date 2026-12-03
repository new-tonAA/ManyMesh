# BC-20: lower-budget boundary-locked v1.3 control

This screen asks whether the BC-18/19 global simplification control can trade
away a small number of triangles while preserving the quality of the original
stock cluster cut.  The source ownership, shared-position pins, physical
boundaries, and meshoptimizer v1.3 worker are fixed.  For each budget, the
whole source is simplified once with shared positions pinned; the resulting
faces are recovered into the original groups.  An unpinned whole-mesh solve at
the same budget is a strong deterministic control, not a ManyMesh method.

The predeclared pass condition was: lower face count, no worse than stock by
0.10 dB mean or worst-view PSNR, no worse by 0.0001 LDR-FLIP or silhouette
fraction, no worse by 0.001 SSIM, and at least 5% lower GPU-pass p50.  This is a
development screen on one reused asset, not a held-out result.

## Result

The boundary-locked arm failed at both lower budgets.  The unrestricted
whole-mesh control shows that the small quality-cost trade is available to
meshoptimizer itself, not to the boundary-constrained ManyMesh construction.

| Arm | Faces | Mean PSNR (dB) | Worst PSNR | Mean SSIM | Mean FLIP | Worst silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Stock cluster cut | 6,204 | 35.8335 | 35.5227 | 0.983990 | 0.0122741 | 0.03204% | 0.20060 |
| Locked, 6,168 faces | 6,168 | 35.6375 | 35.2259 | 0.983371 | 0.0120856 | 0.02747% | 0.20617 |
| Whole mesh, 6,168 faces | 6,168 | 35.8424 | 35.5058 | 0.983288 | 0.0121881 | 0.03052% | 0.19018 |
| Locked, 6,048 faces | 6,048 | 35.4584 | 34.9414 | 0.982825 | 0.0123194 | 0.03204% | 0.20773 |
| Whole mesh, 6,048 faces | 6,048 | 35.7226 | 35.4960 | 0.983052 | 0.0123802 | 0.03357% | 0.18034 |

At 6,168 faces (0.58% fewer than stock), the locked arm loses 0.1960 dB
mean PSNR and is 2.78% slower.  At 6,048 faces (2.51% fewer), it loses
0.3751 dB and is 3.51% slower.  The whole-mesh control is faster and remains
close in this one view set, but it violates the fixed group-interface premise;
it is therefore evidence about the strong baseline, not evidence for ManyMesh.

The 6,048-face locked solve also failed the geometry preflight at a larger
reduction because the resulting cut became non-manifold; that infeasible arm
was not scored or ranked.

## Measurement scope

- Asset: `rock_09`, source 12,416 faces, stock cluster cut 6,204 faces.
- Adapter: Intel Iris Xe Graphics, D3D12, driver `31.0.101.4502`.
- Raster: 256x256 grayscale, MSAA4, three camera eyes, three batches of 16
  timestamped GPU samples.
- Metrics: PSNR, SSIM, achromatic LDR-FLIP, silhouette XOR, and GPU-pass p50.
- This is a reused development asset and a partial offscreen GPU pass.  It is
  not held-out evidence, complete-frame time, power, or a phone measurement.

## Decision

Close **lower-budget boundary-locked global v1.3** under this protocol.  A
future candidate must change the geometry-generation mechanism, not only lower
the target of the existing solver, and must beat the unmodified stock control
on untouched assets under the complete quality-and-cost gate.

## Reproduction

```powershell
python tools/mmtrain/probe_v13_budget_tradeoff.py `
  --asset rock_09 --steps-below 4 `
  --out out/probe-v13-budget-rock-20261204-s4
python tools/mmgeo/obj_to_render_ply.py `
  out/polyhaven-matched-face-20261124/rock_09/exports/reference.obj `
  out/probe-v13-budget-rock-20261204-s4/reference.ply
python tools/mmgeo/obj_to_render_ply.py `
  out/base-cut-bc16-clusterlod-corrected-20261203/rock_09/clusterlod_v13.obj `
  out/probe-v13-budget-rock-20261204-s4/stock.ply
python tools/mmgeo/obj_to_render_ply.py `
  out/probe-v13-budget-rock-20261204-s4/global_locked.obj `
  out/probe-v13-budget-rock-20261204-s4/global_locked.ply
python tools/mmgeo/bench_multiview_quality_floor_gpu.py `
  --candidate source=out/probe-v13-budget-rock-20261204-s4/reference.ply `
  --candidate stock=out/probe-v13-budget-rock-20261204-s4/stock.ply `
  --candidate global_locked=out/probe-v13-budget-rock-20261204-s4/global_locked.ply `
  --candidate whole_mesh=out/probe-v13-budget-rock-20261204-s4/whole_mesh.ply `
  --eye 1.3 0.55 2.8 --eye -1.3 0.55 2.8 --eye 0.0 1.4 2.8 `
  --output out/probe-v13-budget-rock-20261204-s4/multiview_hardware.json
```

| Artifact | SHA-256 |
|---|---|
| Budget probe | `5feec77403720e39a968ba0b65a2f4bea7ae3fddc6e404237dd588948adaf8fb` |
| PLY loader after binary-header fix | `c6d3d93dbe925788e5c308ec3ef0bce6298585150fc504c9bda333d8833e6d3e` |
| 6,168-face geometry receipt | `c0d6b983959f88c7182a57b7687216f8836247203d3cd66204d8808b9f5fcf5b` |
| 6,168-face hardware receipt | `ee2c5efdf091f53cbc6de69cd5629e3a39599941d8304e47ccd4dd9ac72ff51` |
| 6,048-face geometry receipt | `05d24893aa6edfdd491498265f5cf68b7ea8e2990184bf3d0a51e7cd5ff96a48` |
| 6,048-face hardware receipt | `f94e5f3e659488fd02c243fc9dcce3707b326b40a11097a94b1ee183fece2892` |

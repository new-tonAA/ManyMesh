# Static mixed-scene batching screen (2026-12-04)

## Decision

Static batching is closed as the active ManyMesh performance method. It
preserved the paired image metrics to numerical precision, but baking every
instance into one vertex buffer did not reduce complete Iris Xe/D3D12 GPU time
on the frozen mixed-scene layouts. Across nine view/layout pairs the median
time was **+3.48%** for the source mesh and **+2.22%** for the depth-2 cluster
cut. This is a conventional control, not a SIGGRAPH contribution.

The result is useful because it rejects the tempting draw-count-only argument:
draws fell from seven asset-group draws to one, while vertex duplication and
cache behavior dominated the measured cost. The active research line therefore
cannot claim a batching win without changing the hierarchy, meshlet layout, or
tile-aware cost model.

## Frozen comparison

- Hardware: Intel Iris Xe integrated GPU, D3D12, driver/vendor `31.0.101.4502`.
- Resolution: 1280x720, 4x MSAA, the existing three mixed-scene layouts and
  three frozen eyes per layout (nine pairs total).
- Geometry: the original `motion-96.json` export hashes and stock
  meshoptimizer cluster-depth-2 indices. The candidate only bakes the existing
  instance yaw, scale, and translation; no vertex, index, or shading data is
  selected differently.
- Reference: the existing 2x-resolution source render, box-resolved in linear
  light. Quality is reported as LDR-FLIP, SSIM, and PSNR.
- Timing: 16 frames in each of three batches after the existing precondition;
  medians are paired per view. The raw receipts are under `out/mixed-scene/`:
  `static-batch-display-wall.json`, `static-batch-layered-aisles.json`, and
  `static-batch-mixed-scale.json`.

| arm | control median (ms) | batched median (ms) | median change | paired quality delta | exact image hashes |
|---|---:|---:|---:|---|---:|
| source + 4x MSAA | 2.8663 | 3.1769 | +3.48% | median ΔPSNR 0, ΔSSIM 0, ΔFLIP 0; max abs 7.27e-6 / 4.38e-8 / 1.79e-8 | 6/9 |
| cluster2 + 4x MSAA | 1.0106 | 1.0246 | +2.22% | median ΔPSNR 0, ΔSSIM 0, ΔFLIP 0; max abs 4.38e-7 / 8.39e-9 / 2.85e-8 | 6/9 |

The six exact-hash matches per arm and the tiny remaining metric differences
are consistent with depth/order and floating-point rasterization changes from
combining draws; they are not a quality improvement. The candidate has one
indexed draw per view versus seven for the control.

## Reproduction

The original export manifest is pinned by the stock cut receipt
(`328f1efeecfb5b6e0221a2f0665aed1a7e180f50b000f3da5f44a609563ea825`). Run:

```powershell
python tools/mmtrain/bench_static_batching.py `
  --manifest out/geometry-refinement-pilot/motion-96.json `
  --meshes out/geometry-refinement-pilot/motion-meshes `
  --stock out/mixed-scene/stock `
  --shader-root out/deps/bevy-smaa `
  --source-lists out/geometry-refinement-pilot/assets/sources.json out/geometry-refinement-pilot/holdout-assets/sources.json `
  --out out/mixed-scene/static-batch-display-wall.json `
  --scene display-wall --frames 16 --batches 3
```

The harness source hash is
`89a0b38ca51746a6bc85464b2f1ebcdbe417e5ae59fe2d4f7fa6abb5d943c035`.
No mobile or software-rendered result is used for this decision.

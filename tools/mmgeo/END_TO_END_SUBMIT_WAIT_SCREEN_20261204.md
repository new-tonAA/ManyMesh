# Offscreen submit-and-wait diagnostic (2026-12-04)

## Decision

The quality harness now records the existing WebGPU `submitAndWaitMs` value
beside GPU timestamp time. This exposes command submission and readback cost
that was previously discarded, but it is **not** a complete windowed frame:
there is no swapchain presentation, culling, CPU scene traversal, or power
measurement.

At equal face counts, the current ManyMesh cuts are about 6--7% lower in this
offscreen submit-and-wait median than meshoptimizer, but lose 5.38--6.55 dB
PSNR and all other reported image-quality floors. The extra timing field
therefore does not reveal a quality-preserving Pareto point.

## Frozen comparison

- Hardware: Intel(R) Iris(R) Xe Graphics, D3D12 driver `31.0.101.4502`.
- Raster: 256x256 grayscale, 4x MSAA, three fixed eyes, 16 frames and three
  timing batches per view.
- Reference: the original source mesh for each asset.
- Controls: same-face area-weighted-normal meshoptimizer and ManyMesh cuts
  from the existing 2026-12-10 quality frontier.
- `submitAndWaitMs`: wall time around the queued offscreen command batch and
  readback, as returned by `bench_component_gpu.Offscreen.run`.

## Results

The deltas are `ManyMesh - meshoptimizer`.

| Asset | Faces | Meshopt submit p50 (ms) | ManyMesh submit p50 (ms) | Delta | PSNR delta | SSIM delta | FLIP delta | Silhouette delta |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Chinese armchair | 1,471 | 4.4646 | 4.1881 | **-6.19%** | -6.5497 dB | -0.005787 | +0.004385 | +0.001989 |
| Bronze ray statue | 716 | 3.8672 | 3.5907 | **-7.15%** | -5.3835 dB | -0.002831 | +0.002692 | +0.000198 |

The GPU timestamp p50s show the same direction but a smaller difference:
armchair `0.130651` vs `0.126615` ms and bronze `0.103906` vs `0.105312`
ms for ManyMesh and meshoptimizer respectively. These are diagnostics, not a
complete-frame claim.

## Decision against the active gate

**0/2 full quality-cost passes.** The lower submission-and-readback time is
paid for by a large quality loss, so this does not reopen a SIGGRAPH method or
justify a production API/format change. A real complete-frame experiment still
needs a windowed renderer and held-out assets; a physical phone remains
required for any mobile claim.

## Reproduction and provenance

```powershell
python -I tools/mmgeo/bench_multiview_quality_floor_gpu.py `
  --asset armchair_end_to_end_diag `
  --candidate source=out/armchair-quality-frontier-20261210/source_fair.ply `
  --candidate meshopt=out/armchair-quality-frontier-20261210/meshopt_0.55_fair.ply `
  --candidate manymesh=out/armchair-quality-frontier-20261210/mm_0.55_fair.ply `
  --eye 1.3 0.55 2.8 --eye -1.3 0.55 2.8 --eye 0 1.4 2.8 `
  --output out/armchair-quality-frontier-20261210/end_to_end_diagnostic.json
```

The bronze command uses the corresponding `bronze-ray-quality-frontier-20261210`
paths and `out/selector-bronze-ray-20261205/source_fair.ply`.

| Artifact | SHA-256 |
|---|---|
| Updated quality harness | `b54babb130097a5e8ceeb2695623f61bed80483367878e2ac7925a082783a450` |
| Armchair diagnostic receipt | `f1af98c62d7310b8f4dad0c6e9fa6522e07c1bbb4574bab6ae7f57ec4b423df3` |
| Bronze diagnostic receipt | `233c09dc3adeb7b82585d702a6c1f9edf61001ec0888bb9467c440eb01f5bbe1` |

# Spatial-scan cluster construction screen (2026-12-04)

## Decision

Spatially sorting triangles before meshoptimizer's scan meshlet builder does
not produce a quality--cost improvement on the frozen Chinese armchair screen.
It is closed as a research control. The implementation remains available as a
research-only `--cluster-build spatial` mode so the result is reproducible; it
is not the active ManyMesh method and does not change the `.mmb` format or
production API.

## Frozen protocol

- Asset: PolyHaven `chinese_armchair`, 2,675 source triangles.
- Builder: DAG mode, 10 requested levels, ratio 0.55, target cut 1,337 faces,
  128/128 cluster limits, `dag-group=8`, balanced quality tier, chart splitting
  enabled. The candidate uses `meshopt_spatialSortTriangles` followed by
  `meshopt_buildMeshletsScan`; all other options are unchanged.
- Comparator: pinned meshoptimizer v1.3 1,337-face cut from the same source,
  with the same area-weighted normal reconstruction.
- Views: `(1.3, 0.55, 2.8)`, `(-1.3, 0.55, 2.8)`, and `(0, 1.4, 2.8)`.
- Raster: 256x256 grayscale, 4x MSAA, three timing batches of 16 frames.
- Device: Intel Iris Xe Graphics, D3D12 driver `31.0.101.4502`.
- Gate: exact face count; no worse mean or worst-view PSNR, SSIM, LDR-FLIP,
  or silhouette XOR than meshoptimizer; and at least 5% lower GPU-pass p50.

## Result

The spatial candidate built a legal topology-clean graph with 144 nodes and
1,337 selected faces (the default graph has 150 nodes). It failed every part
of the quality--cost gate:

| Arm | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Mean LDR-FLIP | Mean silhouette XOR | p50 GPU pass |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer v1.3 | 1,337 | **39.1457 dB** | **38.5951 dB** | **0.996912** | **0.0078751** | **0.0005391** | **0.05432 ms** |
| spatial scan | 1,337 | 32.7233 dB | 32.5341 dB | 0.989707 | 0.0132774 | 0.0028636 | 0.05708 ms |

Relative to meshoptimizer, spatial scan loses **6.4224 dB** mean PSNR,
**0.0072048** SSIM, adds **0.0054024** LDR-FLIP and **0.0023244** silhouette
XOR, and is **5.38% slower** in the offscreen GPU pass. Its submit-and-wait
diagnostic is 3.61% lower, but that is not complete-frame timing and cannot
override the quality failure.

## Reproduction

```text
cmake --build /root/ManyMesh-build --target mmgeo test_manymesh --parallel 2
mmgeo geometry.obj --out out/armchair-spatial-greedy-20261204-v2 \
  --mode dag --levels 10 --ratio 0.55 --target-ratio-cut 0.55 \
  --cluster-verts 128 --cluster-tris 128 --dag-group 8 --tier balanced \
  --split-charts 1 --cluster-build spatial --dump-format ply \
  --write-dag 1 --write-json 1
python tools/mmgeo/recompute_ply_normals.py \
  out/armchair-spatial-greedy-20261204-v2/selected.ply \
  out/armchair-spatial-greedy-20261204-v2/selected_fair.ply
python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate source=out/armchair-quality-frontier-20261210/source_fair.ply \
  --candidate meshoptimizer=out/armchair-official-clod-20261204/selector_meshopt_fair.ply \
  --candidate spatial=out/armchair-spatial-greedy-20261204-v2/selected_fair.ply \
  --output out/armchair-spatial-greedy-20261204-v2/multiview_hardware_corrected.json \
  --size 256 --frames 16 --batches 3
```

Raw artifacts are ignored under `out/armchair-spatial-greedy-20261204-v2/`.
The corrected hardware receipt is SHA-256
`F5E55F7EE090D60CFC31E90EF9B4D972600DFEE7760DF7BEE08A7B0D8EA4F08B` and the
selected normalized candidate is
`B99359F31F06C55AFB866CB820331C55D1FD5DB6DD1EBF7B3E9685C77B5921F2`.

This is one development asset and an offscreen desktop pass, not held-out,
complete-frame, mobile, or SIGGRAPH evidence. The active research line remains
the quality-floor controller over a genuinely new hierarchy objective; another
triangle-order or clustering-only variant is not justified by this result.

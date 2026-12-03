# Multi-budget hardware frontier: ManyMesh vs meshoptimizer (2026-12-10)

## Decision question

At several fixed triangle budgets, does the current ManyMesh DAG produce a
quality--cost Pareto improvement over a same-face stock meshoptimizer cut?
This is the frozen performance-first screen for the two development assets. It
is not a mobile result and it does not claim a SIGGRAPH-ready method.

## Frozen protocol

- Assets: PolyHaven `bronze_ray_statue` (1,844 source triangles) and
  `chinese_armchair` (2,675 source triangles), from the existing development
  pool. They are not the held-out confirmation set.
- Construction: default ManyMesh balanced DAG construction, 10 requested
  levels, ratio `0.7`, cluster vertex/triangle caps 128, DAG group 8. The same
  original imported mesh is the reference for both methods.
- Budgets: the requested ratios were `0.35, 0.45, 0.55, 0.65`; the actual
  eligible face counts are reported below because DAG cuts are discrete.
- Control: stock meshoptimizer simplification from the same source PLY,
  constrained to each actual ManyMesh face count. Normals were recomputed by
  the same area-weighted script for every candidate.
- Views and raster: the three fixed eyes in
  `bench_multiview_quality_floor_gpu.py`, 256x256 grayscale, 4x MSAA, three
  batches of 16 timestamped frames. Metrics are mean over the three views.
- Hardware: Intel Iris Xe Graphics, D3D12, driver `31.0.101.4502`.
- Gate: ManyMesh must be non-inferior in mean and worst PSNR, SSIM, LDR-FLIP,
  and silhouette XOR, and at least 5% faster in p50 GPU time. No pair met this
  gate.

## Results

The deltas are `ManyMesh - meshoptimizer` at the same face count. Negative
PSNR is worse; positive FLIP and silhouette are worse. Time is the relative
p50 GPU change.

| Asset | Faces | ManyMesh PSNR (dB) | Meshopt PSNR (dB) | dPSNR | dFLIP | dSilhouette | time |
|---|---:|---:|---:|---:|---:|---:|---:|
| bronze ray | 716 | 35.672 | 41.056 | -5.383 | +0.002692 | +0.020% | -2.83% |
| bronze ray | 744 | 35.814 | 42.184 | -6.370 | +0.002001 | +0.019% | -1.09% |
| bronze ray | 1014 | 35.958 | 47.362 | -11.404 | +0.003675 | +0.028% | +0.75% |
| bronze ray | 1198 | 39.249 | 49.342 | -10.092 | +0.002414 | +0.018% | -0.63% |
| chinese armchair | 937 | 31.332 | 37.054 | -5.722 | +0.007714 | +0.290% | -0.02% |
| chinese armchair | 1203 | 31.952 | 38.500 | -6.549 | +0.005823 | +0.272% | +3.65% |
| chinese armchair | 1471 | 33.315 | 39.864 | -6.550 | +0.004385 | +0.199% | +3.05% |
| chinese armchair | 1737 | 38.748 | 40.847 | -2.100 | +0.000766 | -0.003% | +4.65% |

The absolute receipts also show the same pattern in SSIM and worst-view
quality: the ManyMesh candidate is below the matched-face control at every
budget. At the highest armchair budget the silhouette fraction is slightly
lower, but PSNR remains 2.10 dB lower and the cost is 4.65% higher, so this is
not a Pareto win.

## Reproduction

The two DAGs were generated with `mmgeo` using the commands below (the asset
path is the only change):

```text
mmgeo <geometry.obj> --out <frontier-dir> --mode dag --levels 10 --ratio 0.7 \
  --target-ratio-cut 0.35,0.45,0.55,0.65 --cluster-verts 128 \
  --cluster-tris 128 --dag-group 8 --tier balanced --dump-format ply \
  --write-dag 1 --write-json 1
```

The normalized PLYs were then scored with:

```text
python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate source=<source_fair.ply> \
  --candidate meshopt_035=<meshopt_0.35_fair.ply> \
  --candidate manymesh_035=<mm_0.35_fair.ply> ... \
  --eye 1.3 .55 2.8 --eye -1.3 .55 2.8 --eye 0 1.4 2.8 \
  --asset <asset> --output <multiview_hardware.json>
```

The complete raw receipts are kept in the ignored `out/` tree:

- `out/bronze-ray-quality-frontier-20261210/multiview_hardware.json`
- `out/armchair-quality-frontier-20261210/multiview_hardware.json`

Key artifact hashes:

| Artifact | SHA-256 |
|---|---|
| bronze DAG JSON | `8bc9bbe328c350eb5ec16848fc9cfbf533761e190d4783ffd68a8c508241b79a` |
| bronze DAG MMB | `e1e5220e2c9509e0d1859336137342c5a0c6bb402a355d9786357aa2e1009454` |
| bronze hardware receipt | `01a9f6fbb16c1d770d4daa4318931d02ed135b94a25647e68d6e7f15e62dffe7` |
| armchair DAG JSON | `61fa45db2b305493b6f19bb9100f71f4bbc49376dec52bd08613e769c2eba06b` |
| armchair DAG MMB | `9c63ee2e82c5d617b84b94d1956d393eab920638b76563df04d97caa35a4c63` |
| armchair hardware receipt | `53b97500aaff246f61d7163616d7bc8d7e227b92e9734c0d8592a173aa11b8c9` |
| scoring script | `657d1e553766da7d55060bce5d9f4f1bc255d35a99f895df4634f7159e77dd5f` |

## Decision and limits

This closes the current default DAG construction as a performance-quality
candidate on these two development assets. The result is a reproducible
negative control, not evidence that every possible hierarchy construction is
invalid. The next research step must change the mechanism (or pivot to a
benchmark/analysis paper); adding another weight, cluster size, or post-filter
without a new pre-registered distinction is not justified.

The measurements are desktop offscreen GPU timings, not complete frame time,
power, or phone evidence. No CUDA, Android device, or held-out test-set claim
is made. The WSL CPU tests remain the only local software verification; this
screen does not turn the llvmpipe compute checks into hardware evidence.

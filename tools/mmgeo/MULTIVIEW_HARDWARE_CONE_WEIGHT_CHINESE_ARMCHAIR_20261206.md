# Normal-cone clustering control — Chinese armchair — 2026-12-06

## Question

Does the existing meshoptimizer normal-cone clustering option (`--cone-weight
1`) recover the quality/cost gap without changing the simplifier or runtime
API? Normal-cone clustering is established prior art and this is a baseline
control, not a novelty claim.

## Frozen comparison

The PolyHaven armchair source, three eyes, 256×256 grayscale MSAA 4× capture,
Iris Xe/D3D12 adapter, and area-weighted normal reconstruction are the same as
the corrected armchair screen. The cone-weight build produced 121 DAG nodes
over 10 levels and an exact 1,335-face cut. The meshoptimizer control was
generated at the same 1,335-face budget.

| Mesh | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Mean LDR-FLIP | Worst silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,335 | **39.1467 dB** | **38.5957 dB** | **0.996912** | **0.007872** | **0.0717%** | **0.126875** |
| cone-weight=1 ManyMesh | 1,335 | 33.3462 dB | 33.0251 dB | 0.991098 | 0.009610 | 0.3296% | 0.128906 |

The cone-weight build is 5.8005 dB below meshoptimizer, has 0.001739 higher
mean LDR-FLIP, and is 1.60% slower in this offscreen GPU pass. It fails the
quality floor and the required 5% cost reduction. This does not validate a
mobile or complete-frame claim.

## Reproduction

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /bin/bash -lc `
  '/root/ManyMesh-build/tools/mmgeo/mmgeo \
   /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj \
   --out /mnt/e/ManyMesh/out/selector-chinese-armchair-cone1-20261206 \
   --mode dag --levels 10 --ratio 0.55 --target-ratio-cut 0.55 \
   --cluster-verts 128 --cluster-tris 128 --cone-weight 1 \
   --dump-format ply --write-dag 1 --write-json 1 --tier balanced'
```

Normalize source, meshoptimizer, and cone-weight PLYs with
`recompute_ply_normals.py`, then run
`bench_multiview_quality_floor_gpu.py` with the normalized source first as the
reference. The receipt is an Iris Xe/D3D12 offscreen GPU pass, not a phone or
complete-frame measurement.

## Hashes and decision

| Artifact | SHA-256 |
|---|---|
| Cone-weight DAG JSON | `6039d3989c97c156bc8d6418c897acf2504bc2a218768eb9da50d313b3170c64` |
| Cone-weight DAG MMB | `42440f6da49c4fa12fc19b9f771db95806dcac8f39c144d1db66cb4dbe4848a3` |
| Cone-weight PLY with matched normals | `7f805d1d22a76829e81cf648597dbc90d4baecd226f9dec33e1a8caedc275f6c` |
| Meshoptimizer PLY with matched normals | `4f0d4411b9d045d456e07f74c3eb0237103bc179b7ee2a97c249284972a01681` |
| Hardware receipt | `ff08466aee3243f6457cb20341403b90be33b5687fd772d270d1b176db9219fd` |

**Decision:** close the tested normal-cone clustering option as a baseline.
The remaining candidate must change the hierarchy construction objective or
geometry and must carry per-node worst-view quality and complete-cost receipts;
cone-weight or more stock clustering sweeps are not a SIGGRAPH contribution.

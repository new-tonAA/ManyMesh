# Finite cluster-grid screen — Chinese armchair — 2026-12-05

## Question

Can the existing DAG builder recover the matched-face quality/cost gap by
changing only its cluster limits? This is a finite construction control, not a
novelty claim. The armchair uses the frozen PolyHaven source and the same
Iris Xe/D3D12 multi-view protocol as the default and 64/64 screens.

## Frozen comparison

The source, camera eyes, 256×256 grayscale MSAA 4× capture, adapter, and
1,337-face meshoptimizer control are unchanged. Source, meshoptimizer, and
ManyMesh use identical area-weighted normals; this corrects the earlier
zero-normal mismatch. The 32/32 build produced
222 nodes over 8 levels and an exact 1,337-face cut. The 256/256 build
produced 134 nodes over 9 levels, but its ratio cut selected 1,335 faces;
therefore it is not eligible for a matched-face quality ranking and is
reported only as a budget-eligibility result.

| Mesh | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Mean LDR-FLIP | Worst silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,337 | **39.1457 dB** | **38.5951 dB** | **0.996912** | **0.007875** | **0.0717%** | **0.126302** |
| 32/32 ManyMesh | 1,337 | 32.4005 dB | 32.0896 dB | 0.987012 | 0.018152 | 0.2838% | 0.130599 |

At the same face count, 32/32 remains 6.7453 dB below meshoptimizer,
increases mean LDR-FLIP by 0.010277, and is 3.39% slower in this offscreen
GPU-pass measurement. It is 0.8744 dB below the corrected default armchair
cut, so the smaller partition does not change the decision. The 256/256 output
misses the frozen face budget by two triangles; no quality or performance
claim is made for it.

## Reproduction

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /bin/bash -lc `
  '/root/ManyMesh-build/tools/mmgeo/mmgeo \
   /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj \
   --out /mnt/e/ManyMesh/out/selector-chinese-armchair-c32-20261205 \
   --mode dag --levels 10 --ratio 0.55 --target-ratio-cut 0.55 \
   --cluster-verts 32 --cluster-tris 32 --dump-format ply --write-dag 1 \
   --write-json 1 --tier balanced'
```

The 256/256 replay uses the same command with both cluster limits set to
`256` and output directory `selector-chinese-armchair-c256-20261205`.
Normalize the source, selected PLY, and meshoptimizer PLY with
`recompute_ply_normals.py`, then run `bench_multiview_quality_floor_gpu.py`
with the normalized source first as the reference. The receipt is an
Iris Xe/D3D12 offscreen GPU pass, not a complete frame-time or phone result.

## Hashes and decision

| Artifact | SHA-256 |
|---|---|
| 32/32 DAG JSON | `570228c8970fb49834d28367391f1555aca74f38544938d83f8921b651ac3d7d` |
| 32/32 DAG MMB | `95c684460838e26f4d93ada4f63c461b4015040b4709d91751a32c1de0629741` |
| 32/32 ManyMesh PLY | `188075527f9c7a1ee279f498532e00e20a6a71d3462d4e23895d73d2d9ed36dd` |
| Normalized source PLY | `67a6d3c9f2c616a5dc549e68f76afca594495e90edbe4455095d147cc7e14929` |
| Meshoptimizer PLY with matched normals | `8eaa227f9b50d8972389cd4f2c816047d9d7578f2a0f0bb9564535d162f9ae18` |
| Hardware receipt with normal parity | `a2a0c9526e5fba9e76a78579a4b8b564aa8f60f41ebb6a0a73baf9c1ec66b519` |
| 256/256 DAG JSON | `d900d7cc8b66790a917791a43b11ea7d217d8605733a57239bedf8b99ebf9a24` |
| 256/256 DAG MMB | `e052f6f7a37f6325bfb11b251a2753ace726e93d1ed87aeb51d0a5aaffdd517f` |

**Decision:** close the finite cluster-limit grid tested here (32/32,
64/64, 128/128 default, and 256/256). Cluster-size-only construction does
not recover the quality/cost frontier, and the 256/256 run is not a valid
matched-face comparison. Any remaining method candidate must change the
construction objective or geometry, with per-node worst-view receipts; more
cluster-size sweeps are not a SIGGRAPH contribution.

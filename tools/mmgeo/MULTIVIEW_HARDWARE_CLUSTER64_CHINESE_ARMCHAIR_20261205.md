# Small-cluster hierarchy control — Chinese armchair — 2026-12-05

## Question

Does changing the hierarchy partition from the default 128/128 cluster limits
to 64/64 recover the quality lost by the current ManyMesh cut? This is a
strong construction control, not a novelty claim; fixed cluster-size choices
are already established and are screened here only to avoid misdiagnosing the
failure.

## Frozen comparison

The source, 1,337-face meshoptimizer control, three eyes, 256×256 grayscale
MSAA 4× capture, and Iris Xe/D3D12 adapter match the armchair screen. The
Source, meshoptimizer, and both ManyMesh cuts use identical area-weighted
normals; the earlier zero-normal receipt is superseded. The 64/64 build has
178 nodes and 9 levels; the default build has 150 nodes and 8
levels. Both cuts contain exactly 1,337 faces and passed the geometry export
checks.

| Mesh | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Mean LDR-FLIP | Worst silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,337 | **39.1457 dB** | **38.5951 dB** | **0.996912** | **0.007875** | **0.0717%** | **0.126302** |
| default ManyMesh | 1,337 | 33.2748 dB | 33.1121 dB | 0.991166 | 0.012243 | 0.2731% | 0.131562 |
| 64/64 ManyMesh | 1,337 | 32.3976 dB | 31.9684 dB | 0.988519 | 0.016298 | 0.3693% | 0.132422 |

The smaller clusters are 0.8772 dB worse than the default cut and 0.65%
slower than the default in this run. Against meshoptimizer they remain 6.7481
dB behind and 4.83% slower. The quality/cost gate fails decisively.

## Reproduction

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /bin/bash -lc `
  '/root/ManyMesh-build/tools/mmgeo/mmgeo \
   /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj \
   --out /mnt/e/ManyMesh/out/selector-chinese-armchair-c64-20261205 \
   --mode dag --levels 10 --ratio 0.55 --target-ratio-cut 0.55 \
   --cluster-verts 64 --cluster-tris 64 --dump-format ply --write-dag 1 \
   --write-json 1 --tier balanced'
```

Normalize the source, `selected.ply`, and meshoptimizer PLY with
`recompute_ply_normals.py`, then run `bench_multiview_quality_floor_gpu.py`
with the normalized source first as the reference.

## Hashes and decision

| Artifact | SHA-256 |
|---|---|
| 64/64 DAG JSON | `9af6315f2871c7fdb656900a9d1af65a1de112e281a54f93dcba899ccfde1fe6` |
| 64/64 DAG MMB | `f8587f7c715473a4d0edbf503759bed58a83d8a97d0f56049ffeebb1a931d60f` |
| 64/64 ManyMesh PLY | `f9cf9f103b0ce1ad922dcef40c45c56663366cbecaaeca47a680f2a5de763cb1` |
| Normalized source PLY | `67a6d3c9f2c616a5dc549e68f76afca594495e90edbe4455095d147cc7e14929` |
| Meshoptimizer PLY with matched normals | `8eaa227f9b50d8972389cd4f2c816047d9d7578f2a0f0bb9564535d162f9ae18` |
| Hardware receipt with normal parity | `a2a0c9526e5fba9e76a78579a4b8b564aa8f60f41ebb6a0a73baf9c1ec66b519` |

**Decision:** close cluster-size-only hierarchy construction for this asset.
The remaining open direction must change the construction objective or the
geometry itself, not just the cluster limits.

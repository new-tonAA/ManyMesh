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
64/64 build has 178 nodes and 9 levels; the default build has 150 nodes and 8
levels. Both cuts contain exactly 1,337 faces and passed the geometry export
checks.

| Mesh | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Mean LDR-FLIP | Worst silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,337 | **52.2462 dB** | **50.8843 dB** | **0.999149** | **0.000878** | **0.0656%** | **0.126406** |
| default ManyMesh | 1,337 | 19.0757 dB | 17.2248 dB | 0.898837 | 0.094078 | 0.3281% | 0.127708 |
| 64/64 ManyMesh | 1,337 | 19.0696 dB | 17.2099 dB | 0.898560 | 0.094189 | 0.3682% | 0.131901 |

The smaller clusters are 0.0061 dB worse than the default cut and 3.49%
slower than the default in this run. Against meshoptimizer they remain about
33.18 dB behind and 4.35% slower. The quality/cost gate fails decisively.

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

Normalize `selected.ply` with `recompute_ply_normals.py`, generate the exact
1,337-face meshoptimizer PLY, and run
`bench_multiview_quality_floor_gpu.py` with the source first as the reference.

## Hashes and decision

| Artifact | SHA-256 |
|---|---|
| 64/64 DAG JSON | `9af6315f2871c7fdb656900a9d1af65a1de112e281a54f93dcba899ccfde1fe6` |
| 64/64 DAG MMB | `f8587f7c715473a4d0edbf503759bed58a83d8a97d0f56049ffeebb1a931d60f` |
| 64/64 ManyMesh PLY | `f9cf9f103b0ce1ad922dcef40c45c56663366cbecaaeca47a680f2a5de763cb1` |
| Meshoptimizer PLY | `b3bcce136d32597d169371a3f83a82bc56dd360feb5517e85f4997b5d3edd381` |
| Hardware receipt | `b80acb7991d731a2ce3ea119034acdc1ade7b47aae4b820f387b5a2f75b0a516` |

**Decision:** close cluster-size-only hierarchy construction for this asset.
The remaining open direction must change the construction objective or the
geometry itself, not just the cluster limits.

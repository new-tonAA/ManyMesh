# Filament FSR1 cluster-partition feasibility screen: result

Status: **close the tested cluster-size-only configuration**. At equal face
count, halving the cluster limits did not improve the final FSR1 image on the
reused Monkey asset. This does not test or reject a future output-aware
cluster-construction objective.

## Frozen comparison and eligibility

The run followed the [protocol](FILAMENT_FSR1_CLUSTER_PARTITION_SCREEN_20261129_PROTOCOL.md)
using the original 15,744-face Monkey OBJ as the full-source reference. The
default `128/128` and candidate `64/64` cluster limits each produced a
7,872-face cut. The two cut PLY files were distinct. The fresh current-source
`mmgeo` reported, for each cut, 168 boundary edges, zero non-manifold edges,
duplicate faces, degenerates, and flipped triangles. The default and small
DAGs contained 420 and 623 nodes, respectively.

Eight fixed full-orbit views were captured at 640x360. The reference used
source geometry with 4x MSAA and no FSR; both candidates used half-resolution
4x MSAA plus Filament FSR1 EASU+RCAS. A same-cut full-resolution control
verified that the FSR image differed. All images reported Vulkan llvmpipe
Mesa 26.0.8-1ubuntu0.3 (LLVM 21.1.8), so these are software-rendered image
quality measurements, not hardware performance results.

## Results

The table reports `64/64 minus 128/128`; higher PSNR/SSIM and lower FLIP/XOR
are better. The range is the minimum and maximum over the eight correlated
views, not a confidence interval.

| Metric | Mean difference | Per-view range |
|---|---:|---:|
| PSNR | -0.073098 dB | [-0.162697, -0.001700] dB |
| SSIM | -0.000170 | [-0.000596, +0.000097] |
| LDR-FLIP | +0.00011261 | [-0.00001012, +0.00024360] |
| Silhouette XOR fraction | +0.00003201 | [-0.00013021, +0.00012587] |

The frozen gate required at least +0.25 dB PSNR, at least 0.0001 lower mean
FLIP, no worse than -0.001 mean SSIM, and no per-view PSNR regression below
-0.25 dB. It failed both primary improvements: mean PSNR was lower and mean
FLIP was worse. Close the `64/64` cluster-size-only configuration; do not
score the confirmation pool from this result. The small changes in the other
metrics do not establish a quality win.

This is one reused development asset with eight correlated views. It does not
compare against QEM or meshoptimizer, supply asset-level uncertainty, establish
a generalization result, or validate a novel FSR-aware construction method.
No GPU timings, Android runs, or phone measurements were made.

## Reproduction and artifacts

The run used the isolated source snapshot at workspace commit
`98e36a21725984c746f22962d4b372942ca0559b` and fresh Debug binaries:

- `mmgeo` SHA-256: `b6a822675784f1dca3f71fdf62ec1424365626b6a6bb4f97344b95031394184e`
- `mm_bench` SHA-256: `b90a3109880fbb4d09ce390bacda7fc666edab26bb22c8effc3a2fa29f595176`
- source Monkey SHA-256: `7b754119aa286ff618b9ac30038c8aa9a093e2820242913728c8b20d8000ca88`
- default cut SHA-256: `f5695d0923a2ef81a63843e2dce595908c1272652e8bd30f07fcb15e98798d57`
- `64/64` cut SHA-256: `d59fe03e31c795ff7ef01f6303d7b81c0db0f7dea3eff6370c539ce0b41a0cfa`
- capture manifest SHA-256: `277fc4e1d6fa894cb7f32a6836d60e810ea4359f7b7a9d4585a378ad61f6ed1e`
- scoring runner SHA-256: `099423478f5fc8554a22b6bdbe49f14f1c3ad5351950fed282e53320db4c5358`
- metric runner SHA-256: `543006adb5f08c4459c3ec1b82585898cbc92eb8db72c200eb8d0f7efce5ce68`
- score receipt SHA-256: `db438be3c240bc4a8824664fb7232c3d9c5d909ae9df43088b3f1c9c9f6a485d`

The compact [capture manifest](filament_fsr1_cluster_partition_screen_capture_20261129.json)
records every command, view, image and log hash. The machine-readable
[per-view scores](filament_fsr1_cluster_partition_screen_20261129.json)
record the paired metrics and the frozen gate decision. Raw PNGs and logs stay
in the D-drive WSL filesystem at
`/root/ManyMesh-verify-build-98e36a2/fsr1-cluster-partition-screen-20261129/`.

# Filament FSR1 cluster-partition feasibility screen

Status: **pre-score development screen**. This tests whether one smaller
cluster-size setting changes image quality enough to justify studying
FSR-conditioned cluster construction. It is not a novel method, a deployable
selector, a baseline win, or confirmation evidence.

## Question and frozen decision

On the reused Monkey asset, does a DAG built with 64-vertex/64-triangle
clusters produce a better final Filament FSR1 image than the default
128-vertex/128-triangle cluster setting at the same 7,872-face cut?

Advance only to a larger development study if the 64-cluster candidate gains
at least `+0.25 dB` mean PSNR over the eight fixed orbit views, improves mean
LDR-FLIP by at least `0.0001`, loses no more than `0.001` mean SSIM, and has no
view with a PSNR regression worse than `-0.25 dB`. Otherwise close this
cluster-size-only configuration. A pass only motivates an output-aware
construction objective; it does not show that cluster size alone is
FSR-aware or novel.

## Frozen inputs and eligibility

- Source: `assets/models/monkey/monkey.obj`, SHA-256
  `7b754119aa286ff618b9ac30038c8aa9a093e2820242913728c8b20d8000ca88`,
  15,744 triangles.
- Baseline cut: DAG built with `--cluster-verts 128 --cluster-tris 128`.
- Candidate cut: same build options except
  `--cluster-verts 64 --cluster-tris 64`.
- Both serialized cuts have 7,872 triangles (exactly 50% of source). Their
  PLY hashes differ. The pre-score mmgeo topology audit found 168 boundary
  edges, zero non-manifold edges, duplicate faces, degenerates, or flipped
  triangles for each cut. This eligibility audit is not image-quality
  evidence.
- Use eight fixed cameras from `lod_oracle.py`'s full-orbit schedule at the
  default elevation and distance. Do not tune views after scoring.
- Keep 640x360 output, Vulkan, 4x MSAA, no shadows, material, exposure, clear
  color, and transfer function fixed. The reference is the original source
  OBJ with 4x MSAA and no FSR. Both cuts use fixed half-resolution 4x MSAA
  plus Filament FSR1 EASU+RCAS. Render the default cut once at full-resolution
  4x MSAA without FSR as the FSR-activation control.
- Score PSNR, Gaussian SSIM, NVIDIA LDR-FLIP at 67 pixels/degree, and binary
  silhouette XOR against the same-view full-source reference. Report each
  view and the eight-view mean and range; views from one asset are correlated
  and do not support asset-level confidence intervals.
- Record source, cuts, renderer, camera, commands, logs, and PNG hashes. This
  quality-only Vulkan run is CPU software rendering if the renderer reports
  llvmpipe; it supports no GPU-time, mobile, or user-preference claim.

## Reproduction

The raw capture stays on the WSL Linux filesystem. From the repository root in
`ManyMesh-Ubuntu-D`:

```sh
/root/manymesh-metrics/bin/python tools/mmtrain/run_fsr1_cluster_partition_screen.py render \
  --bench /root/ManyMesh-verify-build-98e36a2/samples/mm_bench \
  --source /root/ManyMesh-verify-98e36a2/assets/models/monkey/monkey.obj \
  --default-cut /root/ManyMesh-current-build/partition-fsr1-feasibility-20261129/default/selected_ratio_0.5.ply \
  --small-cut /root/ManyMesh-current-build/partition-fsr1-feasibility-20261129/small-clusters/selected_ratio_0.5.ply \
  --out /root/ManyMesh-verify-build-98e36a2/fsr1-cluster-partition-screen-20261129

/root/manymesh-metrics/bin/python tools/mmtrain/run_fsr1_cluster_partition_screen.py score \
  --capture /root/ManyMesh-verify-build-98e36a2/fsr1-cluster-partition-screen-20261129 \
  --out /root/ManyMesh-verify-build-98e36a2/fsr1-cluster-partition-screen-20261129/scores.json
```

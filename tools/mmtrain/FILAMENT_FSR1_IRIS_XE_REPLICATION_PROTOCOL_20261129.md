# Filament FSR1 operator interaction: Iris Xe replication

Status: **frozen before capture and image scoring.** This replication tests
whether the previously observed geometry-ranking interaction between
full-resolution 4x MSAA and half-resolution MSAA plus FSR1 persists on this
workstation's Intel Iris Xe, through WSLg D3D12. It tests no new geometry
method and makes no mobile-performance or contribution claim.

## Hypothesis and decision

The 640x360 Vulkan-llvmpipe development result found that switching from
full-resolution MSAA to half-resolution MSAA plus FSR1 materially changed
ManyMesh's relative PSNR and LDR-FLIP against QEM and meshoptimizer. The primary
hypothesis is that the same interaction is present when the exact geometry,
cameras, source reference, metrics, and FSR operator are rendered by the local
Iris Xe through OpenGL/D3D12.

Continue treating FSR-conditioned hierarchy optimization as an eligible
research question only if, against **both** controls:

1. At least one predeclared primary operator interaction (PSNR magnitude at
   least 0.25 dB, or absolute LDR-FLIP magnitude at least 0.0001) has a
   source-group bootstrap 95% interval excluding zero.
2. Under FSR, ManyMesh mean PSNR is no worse than -0.25 dB and mean LDR-FLIP is
   no worse than +0.0001 relative to the control.

Otherwise, close the FSR-specific motivation for this cohort and renderer.
A pass only establishes that the operator interaction transfers to this
desktop hardware path; it does not establish a method gain, equal-time result,
generalization, novelty, or mobile result. The study uses reused development
assets; the separate 30-model confirmation pool remains untouched.

## Frozen comparison

Use exactly the 21 assets, 16 source-family groups, source meshes, exact-face
exports, camera schedule, distances, and image metrics in the existing
[640x360 protocol](FILAMENT_FSR1_GEOMETRY_RANKING_640X360_FOLLOWUP_PROTOCOL_20261128.md).
That protocol and the frozen cohort manifest are reused without changing any
input or decision rule. Render the same seven arms per asset and distance:
full-source reference at output-resolution 4x MSAA; ManyMesh, QEM, and
meshoptimizer at matched faces with full-resolution 4x MSAA; and those same
three geometries at half resolution with 4x MSAA followed by Filament FSR1
EASU+RCAS. Keep 640x360 output, 320x180 internal FSR resolution, all 12
azimuths at both frozen distances, material, exposure, clear color, and
disabled shadows unchanged.

The **only planned capture factor** is the rendering backend/device path:
OpenGL via Mesa D3D12 on `Intel(R) Iris(R) Xe Graphics`, WSLg, feature level 1.
The executable is the current-workspace Debug `mm_bench`, rebuilt from the
hash-pinned Windows workspace source copied byte-for-byte into
`/root/ManyMesh-current`. Launch each renderer process with
`GALLIUM_DRIVER=d3d12` and
`LD_PRELOAD=/usr/lib/wsl/lib/libd3d12core.so`; the preload is process-local and
required for clean D3D12 process exit on this workstation. Any process that
does not report the expected Iris Xe adapter invalidates the capture. Capture
all seven arms from one executable and record per-run device lines.

## Scoring

Score every candidate against the same full-source, output-resolution 4x-MSAA
reference using pooled-MSE PSNR, SSIM, LDR-FLIP at 67 pixels/degree, and
silhouette XOR at the frozen 8/255 RGB threshold. Preserve all per-view and
per-asset rows. Bootstrap the 16 source groups with 20,000 resamples and seed
`20261128`, as in the existing runner. Compute
`(ManyMesh_FSR - control_FSR) - (ManyMesh_fullres_MSAA - control_fullres_MSAA)`
for both QEM and meshoptimizer. Verify that each FSR image differs bytewise
from its same-geometry full-resolution image before scoring.

Do not use timing from this run as performance evidence. The existing build is
Debug and runs through WSL translation. Report image quality and device
identity only. If a process, expected-device check, image-count check, camera
identity check, FSR activation check, or frozen-input hash check fails, mark
the corresponding comparison invalid; do not score partial arms or replace
inputs after inspecting images.

## Reproduction

From WSL, set the two process-local environment variables and run:

```sh
GALLIUM_DRIVER=d3d12 LD_PRELOAD=/usr/lib/wsl/lib/libd3d12core.so \
  /root/manymesh-metrics/bin/python \
  /mnt/e/ManyMesh/tools/mmtrain/run_filament_fsr1_quality_screen_640x360.py \
  --data-root /mnt/e/ManyMesh \
  --manifest /mnt/e/ManyMesh/tools/mmtrain/polyhaven_quality_cohort_20261124.json \
  --bench /root/ManyMesh-current-build/samples/mm_bench \
  --raw-dir /mnt/e/ManyMesh/out/filament-fsr1-iris-xe-20261129 \
  --receipt /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_iris_xe_20261129.json \
  --api opengl --feature-level 1 \
  --working-directory /root/ManyMesh-current \
  --assets-path /root/ManyMesh-current/assets \
  --expected-device 'D3D12 (Intel(R) Iris(R) Xe Graphics)'
```

The runner records the executable, benchmark/FSR source hashes, manifest,
camera files, geometry exports, commands, relevant environment, device lines,
images, per-view metrics, grouped intervals, and final decision. The output
paths must be absent or empty before the run; never overwrite a nonempty raw
capture or an existing receipt.

## Pinned inputs at freeze

- Windows workspace commit: `98e36a21725984c746f22962d4b372942ca0559b`.
- WSL current-source base: `825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`, with
  the six workspace source overlays recorded in the local verification report.
- Current Debug `mm_bench` executable SHA-256:
  `40a980f43c4853da7efa25d0278dbf0dabfd2ecc51711f4edbac7e1734ad0bd2`.
- `samples/mm_bench.cpp` SHA-256:
  `c936ff14524d4ff2b03d000e31ea128f473dd7fe1c2f4d1e1f38bf691ccb2b6a`.
- `filament/src/fsr.cpp` SHA-256:
  `6b92c5b8315d7760f4a152c6c5f10217e76a4986214a595157ffe04501bb33f4`.
- Complete `filament/src/materials/fsr/` source tree: byte-identical between
  the Windows workspace and `/root/ManyMesh-current` at freeze.
- Cohort manifest SHA-256:
  `fde256d148ee31a43aef7ce104ad6cdcc65a42807eef7003da8056815db81dbe`.
- Prior 640x360 protocol SHA-256:
  `2d3886dc72bbbfa859f848b0ad6efac95d4323e029ef928d7b427d9baa4741ae`.
- Enhanced runner SHA-256:
  `ab3a43e121f639a7dd45f9f65abd08561ba2a1c6411dc19f8afaa502f03a5c78`.

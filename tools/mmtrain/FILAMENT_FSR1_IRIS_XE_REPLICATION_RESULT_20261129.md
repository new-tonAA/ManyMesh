# Filament FSR1 operator interaction: Iris Xe replication

Status: **the preregistered hardware-transfer gate passed; no method gate was
tested.** On the reused 21-model development cohort, the 640x360 geometry-
ranking interaction between full-resolution 4x MSAA and half-resolution MSAA
plus FSR1 also appeared on the local Iris Xe through WSLg D3D12. This shows
that the interaction is not specific to Vulkan llvmpipe. It does not establish
that an optimizer can exploit it.

**Superseding reading (2026-12-01):** the [operator-floor
decomposition](OPERATOR_FLOOR_DECOMPOSITION_RESULT_20261201.md) shows this
interaction is the negation of the native delta, not an operator preference. The
upscaler's own error is 22-406x the LOD-induced error and at least 97.9% of the
standard MSE, so the post-FSR ranking is not a usable geometry signal at this
sample size. The replication below is still valid as a transfer check of the
arithmetic; read its interaction as "the operator removed the native gap".

## Protocol and execution

The run used 21 reused Poly Haven models, 16 source-family groups, two frozen
distances, 12 azimuths per distance, exact-face ManyMesh/QEM/meshoptimizer
geometries, and full-source 4x-MSAA references at 640x360. The seven frozen
render arms produced 294 renderer runs and 3,528 PNGs. Candidate FSR images
used 320x180 internal resolution, 4x MSAA, and Filament FSR1 EASU+RCAS. The
only planned capture factor versus the earlier protocol was renderer API and
device path: OpenGL through Mesa D3D12 on Intel Iris Xe, WSLg, feature level 1.
All runs used the same current Debug `mm_bench` binary and the process-local
`LD_PRELOAD=/usr/lib/wsl/lib/libd3d12core.so` workaround. The 30-model
confirmation pool was not used.

The D3D12 device line, feature level, output files, camera hashes, source and
geometry hashes were captured for every arm. The runner checked the frozen
source/geometry inputs and camera identity; every run reported the expected
Iris Xe, and all 1,512 same-geometry FSR/full-resolution image pairs differed
bytewise. An independent audit verified all 294 run records, all 3,528 PNG
hashes, 3,024 paired-image MSE/PSNR rows, per-view score consistency, and the
frozen source-group bootstrap aggregation. It recomputed PSNR/MSE and
hash/provenance checks. SSIM and FLIP values below are from the scoring receipt;
the independent verifier did not recompute those image metrics.

## Results

Positive PSNR favors ManyMesh; negative LDR-FLIP favors ManyMesh; positive
silhouette XOR means more mismatching coverage. Brackets are 95% percentile
bootstrap intervals over 16 source groups.

| Control | FSR PSNR delta (dB) | FSR SSIM delta | FSR LDR-FLIP delta | PSNR operator interaction (dB) | FLIP operator interaction |
|---|---:|---:|---:|---:|---:|
| QEM | +0.0025 [-0.0108, +0.0153] | -0.000263 [-0.000508, -0.000036] | -0.000107 [-0.000147, -0.000073] | +3.9888 [+2.9694, +4.9683] | -0.000407 [-0.000556, -0.000254] |
| meshoptimizer | -0.0037 [-0.0183, +0.0090] | -0.000469 [-0.000704, -0.000268] | -0.000097 [-0.000122, -0.000071] | +6.8495 [+5.6060, +8.1188] | -0.000656 [-0.000801, -0.000508] |

The preregistered gate passed against both controls: each PSNR interaction
exceeded the +0.25 dB practical margin with a confidence interval above zero;
under FSR, ManyMesh was within the -0.25 dB PSNR margin and the +0.0001 FLIP
non-regression margin. Under FSR its PSNR was statistically near-tied with
both controls and its FLIP was lower, while SSIM was lower against both and
silhouette XOR was slightly higher with intervals crossing zero. This is a
mixed-metric quality result, not an overall image-quality win or a preference
claim.

The hardware replication supports continuing to test the single retained
A+B question: whether a legal cluster-DAG optimization can improve quality
after a specified reconstruction operator over both unoptimized geometry and
same-face fitted controls. It does not reopen any previously failed optimizer
configuration. A new mechanism must be preregistered; it must beat strong
controls on held-out assets before the 30-model confirmation pool is scored.

## Post-hoc backend agreement diagnostic

After the preregistered decision, the per-asset PSNR interactions were paired
with the source-recorded Vulkan replay on the same cohort and averaged within
the same 16 source groups. Pearson correlation between Vulkan and Iris Xe group
means was 0.979 against QEM and 0.988 against meshoptimizer. Interaction signs
agreed in 15/16 groups against QEM and 16/16 against meshoptimizer. This
descriptive, post-hoc diagnostic suggests the ranking interaction is not driven
by a few assets or unique to one of these two renderer paths; it is not an
independent confirmation set or a preregistered cross-backend hypothesis test.

## Limits and artifacts

This is a reused development cohort, image-quality comparison only. It reports
no equal-frame-time result, no timing estimate, no mobile-phone behavior, no
human preference, and no successful geometry optimization. The local hardware
path uses WSLg D3D12 and requires the process-local preload; it is not a native
Windows renderer run.

- [Frozen Iris Xe protocol](FILAMENT_FSR1_IRIS_XE_REPLICATION_PROTOCOL_20261129.md)
- [Machine-readable score receipt](filament_fsr1_iris_xe_20261129.json)
- [Independent hash and PSNR audit](filament_fsr1_iris_xe_20261129_AUDIT.json)
- [Independent verifier](verify_filament_fsr1_iris_xe_replication.py)
- [Generic runner with API/device recording](run_filament_fsr1_quality_screen_640x360.py)
- Raw images and per-run logs: `out/filament-fsr1-iris-xe-20261129/`

The scoring receipt pins benchmark SHA-256
`40a980f43c4853da7efa25d0278dbf0dabfd2ecc51711f4edbac7e1734ad0bd2` and
runner SHA-256 `ab3a43e121f639a7dd45f9f65abd08561ba2a1c6411dc19f8afaa502f03a5c78`.
The frozen protocol SHA-256 is
`0eb262fea8892911a4776e53e0b9aaee04005f5968f74fe56c0ad584d8127b16`.
The score receipt SHA-256 is
`d385203225be0fec856577a71734f114e567e1250df44f5f69b1035edf4003e2`; the
audit receipt SHA-256 is
`6bc39f642d1704b37dace45abd75427c6c7caa2a8c14eba9ece0832a0c9fcdd2`; and the
independent verifier SHA-256 is
`39c7450a15dd89255931cb70ac87ca76b7363a949ac228860d1b3ab2fc2c2103`.

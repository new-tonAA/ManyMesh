# Final-AA screen: same-child parent alternative result

Status: **failed the frozen development-pair gate**. This closes the tested
parent pair and its one-asset branch. It is not a general test of every
parent-selection or hierarchy-optimization method.

## Result

The alternative replaced group-2 node 1622 with the audited group-8 node 1597
in one Shapes cut. Both cuts had 40,550 triangles and the same oriented cut
boundary. The original 73,728-triangle source mesh was used as the reference.
The alternative changed 14 triangles (14 removed and 14 added) in the
assembled cut.

Across eight fixed azimuths, the alternative's half-resolution Filament FSR1
EASU+RCAS image was byte-identical to the native cut's image in every view.
Thus all paired FSR1 deltas were exactly zero: mean PSNR 0.000 dB, mean SSIM
0, mean LDR-FLIP 0, and mean silhouette-XOR fraction 0. The frozen gate
required at least +0.25 dB mean PSNR and improvement in six of eight views;
the observed result was 0/8 positive views and failed the gate.

The full-resolution 4x-MSAA diagnostic images matched byte-for-byte in 7/8
views. The remaining view differed by only -0.001008 dB PSNR. The equal-view
mean alternative-minus-native deltas were -0.000126 dB PSNR, -1.44e-9 SSIM,
+3.17e-9 LDR-FLIP, and 0 silhouette-XOR fraction. This is not evidence of a
useful quality change.

| View | Native FSR1 PSNR vs source (dB) | Alternative minus native FSR1 PSNR (dB) |
|---:|---:|---:|
| 0 | 14.5992 | 0.0000 |
| 1 | 14.5383 | 0.0000 |
| 2 | 15.3134 | 0.0000 |
| 3 | 21.0144 | 0.0000 |
| 4 | 22.2799 | 0.0000 |
| 5 | 21.0719 | 0.0000 |
| 6 | 15.2958 | 0.0000 |
| 7 | 14.4614 | 0.0000 |

## Scope and interpretation

This is one reused repository Shapes asset, one pre-existing same-child
alternative, eight fixed views, and a Vulkan llvmpipe CPU-software renderer.
The source and both cuts used the same material and camera per view. Captures
were made with Filament's 640x360 full-resolution 4x-MSAA diagnostic and fixed
half-resolution 4x-MSAA plus EASU/RCAS path. The full source mesh, rather than a
DAG full-detail cut, supplied the reference.

Byte-identical FSR1 output means this pair did not alter the tested final
images. It does not establish why the changed triangles had no visible effect,
and it does not establish hardware GPU, mobile, runtime-cost, or generalization
results. The 40 capture calls took 83.41 seconds summed process wall time on
llvmpipe; this is not GPU timing.

Multi-parent patch composition and consistent boundaries already appear in
prior work, including [Batched Multi-Triangulation](https://vcg.isti.cnr.it/publication/2005/CGGMPS05/)
and [clustered HLOD boundary simplification](https://onlinelibrary.wiley.com/doi/10.1111/cgf.70380).
This experiment tested only whether an existing legal same-child parent
choice changed final FSR1 image quality. It found no change and supports no
novelty claim.

## Reproduction and provenance

The frozen setup and input hashes are in the
[protocol](FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_PROTOCOL_20261129.md). A
post-run audit found that the recorded preparation-script hash does not match
the script currently in the worktree. The final input mesh hashes and capture
provenance remain pinned, but the exact preparation-script bytes are not
independently established; see the
[execution amendment](FSR1_SHARED_PARENT_ALTERNATIVE_SCREEN_EXECUTION_AMENDMENT_20261129.md).
The machine-readable per-view metrics, 40 capture commands, image hashes, camera
hashes, and binary/source provenance are in
`out/shared-parent-fsr1-20261129/render/result.json` (SHA-256
`31159b852d5e1c33d511f3b8c9736482d9aaf06542aa93110a0119e2a3a6df3c`). That
ignored local receipt is not included in Git; preserve it with the generated
PNG files for a full replay audit. The renderer was built from source commit
`825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`; its binary SHA-256 is
`23e48b3fb27e2f771ceeae7b9e22dc4ebaeea729afef86f406bac847920ec1a4`.

Do not score the reserved confirmation pool or promote this pair to an
optimizer. A successor must identify a distinct mechanism and a fresh
development comparison against equal-face QEM and meshoptimizer before
confirmation scoring.

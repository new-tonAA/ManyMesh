# Global-chain corner-simplifier wiring screen (2026-12-05)

## Decision

The `chain` command path now propagates `--corner-seam` to
`SimplifyOptions::cornerSimplify`, matching the DAG path. This is a correctness
fix for an existing option, not a new algorithm. The resulting chain-plus-corner
configuration is **closed as a research method**: it wins on one armchair budget
but loses on the bronze transfer asset, and neither result reaches the declared
5% complete-cost gate. No `.mmb` format or renderer API change is justified.

## Frozen protocol

- Assets: the pinned PolyHaven `chinese_armchair` development asset (2,675
  source triangles) and `bronze_ray_statue` (1,844 source triangles). The OBJ
  source hashes are `31ed6ab5cfe394f7607e8a19abc37764514c1a3abfbbd2ac54b080d64d26cd23`
  and `7cc46b4acb7b695fbe1e2b2c24d3ce653e83a2a1c6fe0a3fff6dd3f2741f12ec`.
- Candidate: `mmgeo --mode chain --levels 10 --ratio 0.55 --attribute-qem 1
  --corner-seam 1 --corner-split-uv 1 --quality-gate 1`, with area-weighted
  normals and fixed chain boundaries. Bronze used the same settings with its
  0.50 level to obtain 922 faces.
- Control: stock meshoptimizer exported from the same normalized source at the
  exact candidate face count. No ineligible face-count pair is ranked.
- Rendering: the existing three fixed eyes, 256x256 grayscale offscreen pass,
  4x MSAA, 3 batches of 16 timestamped frames, Intel Iris Xe/D3D12 driver
  `31.0.101.4502`. Metrics are mean PSNR, mean SSIM, mean LDR-FLIP, silhouette
  XOR, and GPU-pass p50. This is not complete-frame or mobile timing.

## Results

| Asset / faces | Candidate | Meshoptimizer | Candidate minus control | Decision |
|---|---:|---:|---:|---|
| Armchair / 1,471 | 41.922483 dB, SSIM 0.998208, FLIP 0.004369, silhouette 0.000346, 0.125990 ms | 39.864439 dB, SSIM 0.997384, FLIP 0.007267, silhouette 0.000493, 0.126250 ms | +2.058044 dB, +0.000824 SSIM, −0.002899 FLIP, −0.000148 silhouette, −0.206% GPU | Local quality win, but less than the 5% cost gate |
| Armchair / 809 | 35.542133 dB, SSIM 0.993072, FLIP 0.010591, silhouette 0.001389, 0.121354 ms | 35.942361 dB, SSIM 0.993712, FLIP 0.011212, silhouette 0.001612, 0.121250 ms | −0.400228 dB, −0.000640 SSIM, −0.000621 FLIP, −0.000224 silhouette, +0.086% GPU | Mixed metrics; no gate pass |
| Bronze / 922 | 43.805723 dB, SSIM 0.998677, FLIP 0.001625, silhouette 0.000168, 0.108750 ms | 45.884891 dB, SSIM 0.999258, FLIP 0.001585, silhouette 0.000142, 0.108177 ms | −2.079168 dB, −0.000581 SSIM, +0.000039 FLIP, +0.000025 silhouette, +0.530% GPU | Transfer failure; close |

The armchair 1,471-face result is a useful diagnostic: the missing option
wiring had hidden a real local effect. It is not evidence of generalization,
because the lower armchair budget is mixed and bronze reverses the quality
ordering while becoming slower. The candidate therefore remains closed under
the cross-asset gate.

## Reproduction and artifacts

Build the Linux research binary in the configured WSL distro, then run:

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /bin/bash -lc `
  '/root/ManyMesh-build/tools/mmgeo/mmgeo \
   /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj \
   --out /mnt/e/ManyMesh/out/armchair-chain-corner-20261205 --mode chain \
   --levels 10 --ratio 0.55 --attribute-qem 1 --corner-seam 1 \
   --corner-split-uv 1 --quality-gate 1 --dump-format ply --write-json 1 --dump-obj 1'
```

The normalized 1,471-face candidate is
`922b8921a13c167f9f953641341b6bfe2634db5af463197604286270387ed9d5`, and the
809-face candidate is
`a88adcd50572aa7d0221cdac8b5c162fc44c64232f76c2d3e62804ad2e2bed98`.
The armchair hardware receipts are
`3d39be18df244deca028b27336769e639b25fdc43097cd05695bbf02c444d3cc` and
`d798427b59a4d478f35b6b70ca8520b9dea22852eb3ca1873c059d2bb88a68a5`.
The bronze 922-face candidate and receipt are
`697c27e02775142ed3971bf3800296dd05a1b776c68fc07501b4a20070907b93` and
`591e7a795008a7c911904b79e1d0a5911eedc81bf05d7e2e76284defd5f518d9`.

Generated meshes and JSON receipts remain under ignored `out/` directories;
the source fix and this decision record are the only reviewed changes.

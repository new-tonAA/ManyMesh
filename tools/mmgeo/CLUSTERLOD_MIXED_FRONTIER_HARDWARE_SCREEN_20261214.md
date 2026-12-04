# Boundary-preserve mixed-frontier hardware screen (2026-12-14)

This screen evaluates the active quality-floor selector question on every
topology-valid mixed frontier of the frozen boundary-preserve research graph,
rather than only its native level. It is development evidence on
`chinese_armchair`, not held-out confirmation or a SIGGRAPH result.

## Frozen protocol

- Hierarchy: pinned meshoptimizer v1.3 research copy, partition size 8,
  disjoint parent groups, and boundary-preserve simplification. The prior
  graph audit found 150 enumerated frontiers, 24 topology-valid.
- Candidates: all 24 valid frontiers, exported from the same hierarchy and
  converted with the same area-weighted normal pass.
- Control: unmodified meshoptimizer v1.3 level 1, 1,336 faces, with the same
  source and normal reconstruction.
- Hardware: Intel Iris Xe, D3D12 driver `31.0.101.4502`; 256x256, 4x MSAA,
  three fixed eyes, 16 frames, and three timing batches.
- Gate: all four mean quality metrics non-inferior to stock (PSNR and SSIM no
  lower; LDR-FLIP and silhouette XOR no higher) and p50 GPU pass at least 5%
  lower. Every frontier already passed the topology audit; the harness reports
  GPU pass time, not complete frame time.

## Result

The measured selector has **15/24 quality-floor passes, 0/24 cost passes, and
0/24 full-gate passes**. The fastest quality-floor candidate was
`frontier_0-7-8` (1,408 faces): it improved PSNR by 1.5541 dB, SSIM by
0.001961, FLIP by 0.004581, and silhouette XOR by 0.000493, but its GPU pass
was 0.134401 ms versus stock's 0.133281 ms (**0.84% slower**). The exact
near-face candidate `frontier_3-4-5` (1,337 faces) improved PSNR by 2.2276 dB
and was 0.002491 lower in FLIP, but was **1.48% slower**.

The candidates that were faster did not preserve the floor. For example,
`frontier_0-13-8` was 1.17% faster but lost 13.27 dB PSNR and worsened every
other reported image metric. No mixed cut therefore supplies a quality-
preserving cost point on this graph; the result closes mixed selection for the
tested boundary-preserve construction rather than merely closing its native
level.

## Quality-floor rows

The table lists the eight fastest rows among the 15 quality-floor passes;
negative speed means slower than stock.

| Frontier | Faces | ΔPSNR dB | ΔSSIM | ΔLDR-FLIP | p50 change |
|---|---:|---:|---:|---:|---:|
| `0-7-8` | 1,408 | +1.5541 | +0.001961 | −0.004581 | −0.84% |
| `0-4-8` | 1,664 | +2.4933 | +0.002497 | −0.005704 | −1.33% |
| `3-4-5` | 1,337 | +2.2276 | +0.002387 | −0.002491 | −1.48% |
| `0-1-8` | 2,176 | +2.9942 | +0.002992 | −0.007440 | −1.68% |
| `3-7-5` | 1,081 | +1.3571 | +0.001871 | −0.001396 | −2.11% |
| `0-7-5` | 1,575 | +5.8967 | +0.004884 | −0.007326 | −3.17% |
| `0-4-5` | 1,831 | +8.9514 | +0.005412 | −0.008484 | −3.46% |
| `3-4-2` | 1,669 | +2.7491 | +0.002892 | −0.003410 | −3.48% |

## Reproduction

First enumerate the valid frontiers and export each selected group set:

```powershell
python -I tools/mmgeo/enumerate_clusterlod_frontiers.py `
  out/clusterlod-boundary-screen-20261214/p8/hierarchy.json `
  --target 1336 `
  --out out/clusterlod-boundary-screen-20261214/p8/frontiers.json
```

For each `valid_topology` row, run
`export_clusterlod_mixed_cut_obj.py` with its comma-separated `groups` and
then `obj_to_render_ply.py`. The complete 24-candidate capture is recorded in
`out/clusterlod-boundary-screen-20261214/p8/mixed-frontier-hardware.json`.
Apply the gate mechanically:

```powershell
python -I tools/mmgeo/audit_mixed_frontier_hardware.py `
  --receipt out/clusterlod-boundary-screen-20261214/p8/mixed-frontier-hardware.json `
  --control stock `
  --output out/clusterlod-boundary-screen-20261214/p8/mixed-frontier-gate.json
```

| Artifact | SHA-256 |
|---|---|
| Hierarchy JSON | `FDA18A6A6063E4F51005CB071DAC690E232E93230FB8E3A6D753BD03F07B5B9E` |
| Frontier audit | `706FB3F642BE304CB76EA43A0940595D2EA211A56006A28AB3EF85BC86170FD2` |
| Frontier manifest | `43DC4E1D1C20C802F8498432C562E243A328D615FF42424A2B751693D9F00CE8` |
| Hardware receipt | `7FC11468D038351A258D60BEDC28FCDE2881F88DC431D6E2C9B3EE5C78B6E894` |
| Gate receipt | `6649CFA69C19E2E0E1B1B882AFA095E1954BD24A2D4C8C5CDD481F2DFB6CB004` |
| Gate script | `8D3C53BBBAD594FF59101D1859BDE9B6427516481D15EF107BE49F06CD558E3A` |

The raw hardware receipt and the derived gate receipt are both retained; the
raw receipt is the authoritative measurement and the gate script performs only
the predeclared comparisons.

This screen closes the quality-floor controller on the tested boundary-
preserve hierarchy. A future candidate must change the hierarchy objective or
representation and be tested on untouched assets; another frontier weighting,
partition, boundary, or ratio sweep is not justified.

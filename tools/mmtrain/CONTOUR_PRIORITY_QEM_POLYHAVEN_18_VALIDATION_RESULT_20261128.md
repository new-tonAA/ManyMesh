# Contour-priority QEM: 18-asset validation result

Completed 2026-11-28. **The fixed `lambda=1` configuration fails its
pre-registered LDR-FLIP gate and is closed.** This is development-only
validation, not independent confirmation or a contribution claim.

## Protocol and decision

The frozen method marks vertices touching apparent-contour edges in 64
Fibonacci-sphere directions and multiplies the current QEM queue cost by
`1 + max(endpoint importance)`. The control is the same `ProgressiveQEM`
with no multiplier. Both target the same per-asset face budget. Three
assets already used in the earlier contour preflight were excluded.
The 18 models represent 13 source-family groups; views were aggregated
within each asset before family-group bootstrap.

All 18 assets passed exact face-count, topology, and directed-boundary
eligibility. Each was rendered in 24 paired CPU views (12 orthographic
directions at scales 1.0 and 0.55), using flat shading and 4x coverage
sampling. The primary metric is LDR-FLIP at 67 pixels/degree.

Frozen advancement required mean FLIP delta `<= -0.0001` and its 95%
family-bootstrap interval entirely below zero, with PSNR no worse than
`-0.10 dB`, SSIM no worse than `-0.001`, and silhouette XOR no worse
than `+0.0001`.

## Aggregate result

Deltas are contour-priority minus plain QEM. Negative FLIP/XOR and
positive PSNR/SSIM favor contour priority.

| Metric | Mean paired delta | 95% source-family bootstrap CI | Gate |
|---|---:|---:|---|
| LDR-FLIP | +0.00002790 | [-0.00000915, +0.00007072] | 13 groups |
| PSNR (dB) | +0.07922147 | [-0.00087542, +0.16637355] | 13 groups |
| SSIM | -0.00005326 | [-0.00011930, +0.00000261] | 13 groups |
| Silhouette XOR fraction | -0.00000334 | [-0.00000787, +0.00000239] | 13 groups |

**Decision: fail: close this fixed lambda=1 configuration.** The mean FLIP change is `+0.00002790`; its 95% interval crosses zero and it does not meet the minimum improvement margin. PSNR, SSIM, and silhouette XOR meet their non-regression limits, but cannot override the failed primary gate.

## Per-model deltas

| Asset | Family | Faces | Δ FLIP | Δ PSNR (dB) | Δ SSIM | Δ silhouette XOR |
|---|---|---:|---:|---:|---:|---:|
| Megaphone_01 | Megaphone_01 | 7,906 | +0.0001849 | -0.1143 | -0.0002416 | +0.0000249 |
| Ottoman_01 | Ottoman_01 | 2,120 | -0.0000079 | +0.1281 | -0.0000485 | -0.0000068 |
| SchoolChair_01 | SchoolChair_01 | 2,536 | +0.0000466 | -0.1088 | -0.0000242 | -0.0000011 |
| Sofa_01 | Sofa_01 | 2,051 | +0.0000538 | -0.0804 | -0.0000296 | +0.0000057 |
| antique_ceramic_vase_01 | antique_ceramic_vase_01 | 4,704 | +0.0001797 | +0.0625 | -0.0003189 | +0.0000000 |
| brass_vase_01 | brass_vase_01 | 10,720 | +0.0000049 | -0.0731 | -0.0000002 | -0.0000034 |
| bronze_shark_statue | bronze_shark_statue+bronze_whale_statue+dustpan | 3,666 | -0.0000060 | +0.0162 | -0.0000032 | +0.0000057 |
| bronze_whale_statue | bronze_shark_statue+bronze_whale_statue+dustpan | 1,908 | -0.0000528 | +0.2169 | +0.0000077 | -0.0000215 |
| bull_head | bull_head | 8,574 | -0.0000597 | +0.0653 | -0.0000205 | -0.0000079 |
| concrete_cat_statue | concrete_cat_statue | 5,974 | +0.0000164 | +0.0432 | -0.0000670 | -0.0000045 |
| drain_cleaner | drain_cleaner | 2,168 | -0.0000340 | +0.3783 | +0.0000857 | -0.0000034 |
| dustpan | bronze_shark_statue+bronze_whale_statue+dustpan | 2,164 | -0.0000263 | +0.5897 | +0.0000160 | -0.0000102 |
| food_pears_asian_01 | food_pears_asian_01 | 6,286 | -0.0000323 | +0.3257 | +0.0000347 | -0.0000113 |
| lemon | lemon | 2,006 | +0.0000638 | +0.0382 | -0.0001259 | -0.0000147 |
| moon_rock_02 | moon_rock_02+moon_rock_03+moon_rock_05+moon_rock_06 | 1,652 | -0.0000635 | +0.2137 | +0.0003255 | -0.0000418 |
| moon_rock_03 | moon_rock_02+moon_rock_03+moon_rock_05+moon_rock_06 | 2,798 | -0.0000677 | +0.0655 | +0.0000242 | -0.0000192 |
| moon_rock_05 | moon_rock_02+moon_rock_03+moon_rock_05+moon_rock_06 | 4,924 | -0.0000815 | +0.1073 | +0.0004596 | +0.0000102 |
| moon_rock_06 | moon_rock_02+moon_rock_03+moon_rock_05+moon_rock_06 | 3,460 | +0.0001130 | -0.0225 | -0.0005825 | +0.0000023 |

## Reproduction and limits

The 18 source meshes and face targets are pinned in the [manifest](contour_priority_qem_polyhaven_18_validation_20261128.json). The frozen [protocol](CONTOUR_PRIORITY_QEM_POLYHAVEN_18_VALIDATION_PROTOCOL_20261128.md) sets the method, views, metrics, and thresholds. The [machine-readable result](contour_priority_qem_polyhaven_18_validation_RESULT_20261128.json) contains every per-view metric and receipt hash. All raw per-asset receipts remain under the local ignored `out/` directory. Two completed serial receipts were reused; the parallel continuation processed the remaining 16 assets in 488.4 s with 3 workers. This is not an 18-asset full-run or single-asset latency measurement.

This screen uses assets already examined in the earlier 21-model
baseline study. It is not an untouched asset test. It compares only
against plain QEM, uses a CPU flat-shaded proxy, and measures no
hardware MSAA/SMAA, upscaler, GPU time, mobile device, temporal
behavior, or human preference. The heuristic remains established
silhouette-aware simplification prior art; the result does not support
a SIGGRAPH novelty claim. Do not tune this lambda or score the reserved
confirmation set.

### Provenance hashes

- Frozen manifest: `36a964346d668265fe233c10f9dd068d1f41c83bbc0c83a7ce2e0e8a25bf47ff`
- Runner: `b610dd171f716d4c2c131c4cb957aa267d711d4bbcbe8e0e1101d6e84470209f`
- Contour implementation: `dd33dfaed65d759fffd068b5c7a77b5922dab4cccc423f01a6e60a4f61ce0d3c`
- QEM implementation: `db49999d8bb74a1c35e00897618f1a5ad3c55f631380184838b38ae2ef8ddd39`
- Summarizer: `8e93de8a2d9fdc4ba0a04ca19c2f831f16030a513c3127e4163c9360dc92829e`
- Parallel execution wrapper: `a107f71ebf734398a17c3ce91d04e0338dcc47a48b27718871b342623d7bd391`
- Execution receipt: `2cd7f92a8eefc58c3835ec976604d0b20d31a05e74779156e09b5a728015b5a5`
- Report writer: `15f5484f8a8b83fadb7cf501a0b7554356fd267911c60770d0b95cf96c20bc00`

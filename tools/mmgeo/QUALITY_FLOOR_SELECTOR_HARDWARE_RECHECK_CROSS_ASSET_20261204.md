# Quality-floor selector: cross-asset hardware recheck

Date: 2026-12-04

This report extends the armchair recheck to the frozen `bronze_ray_statue`
development asset using the same selector, exporter, camera eyes, and
Iris Xe/D3D12 harness. It is still development evidence, not held-out or
mobile evidence.

## Result

| asset / candidate | faces | p50 GPU ms | mean PSNR | mean SSIM | mean LDR-FLIP | mean silhouette XOR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| armchair selector | 1,333 | 0.133776 | 40.9106 dB | 0.992921 | 0.002342 | 0.002563 |
| armchair meshoptimizer | 1,337 | **0.126302** | **52.2462 dB** | **0.999149** | **0.000878** | **0.000483** |
| bronze selector | 882 | 0.106146 | 20.8026 dB | 0.965689 | 0.031825 | 0.000448 |
| bronze meshoptimizer | 922 | **0.107812** | **45.8849 dB** | **0.999258** | **0.001585** | **0.000142** |

The bronze selector cut is 1.55% faster and 4.34% smaller by face count, but
loses 25.08 dB PSNR, 0.03357 SSIM, and increases FLIP by 0.03024 (20.1x the
meshoptimizer value). It fails the declared quality floor by a large margin;
the small time difference also misses the 5% cost gate. Armchair fails both
quality and cost as documented in the [single-asset recheck]
(QUALITY_FLOOR_SELECTOR_HARDWARE_RECHECK_ARMCHAIR_20261204.md).

## Decision

Close the projected accumulated-error plus triangle-cost selector on both
development assets. The exporter and solver remain reusable plumbing, but no
quality or performance claim follows from this proxy. The only way to reopen
the active line is to supply measured per-view image quality and complete-cost
receipts for every legal candidate (or a validated additive bound) and then
beat the unmodified meshoptimizer hierarchy under the predeclared floor. Do
not score the reserved confirmation pool or change the production API/format
until that gate passes.

## Receipts

- Armchair: `out/selector-chinese-armchair-20261205/quality_cost_cut_recheck_hardware.json`.
- Bronze: `out/bronze-ray-quality-frontier-20261210/quality_cost_cut_recheck_hardware.json`.
- Bronze selector output and export receipt:
  `out/bronze-ray-quality-frontier-20261210/quality_cost_cut_recheck.ply.json`.
- The graph, MMB, source, and output hashes are recorded in each export receipt.

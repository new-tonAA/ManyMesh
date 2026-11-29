# Two-asset FSR1 optimizer geometry preflight

Status: **geometry preflight passed; no optimizer update, candidate render, or quality comparison was run.**

The frozen five-arm screen has 32 serialized-valid symmetric direction pairs per arm. Every variant was re-read from its written OBJ and checked for identical face indices, exact locked coordinates, and an oriented face-normal ratio of at least 0.20. The screen used geometry and hash provenance only; it did not open rendered images or the reserved confirmation pool.

| Asset and arm | Source faces | Candidate faces | Vertices | Locked vertices | Valid pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Thingi10K 84736 ManyMesh | 10,580 | 5,290 | 2,645 | 1,109 | 32 |
| Thingi10K 84736 meshoptimizer | 10,580 | 5,290 | 2,645 | 0 | 32 |
| crystalline_iceplant ManyMesh | 13,094 | 6,546 | 4,473 | 2,298 | 32 |
| crystalline_iceplant meshoptimizer | 13,094 | 6,546 | 4,569 | 2,587 | 32 |
| crystalline_iceplant QEM | 13,094 | 6,546 | 4,597 | 2,643 | 32 |

The Thingi10K ManyMesh arm exactly matches the frozen MMLG position archive and 1,109 locked cluster-boundary vertices. Its meshoptimizer control hash matches the prior exact-face geometry preflight. The Poly Haven ManyMesh source and normalized frame match the prior CC0 preflight; the two same-folder controls have the same exact face budget. Bounds are recorded as diagnostics because a simplified mesh can remove source-extreme vertices; their differences are not treated as a coordinate-frame failure.

The runner selected the first 32 eligible directions from a deterministic, graph-smoothed pool of 256 for each arm. It wrote and hashed 320 signed OBJ variants in total. The renderer binary and 12-view camera manifests match the pinned build and camera receipts. Although a renderer is pinned, no capture was launched in this geometry-only stage.

Initial preflight invocations stopped before direction generation or image access: one used an incorrect source-reference path, and the early frame checks treated source/cut bounding-box differences as coordinate-frame mismatches. The final preflight checks hash-pinned source, cut, and normalization lineage and retains bounds only as diagnostics. No failed attempt read images or losses. The passing v2 receipt binds the corrected protocol and runner hashes.

This pass permits only the next CPU/Filament parity, derivative, and all-arm training-loss feasibility gate on training views 0 to 7. Any arm that fails those checks stops the experiment before quality scoring. This is not evidence that the optimizer can descend, that ManyMesh improves image quality, or that the method is novel. The two assets remain reused development assets, and prior experiments have already used views 8 to 11; fresh camera directions are required for any later quality validation.

## Reproduction artifacts

- [Frozen protocol](FILAMENT_FSR1_TWO_ASSET_OPTIMIZER_FEASIBILITY_20261128_PROTOCOL.md)
- [Geometry preflight runner](preflight_fsr1_two_asset_optimizer_feasibility.py)
- [Machine receipt](filament_fsr1_two_asset_optimizer_feasibility_20261128_PREFLIGHT_V2.json)
- [Existing Thingi10K geometry preflight](filament_fsr1_multicut_secant_optimizer_20261128_PREFLIGHT_FROZEN_V3.json)
- [Existing Poly Haven source and normalization preflight](../../out/fsr1-cross-asset-adjoint-20261128/preflight_v2.json)
- Signed serialized variants are retained under the ignored local `out/fsr1-two-asset-optimizer-feasibility-20261128-v2/directions/` directory.

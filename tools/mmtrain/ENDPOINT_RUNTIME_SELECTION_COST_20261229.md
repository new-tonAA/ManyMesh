# Runtime shape and CPU timing of per-view stage selection, 2026-12-29

**Decision.** A per-view exact-budget selection for one stage needs one
rasterization of the stage's fine snapshot plus its added patch faces
(1.09-1.24x one fine-mesh rasterization) and, to weight errors against the
source, one source reference rasterization (1x fine). The total is 2.09-2.77x
one snapshot at the selection resolution, independent of the operation count,
plus a knapsack of 0.002-0.003 s in the Python proxy. The selected subsets
reproduce the archived 2026-12-28 choices exactly. This is a CPU cost account,
not a GPU timing or deployable implementation.

## Per-stage account (8 diagonal views, means)

| Faces | Fine faces | Removed | Added | Runtime cache faces / fine | Total with source / fine | Cache s | Reference s | Deltas s | Knapsack s |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 15,252 | 15,744 | 2,461 | 1,477 | 1.09 | 2.09 | 0.321 | 0.307 | 0.039 | 0.002 |
| 14,268 | 14,760 | 2,412 | 1,428 | 1.10 | 2.16 | 0.316 | 0.311 | 0.036 | 0.002 |
| 12,792 | 13,776 | 4,424 | 2,456 | 1.18 | 2.32 | 0.327 | 0.306 | 0.034 | 0.003 |
| 11,316 | 11,808 | 3,495 | 2,019 | 1.17 | 2.50 | 0.305 | 0.315 | 0.033 | 0.002 |
| 9,348 | 10,332 | 4,484 | 2,516 | 1.24 | 2.77 | 0.318 | 0.314 | 0.045 | 0.003 |

"Runtime cache faces" is the fine snapshot union the stage's added patch
faces; "removed" and "added" are sums over the stage's independent operations.
The per-operation linear terms are formed against a common fixed context, so
the raster work scales with faces, not with operations times the full mesh.
The full selection (cache plus deltas plus knapsack) took about 0.34-0.36 s per
view at 48x48 four samples in pure Python on this workstation; the source
reference accounts for the second raster pass. Reference-image weighting also
means a runtime selector needs a source-resolution render at the selection
resolution for the current camera (or a precomputed approximation with a
stated error bound); this account does not price that implementation or a GPU
version.

## Scope and receipt

Same frozen Monkey fixture and trace; the account verifies identical chosen
subsets to `endpoint-view-dependent-selection-20261228.json`. No hardware or
novelty claim. Receipt: `out/endpoint-runtime-selection-cost-20261229.json`
(create-only, 28.3 s). Reproduction from the repository root:

```powershell
python -I tools/mmtrain/audit_endpoint_runtime_selection_cost.py
```

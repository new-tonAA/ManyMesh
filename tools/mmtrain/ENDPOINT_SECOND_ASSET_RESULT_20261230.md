# Endpoint exchange structure and in-view selection on two more assets, 2026-12-30

**Decision.** On two additional repository assets (torus and rounded cube), the
17-snapshot meshoptimizer grid produced a valid commuting-exchange
decomposition for every one of five frozen stage pairs, and the in-view
exact-budget knapsack selection again beat the same-face meshopt snapshot on
strict SSE in 39 of 40 (stage, view) cells (37 of 40 at <=95% of stock SSE).
Image metrics were no worse in 36-38 of 40 cells, but sampled surface distance
and normal agreement passed in only 16 and 14 of 40 cells and all six checks in
6 of 40. This shows the structural decomposition and the image-quality signal
are not specific to the Monkey fixture, and it leaves the same constraint and
deployment gaps. It is a development measurement on two small repository
assets, not a general, held-out, or hardware result; no candidate is cleared.

## Structure

Both assets are closed (boundary 0). For each, 17 meshoptimizer v1.3
`LockBorder` snapshots on targets `F - 36*i` reached the exact face count and
passed the source audit.

| Asset | Stage | Operations | Max side | Savings sum | Target saving | Target faces |
|---|---|---:|---:|---:|---:|---:|
| torus (1,152 faces) | 0-12 | 23 | 70 | 432 | 216 | 936 |
| torus | 12-16 | 61 | 10 | 144 | 72 | 648 |
| rounded_cube (1,200 faces) | 0-6 | 23 | 78 | 216 | 108 | 1,092 |
| rounded_cube | 6-7 | 18 | 6 | 36 | 18 | 966 |
| rounded_cube | 7-16 | 71 | 53 | 324 | 162 | 786 |

Every operation saves faces, every side is at most 128 faces, every patch is a
disk with a matching rim, and reversed-winding face reuse from the finer
snapshot is zero in every pair. All 40 selected meshes reached the exact target
face count and passed the boundary audit.

## In-view selection versus same-face stock

Eight cube-diagonal views, 48x48, four samples, bounds padded 4% of the larger
projected extent, 20,000-sample surface statistics (seed 20261221). Change is
the selected mesh's SSE relative to the meshopt snapshot at the exact target
face count.

| Asset | Stage | Mean SSE change | Per-view SSE change range | Strict SSE wins | <=95% SSE | Distance / normal pass | All checks |
|---|---|---:|---|---:|---:|---:|---:|
| torus | 0-12 | -57.0% | -66.9% to -47.9% | 8/8 | 8/8 | 0 / 0 | 0/8 |
| torus | 12-16 | -18.2% | -28.2% to -8.0% | 8/8 | 8/8 | 7 / 1 | 1/8 |
| rounded_cube | 0-6 | -67.3% | -98.7% to +1.7% | 7/8 | 7/8 | 8 / 6 | 5/8 |
| rounded_cube | 6-7 | -16.0% | -33.7% to -0.2% | 8/8 | 6/8 | 0 / 5 | 0/8 |
| rounded_cube | 7-16 | -72.6% | -77.6% to -66.5% | 8/8 | 8/8 | 1 / 2 | 0/8 |
| **Total** | | | | **39/40** | **37/40** | **16 / 14** | **6/40** |

Across all 40 cells: SSIM no worse 38/40, gray LDR-FLIP 36/40, sample XOR
38/40. The single strict SSE loss is rounded_cube stage 0-6, first diagonal
(+1.7%). The sampled surface metrics regress in many cells, as on Monkey, with
small absolute changes; the same constraint gap remains.

## Scope, limits and reproduction

Two small closed repository sample assets (1,152 and 1,200 faces), one
midpoint target per frozen stage pair, the frozen CPU rasterizer and metric
code, no uncertainty interval, no hardware timing, no independently licensed
or held-out confirmation asset, and no novelty claim. The view-dependent
prior-art caveat in
`docs/manymesh/VIEW_DEPENDENT_IMAGE_ERROR_LOD_PRIOR_ART_DELTA_20261229.md` is
unchanged. The frozen definitions are in
[the protocol](ENDPOINT_SECOND_ASSET_PROTOCOL_20261230.md).

Receipt: `out/endpoint-second-asset-20261230.json` (create-only, 22.1 s).
Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_second_asset.py
```

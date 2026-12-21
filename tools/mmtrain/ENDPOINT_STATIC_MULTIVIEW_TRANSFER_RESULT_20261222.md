# Frozen static multi-view rule on torus and rounded_cube, 2026-12-22

**Decision.** The static multi-view exchange selection rule that passed the
original sampled-surface gate on 5/5 Monkey budgets (12 fixed icosahedral view
directions plus relative normal penalty 0.01) was applied **unchanged** to the
torus and rounded_cube exchange stages. It wins strict SSE in only 21/40
cells, meets the 5% pooled-SSE margin in 18/40, and passes all six per-cell
checks in 0/40 (continuous sample-mean distance 8/40, normal 16/40). The
Monkey 5/5 pass is therefore fixture-specific; the static exchange selector
has no demonstrated generalization.

## Per-stage results (8 diagonal views each)

| Asset, stage | Target faces | Strict SSE wins | <=95% SSE | SSIM | FLIP | XOR | Distance | Normal | All checks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| torus 0-12 | 936 | 0 | 0 | 0 | 1 | 6 | 0 | 0 | 0 |
| torus 12-16 | 648 | 6 | 4 | 5 | 5 | 6 | 8 | 0 | 0 |
| rounded_cube 0-6 | 1,092 | 4 | 4 | 4 | 4 | 8 | 0 | 8 | 0 |
| rounded_cube 6-7 | 966 | 3 | 2 | 6 | 5 | 8 | 0 | 0 | 0 |
| rounded_cube 7-16 | 786 | 8 | 8 | 8 | 8 | 8 | 0 | 8 | 0 |
| **Total (40 cells)** | | **21** | **18** | **23** | **23** | **36** | **8** | **16** | **0** |

All selected meshes reached the exact target face count and passed the source
boundary audit. Distance and normal checks combine continuous quadrature and
sampled statistics; both must hold for a pass.

## Interpretation

- On torus 0-12, the frozen rule loses on every view (0/8 strict SSE wins).
  On rounded_cube 7-16 it wins the image metrics on all views but fails the
  continuous distance check on all views. These failures mirror the earlier
  finding that geometry-only subsets cannot match stock continuous surface
  metrics on most second-asset stages.
- The Monkey 5/5 sampled-gate result depends on fixture-specific exchange
  geometry and on directions/weights inspected on that fixture. Without a
  selector that adapts across assets or an asset-independent construction
  rule, the static form does not support a general method claim.

## Scope and limits

Structural and image measurement on two small closed repository assets
(1,152 and 1,200 faces), one midpoint per stage, frozen weights not retuned
for these assets, same CPU rasterizer, metric code and deterministic surface
quadrature. No uncertainty interval, hardware timing, independent confirmation
asset, or novelty claim. Receipt:
`out/endpoint-static-multiview-transfer-20261222.json` (create-only, 62.8 s).
Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_static_multiview_transfer.py
```

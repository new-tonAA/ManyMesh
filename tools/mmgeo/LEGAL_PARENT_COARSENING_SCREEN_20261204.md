# Legal parent-coarsening screen — 2026-12-04

## Decision

The one-step local parent-coarsening mechanism is closed on the saved Pirate
development graph.  All nine legal replacements reduce the selected cut below
the 2,756-face baseline, but every one is far outside the fixed quality floor
against the same-face meshoptimizer v1.3 control.  None is a performance-quality
Pareto point.

This is a local negative result, not a claim that every possible hierarchy
construction or measured cost controller fails.  It does remove the cheapest
remaining way to obtain a lower-cost cut from this existing DAG without
changing its topology or boundaries.

## Frozen protocol

- Input: the saved `selector-threshold-cuts-20261204` Pirate graph and MMLG;
  source reference is the 5,010-face source PLY.
- Candidate generation: enumerate every selected internal node whose direct
  children are all selected, replace that child set with the parent, and export
  one candidate.  No candidate combinations are composed.
- Hardware: Intel Iris Xe Graphics, D3D12 driver `31.0.101.4502`.
- Raster: 256×256 grayscale MSAA4, three fixed eyes, three batches of 16
  timestamped frames; quality is source-relative PSNR, SSIM, achromatic
  LDR-FLIP, and silhouette XOR.
- Comparator: the unmodified meshoptimizer v1.3 2,756-face cut.  A candidate
  must remain within ±0.10 dB worst/mean PSNR, ±0.001 SSIM, +0.0001 FLIP and
  +0.0001 silhouette XOR, while reducing GPU p50 by at least 5%.

## Results

The baseline is 45.6920 dB mean PSNR, 0.999033 mean SSIM, 0.002106 mean
LDR-FLIP, and 0.119896 ms GPU p50.  The existing ManyMesh cut is 31.3629 dB
and 0.117682 ms, so the parent alternatives remain in the same low-quality
family.

| Candidate | Faces | Δ mean PSNR (dB) | Δ mean FLIP | GPU p50 ratio | Gate |
|---|---:|---:|---:|---:|---|
| parent 0146 | 2,752 | −14.3349 | +0.012111 | 0.9911 | fail |
| parent 0147 | 2,752 | −14.3249 | +0.012074 | 1.0000 | fail |
| parent 0150 | 2,748 | −14.3717 | +0.012196 | 0.9907 | fail |
| parent 0151 | 2,752 | −14.3292 | +0.012089 | 0.9900 | fail |
| parent 0152 | 2,754 | −14.3538 | +0.012113 | 0.9887 | fail |
| parent 0163 | 2,710 | −14.5272 | +0.013621 | 0.9739 | fail |
| parent 0164 | 2,664 | −14.3291 | +0.012067 | 0.9991 | fail |
| parent 0166 | 2,746 | −14.3291 | +0.012067 | 1.0022 | fail |
| parent 0172 | 2,732 | −14.3291 | +0.012067 | 1.0026 | fail |

The full per-view receipt, topology checks, candidate hashes and gate decision
are in [`analysis.json`](../../out/legal-parent-coarsening-20261204/analysis.json)
and [`multiview_hardware.json`](../../out/legal-parent-coarsening-20261204/multiview_hardware.json).
All nine candidates preserved the baseline directed boundary and had zero
duplicate or non-manifold faces in the export audit.

## Reproduction

```powershell
python tools/mmgeo/probe_legal_parent_coarsening.py `
  --graph out/selector-threshold-cuts-20261204/lod_graph.json `
  --mmb out/selector-threshold-cuts-20261204/lod_graph.mmb `
  --source-ply out/selector-threshold-cuts-20261204/source.ply `
  --out out/legal-parent-coarsening-20261204

python tools/mmgeo/bench_multiview_quality_floor_gpu.py `
  --candidate source=out/selector-threshold-cuts-20261204/source.ply `
  --candidate meshopt=out/selector-threshold-cuts-20261204/meshopt_2756.ply `
  --candidate manymesh=out/selector-threshold-cuts-20261204/selected_ratio_0.55.ply `
  --candidate p0146=out/legal-parent-coarsening-20261204/parent_0146.ply `
  --candidate p0147=out/legal-parent-coarsening-20261204/parent_0147.ply `
  --candidate p0150=out/legal-parent-coarsening-20261204/parent_0150.ply `
  --candidate p0151=out/legal-parent-coarsening-20261204/parent_0151.ply `
  --candidate p0152=out/legal-parent-coarsening-20261204/parent_0152.ply `
  --candidate p0163=out/legal-parent-coarsening-20261204/parent_0163.ply `
  --candidate p0164=out/legal-parent-coarsening-20261204/parent_0164.ply `
  --candidate p0166=out/legal-parent-coarsening-20261204/parent_0166.ply `
  --candidate p0172=out/legal-parent-coarsening-20261204/parent_0172.ply `
  --output out/legal-parent-coarsening-20261204/multiview_hardware.json

python tools/mmgeo/analyze_legal_parent_coarsening.py `
  --manifest out/legal-parent-coarsening-20261204/manifest.json `
  --hardware out/legal-parent-coarsening-20261204/multiview_hardware.json `
  --output out/legal-parent-coarsening-20261204/analysis.json
```

The probe script SHA-256 is
`98d058ceeb17b15a50a43a01536130f168a4a084a5cad43b6f1e9e795bc1daaa`;
the analyzer SHA-256 is
`5d21b1e70c321e9124f53a9ac3bce6c053ab903decc6d5be5746dfd753e97f21`.
The manifest, hardware receipt and analyzed gate receipt are respectively
`c9687b6e21700d7c73254add6ae3178398978aa47a1c2f1684c90ba88c5a7735`,
`b9c0aa773807d4efebe3dfc1699e5c23db25abade75286c87f56a6db723f553a`, and
`81d7e76e0bf48306c1ad6039415323b42a26a1ba2144eea48ccbd44727a990d1`.

The two-asset follow-up is recorded in the [cross-asset screen](LEGAL_PARENT_COARSENING_CROSS_ASSET_20261204.md).


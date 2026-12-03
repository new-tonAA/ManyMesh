# Legal parent-coarsening cross-asset screen — 2026-12-04

## Decision

The local parent-coarsening route is closed across two development assets.  We
enumerated every one-step legal replacement in the current DAG cut for Pirate
(9 candidates) and Monkey (11 candidates), then measured every candidate on
the Iris Xe/D3D12 multi-view harness.  **0/20** candidates passed the frozen
quality-and-cost gate against the same-face meshoptimizer control.

This is stronger than the earlier Pirate-only probe, but it still closes only
one-step alternatives in two existing hierarchies.  It does not claim that a
new hierarchy construction or a different measured cost controller is
impossible.

## Frozen gate and hardware

Each candidate had to stay within ±0.10 dB mean and worst-view PSNR, ±0.001
mean and worst-view SSIM, +0.0001 mean and worst-view LDR-FLIP, and +0.0001
mean and worst-view silhouette XOR relative to meshoptimizer, while reducing
GPU p50 by at least 5%.  The geometry exporter checked the exact directed
boundary, duplicate faces, degenerate faces and non-manifold edges before
capture.

The capture used Intel Iris Xe Graphics, D3D12 driver `31.0.101.4502`,
256×256 grayscale MSAA4, three fixed eyes, and three batches of 16 timestamped
frames.  It is desktop hardware evidence, not a phone or complete-frame-time
measurement.

## Aggregate result

| Asset | Source / candidate faces | Candidates | Meshopt mean PSNR | Best candidate Δ mean PSNR | Fastest candidate p50 ratio | Gate passes |
|---|---:|---:|---:|---:|---:|---:|
| Pirate | 5,010 / 2,756 | 9 | 45.6920 dB | −14.3249 dB | 0.9739 | 0 |
| Monkey | 15,744 / 8,660 | 11 | 36.2217 dB | −1.7297 dB | 1.0034 | 0 |

For Pirate, the fastest candidate was still 2.61% slower than the quality
comparator after the gate is applied (the p50 ratio is 0.9739 only for the
low-quality parent 0163; its quality loss is −14.5272 dB).  For Monkey, every
candidate was slower than meshoptimizer; the best-quality parent 0180 was
−1.7299 dB at a 1.0034 p50 ratio.  Thus the lower triangle count does not
translate into a stable GPU-time reduction on this adapter.

## Receipts

Pirate:

- [candidate manifest](../../out/legal-parent-coarsening-20261204/manifest.json)
- [hardware capture](../../out/legal-parent-coarsening-20261204/multiview_hardware.json)
- [gate analysis](../../out/legal-parent-coarsening-20261204/analysis.json)

Monkey:

- [candidate manifest](../../out/legal-parent-coarsening-monkey-20261204/manifest.json)
- [hardware capture](../../out/legal-parent-coarsening-monkey-20261204/multiview_hardware.json)
- [gate analysis](../../out/legal-parent-coarsening-monkey-20261204/analysis.json)
- [current-source DAG](../../out/selector-monkey-20261204/lod_graph.json)

The current probe and analyzer are reproducible with:

```powershell
python tools/mmgeo/probe_legal_parent_coarsening.py `
  --graph <graph.json> --mmb <lod_graph.mmb> --source-obj <source.obj> `
  --source-ply-output <source_imported.ply> --out <candidate-dir>

python tools/mmgeo/analyze_legal_parent_coarsening.py `
  --manifest <candidate-dir>/manifest.json `
  --hardware <candidate-dir>/multiview_hardware.json `
  --output <candidate-dir>/analysis.json
```

The exact source DAGs and all 20 candidate PLY hashes are recorded in the two
manifests.  The measurement scripts also record the adapter, eyes, frame
counts, and per-view metrics in the hardware receipts.


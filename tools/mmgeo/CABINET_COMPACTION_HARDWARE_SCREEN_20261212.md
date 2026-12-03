# Cabinet cut-local compaction hardware screen (2026-12-12)

## Decision

Cut-local vertex compaction is a useful zero-quality-loss performance baseline,
but this larger asset still does not turn fewer payload bytes into a stable
draw-time reduction. On the 10,184-face Chinese cabinet cut, ManyMesh reduced
the vertex payload from 299,208 B to 135,528 B (54.7% fewer bytes) and the
interleaved upload proxy improved 21.63%. The paired offscreen GPU draw p50
changed by only 0.31%. A same-face meshoptimizer control reduced its payload by
29.1% and changed draw p50 by 0.55%. Both pairs rendered byte-identical images.
This remains engineering, not a SIGGRAPH method or a complete-frame/mobile
claim.

## Frozen protocol

- Asset and reference: `chinese_cabinet`, the same PolyHaven development asset
  and source-render protocol as the [multi-budget frontier](MULTI_BUDGET_HARDWARE_FRONTIER_CHINESE_CABINET_20261212.md).
- Candidate cuts: the exact 10,184-face ManyMesh and same-face meshoptimizer
  PLYs from that report.
- Operation: retain only the vertices referenced by the cut; the expanded
  control pads the same interleaved vertex record to the 12,467-vertex source
  payload. No indices, positions, normals, UVs, or triangles change.
- Hardware: Intel Iris Xe integrated GPU through D3D12, 256x256 offscreen
  MSAA4, 24 frames, 3 batches, 5 draw repeats, and 40 upload samples after six
  warmups.
- Gate: paired compact/expanded images must be byte-identical before timing is
  reported.

## Results

| Cut | Compact vertices | Expanded vertices | Compact bytes | Upload p50 compact/expanded | Upload delta | Draw p50 compact/expanded | Draw delta | Images |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| ManyMesh 10,184 faces | 5,647 | 12,467 | 135,528 / 299,208 | 0.2191 / 0.2795 ms | -21.63% | 0.10182 / 0.10151 ms | +0.31% | identical |
| Meshoptimizer 10,184 faces | 8,842 | 12,467 | 212,208 / 299,208 | 0.2603 / 0.2773 ms | -6.17% | 0.14719 / 0.14638 ms | +0.55% | identical |

The upload number is a `create_buffer_with_data` proxy, not a complete frame
trace. The draw pass still processes the same triangle and index count, so a
stable GPU-ms improvement is not expected from unused-slot removal alone.

## Receipts

| Artifact | SHA-256 |
| --- | --- |
| ManyMesh raw receipt | `e7322a216416fcfff828b6c15ef0f51f5c00eff66030e0f30318960155f49bb8` |
| Meshoptimizer raw receipt | `d017872edfc09db361a4927cb2473cfbf289c9a708c34e83e5df307ec738e110` |
| Benchmark script | `8516e916aa5cac07a0a5e9dbd9708c5b7d58a8d0499b0380e1e1b59e7c97b9da` |

Raw JSON files are retained under
`out/chinese-cabinet-frontier-20261212/`.

## Limits

This is a development asset and a desktop offscreen proxy. It is not a phone,
power, complete-frame, or held-out result. Compaction is kept as a strict
quality-preserving byte/residency baseline; no novelty or frame-time claim is
made.

# Global-root draw-count proxy on Chinese armchair — 2026-12-04

## Decision question

Would a whole-object root mesh make the current 33-node armchair cut faster by
replacing many local draws with one draw at the same geometry?  This is a
screen for a possible two-tier hierarchy (local ManyMesh cut near, global root
far), not a production `.mmb` change or a novelty claim.

## Frozen isolation test

- Geometry: the exact 1,337-face normal-parity armchair cut already used by the
  hardware screen.
- One-draw arm: the assembled PLY in one indexed draw.
- Many-draw arm: the same triangles split into 33 indexed PLY chunks, one draw
  per chunk. The chunk exporter preserves the complete triangle multiset and
  reports 1,337 total faces.
- Hardware: Intel Iris Xe Graphics, D3D12, driver `31.0.101.4502`.
- Raster: 256x256, grayscale, MSAA 4x, three fixed eyes, 32 frames and five
  batches per eye (480 timestamped samples per arm).

## Result

| Arm | Draws | Faces | p50 GPU (ms) | p95 GPU (ms) | Mean GPU (ms) |
|---|---:|---:|---:|---:|---:|
| One assembled draw | 1 | 1,337 | **0.130859** | 0.137398 | 0.131749 |
| Same geometry split into chunks | 33 | 1,337 | 0.130521 | **0.134898** | **0.130539** |

The 33-draw arm is only **0.26% lower** at p50 in this run, well inside the
variation of this offscreen microbenchmark and far below the frozen 5% cost
gate. Therefore draw count alone does not justify adding a global root. This
does not measure CPU submission, culling, complete frame time, or a phone; it
only removes the geometry and quality variables to isolate the draw path.

The global-root hypothesis remains open only if its construction changes the
geometry/culling or complete-frame workload, not as a simple 33-to-1 draw
replacement. Do not modify the public format based on this proxy.

## Reproduction

```powershell
$env:PYTHONPATH = "tools/mmgeo"
python tools/mmgeo/export_draw_chunks.py `
  out/selector-chinese-armchair-20261205/selected_fair.ply `
  --chunks 33 `
  --out out/armchair-cost-aware-screen-20261204-v1/selected_chunks_v2

python tools/mmgeo/bench_multidraw_gpu.py `
  --combined out/selector-chinese-armchair-20261205/selected_fair.ply `
  --chunk-dir out/armchair-cost-aware-screen-20261204-v1/selected_chunks_v2 `
  --output out/armchair-cost-aware-screen-20261204-v1/multidraw_repeat.json `
  --frames 32 --batches 5
```

| Artifact | SHA-256 |
|---|---|
| Repeated hardware receipt | `F3D64D8366A19816C79AD8864DB4AFCA4AB0FEE679ED38630B3D723205CF410C` |
| Chunk manifest | `0C938BD1AAB411DA33726A45CF43803B0819D158202F253F9CADE30E5BD90C6A` |
| Chunk exporter | `ED95F7874B424DB0AED13486BA66832139B1EFC19138A2FBFFABFB2D98F001` |
| Multidraw harness | `2141497F6585EF8639B1EE762D30FD7708BC9FDB0560D992F994B879B47A8954` |


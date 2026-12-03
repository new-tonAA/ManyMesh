# MMB page-locality screen (2026-12-04)

## Decision

Lossless node reordering is **not** a SIGGRAPH method candidate.  A
level-major order can make small (4 KiB) range pages more local on some large
graphs, but the effect is not stable across assets and disappears at the
repository's 64 KiB page size.  It changes no vertex, index, node payload, or
quality data; this is a streaming-layout control only.

The frozen screen used the stored cut in ten existing v7 MMB graphs.  The gate
for advancing this control was a 10% median byte reduction with no more than
one asset regression at the page size used by the runtime.  It failed:

| Page size | Median fetched-byte change | Weighted total change | Graphs improved |
|---:|---:|---:|---:|
| 4 KiB | −4.25% | −14.21% | 6/10 |
| 16 KiB | +2.55% | −4.18% | 3/10 |
| 64 KiB | 0.00% | −2.87% | 1/10 |

The weighted 4 KiB number is dominated by the large cloth graph; three smaller
graphs regress.  The 64 KiB row is the relevant default and has no median
benefit.  Subtree order was worse than the current order on this cohort.

## Method and audit

`analyze_mmb_page_locality.py` parses the existing v4–v7 serialization,
replays the stored accumulated-error cuts and the stored `selectedNodes`, and
simulates the production contiguous-page planner at 4/16/64 KiB.  The
candidate order is `(level, originalNodeId)`; the control preserves the
serialized order.  `reorder_mmb_nodes.py` is a lossless rewriter that remaps
roots, leaves, parent/child IDs, and the offset table while preserving every
node payload and total file size.

The original and reordered files were passed through the existing
`StreamingLodGraph` parser and `readPage` path for the cloth, current-monkey30,
and GlassBrokenWindow graphs.  All node records and page reads were accepted;
the validator reported 2,011/799, 413/154, and 32/12 nodes/pages respectively.
This validates binary compatibility, not hardware network throughput.

No image capture is needed for this control: the node payloads and geometry
indices are byte-preserved.  A production integration would still need to
remap any diagnostic JSON's node IDs and measure real Range latency; neither is
claimed here.

## Reproduction

```powershell
python tools/mmgeo/analyze_mmb_page_locality.py `
  out/attrfix-cloth-05/lod_graph.mmb `
  out/attrfix-monkey-03/lod_graph.mmb `
  out/attrfix-sphere-05/lod_graph.mmb `
  out/base-cut-bc2-ancestry-preflight-20261202/crystalline_iceplant/lod_graph.mmb `
  out/current-monkey30/lod_graph.mmb `
  out/khronos-glass-multiview-20261204/lod_graph.mmb `
  out/stream-rate-distortion-preflight-20261127/84736/lod_graph.mmb `
  out/targetbudget-repeat-control-20261116/rep-01/monkey-g8/lod_graph.mmb `
  out/targetbudget-repeat-control-20261116/rep-01/pirate-g8/lod_graph.mmb `
  out/torus-final/lod_graph.mmb `
  --output out/mmb-page-locality-20261204.json
```

The raw JSON is an ignored experiment artifact.  The screen does not change
the `.mmb` format, C++ API, or production renderer.

| Artifact | SHA-256 |
|---|---|
| `analyze_mmb_page_locality.py` | `fbb4d8670ec11e5a28a73edca678bd8d7139fc87c063fd70c4479d1a12ac7713` |
| `reorder_mmb_nodes.py` | `876c1d0b9e421edea676f675fabf74871561f65869a5ffa0babd99146a0a4dc1` |

# Stream-local vertex compaction audit (2026-12-14)

## Decision question

The existing cut-local remap removes unused source-vertex slots without
changing any triangle, position, normal, or UV.  Does that zero-quality-loss
memory reduction also reduce the bytes that a progressive MMB cut must fetch?
This is an engineering audit for the single performance-first research line;
it is not a new hierarchy algorithm or a SIGGRAPH claim.

## Frozen accounting

- Inputs are the already-reviewed 50% cuts from the bronze-ray and Chinese
  armchair compaction screen.  No graph, selection, or renderer input changed.
- `tools/mmgeo/audit_mmb_page_accounting.py` walks the serialized MMB node
  offset table and marks every page containing a selected node.
- A page is fetched in full.  The audit reports request count and selected node
  payload for 1, 4, 16, 64, and 256 KiB pages.
- This is lower-level byte accounting, not a network benchmark.  It excludes
  HTTP/TLS/cache overhead and does not propose a new `.mmb` encoding.

The source-position slot fraction is a separate exact remap fact.  The page
payload fraction is measured against the serialized node payload, so it does
not pretend that a smaller selected vertex table can be inserted into the
existing immutable MMB blob.

## Results

| Asset / cut | MMB | Source vertices | Used source vertices | Slots saved | 1 KiB pages (requests / payload) | 4 KiB | 16 KiB | 64 KiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| bronze ray, 922 faces | 82,360 B | 935 | 450 | 51.9% | 6 / 12,824 B | 6 / 21,304 B | 3 / 43,232 B | 2 / 74,836 B |
| Chinese armchair, 1,337 faces | 142,056 B | 1,451 | 782 | 46.1% | 29 / 24,836 B | 20 / 70,004 B | 8 / 125,532 B | 2 / 130,480 B |

The prior compaction screen counted generated slots as well and reported 53.0%
and 49.5% total-slot reductions.  This audit intentionally separates source
positions from generated vertices: the MMB page table still carries node and
generated-vertex records, so source-slot savings are not equal to wire savings.

At the default 64 KiB page size, the selected node pages cover essentially the
whole node payload (bronze 74,836 B; armchair 130,480 B).  Therefore the current
format cannot claim a streaming reduction merely because the cut-local table
has fewer vertices.  Smaller pages expose a possible locality trade, but they
increase range requests and still require an encoding change to omit unused
source positions.  No network or complete-frame timing claim follows.

## Reproduction

```text
python tools/mmgeo/audit_mmb_page_accounting.py \
  --case bronze=out/bronze-compaction-screen-20261211/lod_graph.mmb:out/bronze-compaction-screen-20261211/lod_graph.json \
  --case armchair=out/armchair-compaction-screen-20261211/lod_graph.mmb:out/armchair-compaction-screen-20261211/lod_graph.json \
  --out out/stream-local-vertex-compaction-audit-20261214.json
```

Input hashes:

| Asset | MMB SHA-256 | graph JSON SHA-256 |
|---|---|---|
| bronze ray | `e1e5220e2c9509e0d1859336137342c5a0c6bb402a355d9786357aa2e1009454` | `8bc9bbe328c350eb5ec16848fc9cfbf533761e190d4783ffd68a8c508241b79a` |
| Chinese armchair | `9c63ee2e82c5d617b84b94d1956d393eab920638b76563df04d97caa35a4c63` | `61fa45db2b305493b6f19bb9100f71f4bbc49376dec52bd08613e769c2eba06b` |

## Decision and limits

Keep cut-local compaction as a zero-quality-loss residency baseline.  Close
the stronger hypothesis that it already proves a streaming win: at 64 KiB it
does not reduce selected node pages, and the smaller-page result is only an
offline locality signal.  A future byte-reduction experiment would need an
explicit, separately reviewed format change that stores selected source
positions sparsely; it must then be tested against Draco/meshopt and a real
range-transfer trace.  Until that gate passes, do not call compaction a
SIGGRAPH contribution, a mobile result, or a frame-time improvement.

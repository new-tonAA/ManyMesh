# Cut-local vertex compaction screen (2026-12-11)

## Decision question

Can ManyMesh reduce the resident vertex payload for a selected cut without
changing its geometry or image, using the existing `compactLodSelection` API?
This is a performance and memory baseline for the one active quality-constrained
cost line. It is not presented as a SIGGRAPH algorithm: cut-local remapping is
standard engineering, and the screen does not measure a complete frame or a
phone.

## Frozen protocol

- Assets: the same PolyHaven development entries used by the multi-budget
  frontier: `bronze_ray_statue` and `chinese_armchair`.
- Graph: default balanced DAG, `--levels 10 --ratio 0.7 --cluster-verts 128
  --cluster-tris 128 --dag-group 8`, with the 50% target cut selected by the
  existing camera-aware selector. The source graph and selected geometry are
  unchanged; only the cut's vertex indexing is compacted.
- Operation: `compactLodSelection(graph, selection, { .compactSourceVertices =
  true })`. It remaps used source ids densely and appends only generated
  vertices referenced by the cut. No vertex positions, normals, UVs, or
  triangles are altered.
- Correctness gate: the existing ManyMesh compaction tests require valid
  indices, exact assembled triangles, and equality of the compacted geometry.
  The native test run for this screen reported 97 passed and one optional HTTP
  test skipped.
- Cost accounting: report vertex slots and payload bytes at representative
  12-byte position-only and 32-byte position+normal+UV strides. A separate
  interleaved upload/draw probe measures buffer-creation and offscreen GPU
  timing, but not complete frame time, power, or phone behavior.

## Results

| Asset | Source + generated vertices | Used by cut after compaction | Slots saved | Payload saved at 12 B/vertex | Payload saved at 32 B/vertex |
|---|---:|---:|---:|---:|---:|
| bronze ray, 922 faces | 1,009 | 474 | 535 (53.0%) | 6,420 B (53.0%) | 17,120 B (53.0%) |
| chinese armchair, 1,337 faces | 1,547 | 782 | 765 (49.5%) | 9,180 B (49.5%) | 24,480 B (49.5%) |

The bronze cut uses 450 of 935 source vertices and 24 of 74 generated vertices.
The armchair cut uses 782 of 1,451 source vertices and no generated vertices.
Because compaction is a bijective index remap, the rendered geometry is exactly
the same as the uncompact cut; there is no quality trade to optimize. The
measured benefit is lower cut-local vertex residency and transfer, not fewer
triangles or a lower vertex-shader invocation count by itself.

An interleaved, five-warmup Iris Xe/D3D12 upload-and-draw probe confirmed that
the byte reduction does not automatically become a frame-time win at these
small asset sizes:

| Asset | Compact upload p50 | Expanded upload p50 | Upload delta | Compact draw p50 | Expanded draw p50 | Draw delta |
|---|---:|---:|---:|---:|---:|---:|
| bronze ray | 0.1484 ms | 0.1500 ms | -1.07% | 0.11008 ms | 0.11065 ms | -0.52% |
| chinese armchair | 0.1403 ms | 0.1383 ms | +1.48% | 0.13349 ms | 0.13198 ms | +1.14% |

Both paired draw images were byte-identical. The signs reverse between assets
and all differences are within this small-buffer timing noise, so no GPU-ms
improvement is claimed.

## Reproduction

```text
mmgeo <geometry.obj> --out <out-dir> --mode dag --levels 10 --ratio 0.7 \
  --target-ratio-cut 0.55 --cluster-verts 128 --cluster-tris 128 \
  --dag-group 8 --tier balanced --dump-format ply --write-dag 1 --write-json 1
```

The command prints both the global graph vertex count and the compact cut
count. Raw artifacts are retained in the ignored `out/` tree:

- `out/bronze-compaction-screen-20261211/`
- `out/armchair-compaction-screen-20261211/`

| Artifact | SHA-256 |
|---|---|
| bronze DAG JSON | `8bc9bbe328c350eb5ec16848fc9cfbf533761e190d4783ffd68a8c508241b79a` |
| bronze DAG MMB | `e1e5220e2c9509e0d1859336137342c5a0c6bb402a355d9786357aa2e1009454` |
| bronze selected PLY | `69c1a7a9a09b5cd81a0e8c09e4e17b7770886f81368df81df37cc5d509564f2a` |
| armchair DAG JSON | `61fa45db2b305493b6f19bb9100f71f4bbc49376dec52bd08613e769c2eba06b` |
| armchair DAG MMB | `9c63ee2e82c5d617b84b94d1956d393eab920638b76563df04d97caa35a4c63` |
| armchair selected PLY | `a7d746337c1591740c48243c6705d3a6c48ea20e648d5ff5d9492443342a3f71` |
| upload/draw probe | `8516e916aa5cac07a0a5e9dbd9708c5b7d58a8d0499b0380e1e1b59e7c97b9da` |

## Decision and limits

Keep cut-local compaction as an implementation baseline for any future cost
measurement. It establishes a zero-quality-loss byte reduction, but it does
not establish a frame-time win, a mobile result, or novelty. A paper-level
candidate still needs a new hierarchy/cut construction that beats
meshoptimizer on held-out assets at equal complete cost. The upload/draw probe
is only a small-buffer desktop proxy; a larger scene or native streaming trace
would be needed to establish a transfer or residency win. Do not convert these
byte counts into a general GPU-ms or mobile claim.

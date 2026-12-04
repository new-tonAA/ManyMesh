# Per-node quality frontier preflight (2026-12-04)

## Decision question

Can the saved ManyMesh DAG be turned into the measured per-node quality
receipt required by the active quality-constrained cost selector, without
scoring isolated nodes as if they were complete assets?

This is measurement plumbing, not a new simplification method.  For each DAG
node, the helper starts from the stored legal cut and replaces only the path
needed to include that node.  Sibling coverage, root coverage, and the
ancestor/descendant exclusion are checked before the complete mesh is written.
The resulting meshes are then scored with the existing three-view Iris
Xe/D3D12 harness, using the source mesh as the image reference.

## Frozen inputs

- Development asset: PolyHaven `chinese_armchair`, 2,675 source triangles.
- DAG: `out/armchair-quality-frontier-20261210/lod_graph.json` and its MMB,
  stored cut 1,337 triangles, 23 roots, 159 nodes.
- Views: `(1.3, 0.55, 2.8)`, `(-1.3, 0.55, 2.8)`, and `(0, 1.4, 2.8)`.
- Raster: 256x256 grayscale, 4x MSAA, 16 timestamped frames, 3 batches.
- Device: Intel Iris Xe Graphics, D3D12, driver `31.0.101.4502`.
- Normals: the repository's area-weighted `recompute_ply_normals.py` pass;
  zero normals from the OBJ are not accepted.

The first run was rejected because the input OBJ carried no normals and the
frontier PLYs therefore rendered with zero lighting normals.  After the normal
pass, the run was repeated from scratch; only the corrected receipt is used
below.

## Result

All **159/159** requested targets produced a legal whole-asset cut.  Face
counts ranged from 1,145 to 1,423.  The stored 1,337-face cut is represented by
`node_0002` (several leaf targets intentionally produce the same cut).

The equal-face comparison against the existing official meshoptimizer control
is not a pass:

| arm | faces | p50 GPU ms | mean PSNR | mean SSIM | mean LDR-FLIP | mean silhouette XOR |
|---|---:|---:|---:|---:|---:|---:|
| meshoptimizer control | 1,337 | 0.126302 | 52.2462 dB | 0.999149 | 0.000878 | 0.000483 |
| node_0002 frontier cut | 1,337 | 0.135365 | 32.8249 dB | 0.990974 | 0.013109 | 0.002569 |

Relative to meshoptimizer, this frontier cut is **7.18% slower**, loses
**19.42 dB PSNR**, loses **0.00818 SSIM**, and has **0.01223 higher FLIP**.
This is a negative control for the existing ManyMesh hierarchy, not evidence
against every possible official-hierarchy controller.

The best frontier row by mean FLIP was `node_0001` at 1,381 faces, but it still
had 0.008100 mean FLIP and 37.56 dB PSNR; it is not an equal-face or
quality-floor pass. No row is admitted as a Pareto improvement.

## Reproduction and hashes

```powershell
python tools/mmgeo/test_generate_node_quality_frontier.py
python tools/mmgeo/generate_node_quality_frontier.py `
  --graph out/armchair-quality-frontier-20261210/lod_graph.json `
  --mmb out/armchair-quality-frontier-20261210/lod_graph.mmb `
  --source-obj out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj `
  --output-dir out/armchair-node-frontier-20261204
```

The hardware receipt was generated with
`tools/mmgeo/bench_multiview_quality_floor_gpu.py`, with the source PLY first
and all `node_*.ply` files appended as candidates.  Raw artifacts stay in the
ignored `out/` tree:

- `out/armchair-node-frontier-20261204/frontier_receipt.json`
- `out/armchair-node-frontier-20261204/multiview_hardware.json`

| artifact | SHA-256 |
|---|---|
| frontier generator | `18042acce5ef93fd0fc3d6ec5284c5c3fe9c8ce78831d8632cdac91696b1a9d3` |
| unit test | `f20f85d490307d33165a1309735dc10f8dcc28945c5584fff3ddc6672e8b42ce` |
| legal-cut receipt | `feed8e77a85a4a541f08ac217183ddf1f86394594186fe271f29934b89b24e55` |
| corrected hardware receipt | `85d17c0d0b967bd3526f27c483436379beb43c289560f185c7a7068fe34da3e1` |

## Limits and next gate

This closes no SIGGRAPH direction.  It proves that measured whole-asset
per-node receipts can be generated and checked for the current ManyMesh DAG,
but the active hypothesis is specifically an **official meshoptimizer v1.3
hierarchy** with a complete-cost controller.  That hierarchy is not supplied
by this preflight.  The next valid experiment must either materialize that
official hierarchy or explicitly redirect the active hypothesis; it must then
compare equal-face and equal-complete-frame-time cuts on untouched assets.

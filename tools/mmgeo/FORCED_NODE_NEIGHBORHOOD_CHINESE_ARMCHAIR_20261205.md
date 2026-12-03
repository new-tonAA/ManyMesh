# Forced-node neighborhood screen — Chinese armchair — 2026-12-05

## Question

Can a single legal node replacement rescue the current ManyMesh cut without
constructing a new hierarchy? This screen exhaustively forces every one of the
150 nodes in the saved `chinese_armchair` DAG, while leaving the stored cut
unchanged outside that node's subtree. Each output is a complete legal
whole-scene cut; the losses are measured directly and are **not** treated as
additive per-node values.

## Protocol

The source, meshoptimizer control, camera eyes, 256×256 grayscale MSAA 4×
capture, three batches of 16 frames, and Iris Xe/D3D12 adapter are identical
to the [armchair matched-face screen](MULTIVIEW_HARDWARE_UNTOUCHED_CHINESE_ARMCHAIR_20261205.md).
The stored cut has 1,337 faces. Forced candidates range from 1,133 to 1,423
faces; this is an admissible-neighborhood search, not an equal-face ranking.
The declared quality floor is non-inferior mean and worst-view PSNR, SSIM,
LDR-FLIP, and silhouette XOR, with a 5% p50 GPU reduction required for a
full pass.

## Result against meshoptimizer

| Candidate | Faces | Mean PSNR delta | Mean LDR-FLIP delta | p50 cost ratio | Quality pass | Full pass |
|---|---:|---:|---:|---:|---:|---:|
| Stored ManyMesh cut | 1,337 | −5.8709 dB | +0.004368 | 1.0453× | no | no |
| Best PSNR forced node (`0001`) | 1,381 | −1.5818 dB | +0.000225 | 1.0582× | no | no |
| Fastest forced node (`0137`) | 1,199 | −6.4537 dB | +0.005197 | 1.0249× | no | no |
| All 150 forced nodes | 1,133–1,423 | **0/150** | **0/150** | fastest 1.0249× | **0/150** | **0/150** |

The best local candidate remains 1.5818 dB below meshoptimizer and no
candidate is even 5% faster. Some candidates improve silhouette XOR locally,
but none satisfies the complete metric bundle. This closes the single-node
neighborhood around the current hierarchy on this asset.

## Reproduction

```powershell
python tools/mmgeo/export_forced_node_cuts.py `
  --graph out/selector-chinese-armchair-20261205/lod_graph.json `
  --mmb out/selector-chinese-armchair-20261205/lod_graph.mmb `
  --source-obj out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj `
  --out out/forced-node-neighborhood-chinese-armchair-20261205
```

Normalize the source and meshoptimizer PLYs as well as each `forced_*.ply` with
`recompute_ply_normals.py`, then pass the normalized source, meshoptimizer,
stored cut, and all `forced_*_fair.ply` files to
`bench_multiview_quality_floor_gpu.py`, with the normalized source as the first
candidate so it is the reference image. The generated manifest and hardware receipt are
ignored build artifacts; their hashes are recorded below.

## Hashes and decision

| Artifact | SHA-256 |
|---|---|
| Export script | `0e754fe10c7266265061a12e8b855ed28c8a46139dd8d3ce6dd3aeb8085cffee` |
| Forced-cut manifest | `b9f2d780362bc29ca865e1882162714c902fd60dad50c61c9e73cd8c80cf54b4` |
| Normalized hardware receipt | `6e0a8727c56d6f4ad421caf0ab8ec2c433d7c98a61589a9b5745ce4f102d27e5` |

**Decision:** close the tested single-node cut neighborhood. This does not
close a new hierarchy construction, a context-aware selector with genuinely
per-node local receipts, or a phone/complete-frame study.

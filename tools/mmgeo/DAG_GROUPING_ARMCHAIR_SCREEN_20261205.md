# DAG-parent grouping screen: Chinese armchair — 2026-12-05

## Decision question

Can changing only the number of children merged into each DAG parent recover
the matched-face quality/cost gap on an untouched asset? This is a finite
construction control, not a novelty claim. The cluster limits, simplifier,
source, target ratio, and legal-boundary rules stay fixed; only
`--dag-group` changes.

## Frozen protocol

- Asset: PolyHaven `chinese_armchair`, frozen source OBJ
  `31ed6ab5cfe394f7607e8a19abc37764514c1a3abfbbd2ac54b080d64d26cd23`.
- Source: 2,675 triangles; target cut: exactly 1,337 triangles.
- Builder: Linux `mmgeo` from the existing WSL build; `--mode dag --levels 10
  --ratio 0.55 --target-ratio-cut 0.55 --cluster-verts 128
  --cluster-tris 128 --tier balanced --dump-format ply`.
- Group values were fixed before inspection: 2, 4, 8, and 16. The value 8 is
  the saved baseline used by the armchair hardware screen.
- Strong comparator: the same 1,337-face meshoptimizer cut with matched
  area-weighted normals. The declared quality/cost gate remains the armchair
  gate: no worse mean or worst-view PSNR, SSIM, LDR-FLIP, or silhouette XOR,
  plus at least 5% lower GPU-pass p50.

## Result

All four legal cuts exported **exactly the same normalized geometry**:

| `dag-group` | DAG nodes | levels | selected faces | normalized selected SHA-256 | MMB bytes |
|---:|---:|---:|---:|---|---:|
| 2 | 160 | 11 | 1,337 | `fa59d8d9d504a4f485270728585dacc88779e4a5708cde5a68dba34d6c8cd6c8` | 138,832 |
| 4 | 152 | 8 | 1,337 | `fa59d8d9d504a4f485270728585dacc88779e4a5708cde5a68dba34d6c8cd6c8` | 133,704 |
| 8 | 150 | 8 | 1,337 | `fa59d8d9d504a4f485270728585dacc88779e4a5708cde5a68dba34d6c8cd6c8` | 132,380 |
| 16 | 150 | 8 | 1,337 | `fa59d8d9d504a4f485270728585dacc88779e4a5708cde5a68dba34d6c8cd6c8` | 132,380 |

The `dag-group=8` selected-geometry hash in the table is the normalized
armchair cut used by the hardware receipt and is the same value as the other
rows. The graph and MMB hashes are listed below.

| `dag-group` | `lod_graph.json` SHA-256 | `lod_graph.mmb` SHA-256 |
|---:|---|---|
| 2 | `9c121da794a829bff3e4fdfc9f7420e16f7b0b1e840e9f570571a97e6200748f` | `57ab398d01b00cb7d92c5746533a1a97e2a510ae05059344193659e8911d7c27` |
| 4 | `1c56bcbd782aa4bcedd832b2fe1f3e037a5cd4d04bb46520bc3cfaf5fbb069e7` | `18266943c354aed5fce2bd26e5b1a63865eb326d8f107f4a69b34b6983bb53bd` |
| 8 | `0a2ca78518a91076a45c5e613a792fb7c8b98c6084d5b99a19344600c330d63c` | `92b043fb8c9c4441ede4d5e2edf1d78ac0af6a89da66833d684440ee4bd4c441` |
| 16 | `ce8a6ac1917e187981145d71d7f6cd0a3a30c94711fed09076a87e6dbaed4dc8` | `92b043fb8c9c4441ede4d5e2edf1d78ac0af6a89da66833d684440ee4bd4c441` |

Because the normalized raster geometry is byte-identical, the static quality
metrics are identical to the existing armchair hardware screen: ManyMesh
remains at 33.2748 dB mean PSNR versus 39.1457 dB for meshoptimizer, with
0.004368 higher mean LDR-FLIP and a 4.16% slower offscreen p50. No new timing
claim is inferred from the graph-only variants; the existing PLY harness does
not measure DAG traversal, streaming, or complete-frame time.

## Decision and limits

Close **DAG-parent grouping alone** for this asset and target. It does not
recover quality, and the only byte reduction is an unmeasured serialized-graph
difference. The active performance line therefore still needs a different
hierarchy/cost construction with per-node worst-view receipts. This screen is
not held-out confirmation, mobile evidence, or a SIGGRAPH novelty claim.

## Reproduction

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /root/ManyMesh-build/tools/mmgeo/mmgeo `
  /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj `
  --out /mnt/e/ManyMesh/out/selector-chinese-armchair-g2-20261205 `
  --mode dag --levels 10 --ratio 0.55 --target-ratio-cut 0.55 `
  --cluster-verts 128 --cluster-tris 128 --dag-group 2 `
  --dump-format ply --write-dag 1 --write-json 1 --tier balanced
```

Repeat with `--dag-group 4`, `8`, and `16`, then normalize each `selected.ply`
with `tools/mmgeo/recompute_ply_normals.py` before comparing hashes.

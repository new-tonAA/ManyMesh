# Tile-aware grouping screen - Chinese armchair - 2026-12-06

## Decision question

Can arranging adjacent DAG children by a multi-view projected tile footprint
reduce tile-GPU work while retaining the existing geometry quality? This is a
research-only grouping policy: it keeps cluster leaves, simplifier settings,
boundaries, and parent budgets fixed, and changes only which adjacent children
are grouped before simplification.

## Frozen protocol

- Asset: PolyHaven `chinese_armchair`, source OBJ SHA-256
  `31ed6ab5cfe394f7607e8a19abc37764514c1a3abfbbd2ac54b080d64d26cd23`.
- Builder: DAG mode, 128/128 clusters, `dag-group=8`, 10 requested levels,
  ratio 0.55, balanced quality gate, target cut 1,337 faces.
- New policy: `--tile-aware-grouping 1 --grouping-tile 16`. Group growth stays
  on shared-boundary adjacency, but chooses the neighbor with the smallest
  union of projected 16x16 tiles over the canonical camera and two deterministic
  plus/minus 45-degree world-Y orbit views.
- Comparator: the unmodified saved ManyMesh DAG cut and the same-face
  meshoptimizer control, both with matched area-weighted normals.
- Views and capture: the three fixed armchair eyes at 256x256, 45-degree field
  of view, 4x MSAA, three batches of 16 timestamped frames.
- Hardware: Intel Iris Xe, D3D12, driver `31.0.101.4502`.
- Gate: no worse mean or worst-view PSNR, SSIM, LDR-FLIP, or silhouette XOR
  than meshoptimizer, and at least 5% lower GPU-pass p50.

## Result

The tile-aware graph and MMB bytes changed, but the selected 1,337-face mesh
had the same canonical triangle set as the unmodified ManyMesh cut after a
vertex-position remap. All reported image metrics are therefore identical.

| Arm | Faces | Mean PSNR | Mean SSIM | Mean LDR-FLIP | Mean silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,337 | **39.1457 dB** | **0.996912** | **0.0078751** | **0.0005391** | **0.127839** |
| ManyMesh baseline | 1,337 | 33.2748 dB | 0.991166 | 0.0122433 | 0.0025584 | 0.131615 |
| tile-aware grouping | 1,337 | 33.2748 dB | 0.991166 | 0.0122433 | 0.0025584 | 0.132422 |

Against meshoptimizer, the tile-aware cut still loses 5.8709 dB mean PSNR,
0.0057456 mean SSIM, and 0.0043682 mean FLIP. Its GPU p50 is 3.58% slower,
not 5% faster. The complete quality/cost gate is **0/1**.

## Decision and limits

Close tile-aware grouping alone. It changes hierarchy organization without
changing the actual selected geometry on this asset, so it cannot recover the
quality deficit or expose a performance win. The research-only option remains
explicitly off by default and is not a production renderer or file-format
change. The next active candidate must alter parent geometry or cluster
construction itself, with a quality certificate and complete-cost model; do
not tune tile size on this receipt. This is one development asset and an
offscreen desktop pass, not held-out, phone, or SIGGRAPH evidence.

## Reproduction and receipts

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /root/ManyMesh-build/tools/mmgeo/mmgeo `
  /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj `
  --out /mnt/e/ManyMesh/out/armchair-tile-aware-20261206 `
  --mode dag --levels 10 --ratio 0.55 --target-ratio-cut 0.55 `
  --cluster-verts 128 --cluster-tris 128 --dag-group 8 --tier balanced `
  --tile-aware-grouping 1 --grouping-tile 16 --dump-format ply --write-dag 1 --write-json 1
```

| Artifact | SHA-256 |
|---|---|
| `LodGraph.h` | `cc117611fef7b726a8fcbd7955a92304cc780541e599e57f5e5446baf15e73f4` |
| `LodGraph.cpp` | `8586134d7719e8f6f2a423c56edc02b6ef616d0b84b9a65e16a48d4638d4ee19` |
| `mmgeo` source | `01f15a2d2753d16b7cb21d0f4398a79da1f58aa841095f422c237398f36d2862` |
| Linux `mmgeo` binary | `94c62e792aeb8cfc48a66f3c945a0715f5a1e861c618ee24a14d74ab0ffb0606` |
| Tile-aware DAG JSON | `3ab132619475fe71e0ee2b674e36717e9eb29ae74506b4d6d1e38188353c1946` |
| Tile-aware DAG MMB | `767801853d251ad93e8ace024a24bbd51276b8afd0685e0ff16f82359bbcbab6` |
| Tile-aware normalized PLY | `4409b150e70148a43dd5e14d00b6a8a0790192ea2a6f95e428536f62f193b760` |
| Hardware JSON receipt | `ecbda2e6a34c5238ab81c3fbfbb75c9727a1d13c53f7ec8f7590ebfdd0619ec5` |


# Tile-aware grouping transfer screen - bronze ray statue - 2026-12-08

## Decision question

Does the existing projected-tile parent-grouping policy transfer to a second
untouched asset and reduce tile-related GPU work without changing the quality
floor? The policy and tile size are frozen from the armchair screen; this is a
transfer test, not a tile-size search.

## Frozen protocol

- Asset: PolyHaven `bronze_ray_statue`, source OBJ SHA-256
  `7cc46b4acb7b695fbe1e2b2c24d3ce653e83a2a1c6fe0a3fff6dd3f2741f12ec`.
- Builder: DAG mode, 128/128 clusters, `dag-group=8`, 10 requested levels,
  ratio 0.50, balanced quality gate, target cut 922 faces.
- New policy: `--tile-aware-grouping 1 --grouping-tile 16`, using the canonical
  camera and deterministic plus/minus 45-degree orbit views. All other
  settings match the saved bronze-ray control.
- Comparator: saved default ManyMesh cut and same-face meshoptimizer, with
  matched area-weighted normals.
- Views and capture: the three fixed eyes at 256x256, 45-degree field of view,
  4x MSAA, three batches of 16 timestamped frames.
- Hardware: Intel Iris Xe, D3D12, driver `31.0.101.4502`.
- Gate: exact 922 faces; non-inferior mean and worst-view PSNR, SSIM, LDR-FLIP,
  and silhouette XOR; and at least 5% lower GPU-pass p50.

## Result

The policy produced 48 DAG nodes, 6 levels, 4 roots, and 16 leaves. The
selected 922-face mesh passed topology checks: 20 boundary edges, zero
non-manifold edges, duplicate faces, and degenerate faces. It changed the
hierarchy but worsened both quality and measured cost.

| Arm | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Mean LDR-FLIP | Mean silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 922 | **45.8849 dB** | **44.2521 dB** | **0.999258** | **0.0015852** | **0.0001424** | **0.109922** |
| ManyMesh baseline | 922 | 38.5543 dB | 36.7886 dB | 0.997018 | 0.0031701 | 0.0004018 | 0.110521 |
| tile-aware grouping | 922 | 38.1985 dB | 36.4216 dB | 0.996833 | 0.0032968 | 0.0004171 | 0.112031 |

Against meshoptimizer, tile-aware grouping loses 7.6864 dB mean PSNR and
7.8305 dB in the worst view, loses 0.002425 mean SSIM, adds 0.001712 mean
LDR-FLIP, and adds 0.000275 mean silhouette XOR. GPU p50 is 1.92% slower,
not 5% faster. The complete quality/cost gate is **0/1**.

## Decision and limits

Close tile-aware parent grouping as a transferable performance method. It can
change hierarchy organization, but projected tile unions alone do not preserve
the strong meshoptimizer quality or expose a cost win. Do not tune tile size on
this asset. This is desktop offscreen development evidence, not a phone or
complete-frame result, and it does not establish a SIGGRAPH contribution.

## Reproduction and receipts

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /root/ManyMesh-build/tools/mmgeo/mmgeo `
  /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/bronze_ray_statue/geometry.obj `
  --out /mnt/e/ManyMesh/out/bronze-ray-tile-aware-20261208 `
  --mode dag --levels 10 --ratio 0.5 --target-ratio-cut 0.5 `
  --cluster-verts 128 --cluster-tris 128 --dag-group 8 --tier balanced `
  --tile-aware-grouping 1 --grouping-tile 16 --dump-format ply --write-dag 1 --write-json 1
```

| Artifact | SHA-256 |
|---|---|
| DAG JSON | `1bab25d87edb5042e20c2d34cbbb88c29a127fd106606259c4775b80f5505ece` |
| DAG MMB | `f6aa8aed62926bcc99584fd82e183de55c4e24a26fb0d1e64593265bb97e81ea` |
| Selected PLY | `d7864a6c5a875404c0fb77070b3e7d9daaf3e125c167c1d079d2c27a6e590ba4` |
| Normalized PLY | `072b9dd44f6fe8c62488ea02bfdd5c9595bd33d403cd4e2605123a1f58d67dd3` |
| Hardware JSON receipt | `ff73bbf9a90526e67c46c3440b3b03d727abace153be5941b03085caa81ddbc3` |

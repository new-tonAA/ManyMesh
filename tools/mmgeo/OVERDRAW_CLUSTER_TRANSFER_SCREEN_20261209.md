# Overdraw-aware cluster construction screen - 2026-12-09

## Decision question

Can reordering triangles with meshoptimizer's overdraw optimizer before the
greedy meshlet builder reduce raster work while preserving the existing
quality? The research-only mode uses `meshopt_optimizeOverdraw` with threshold
1.05 and leaves the production greedy default unchanged.

## Frozen protocol

- Assets and budgets: the existing untouched `chinese_armchair` screen at
  1,337 faces and `bronze_ray_statue` screen at 922 faces.
- Construction: `--split-charts 0 --cluster-build overdraw`, with all cluster,
  DAG, simplifier, ratio, and quality-gate settings frozen from the preceding
  unsplit-chart transfer screens.
- Comparator: the saved `splitCharts=0` construction, whose hardware receipts
  already compare the same-face meshoptimizer control on the three fixed views.
- Hardware protocol: Intel Iris Xe/D3D12, 256x256, 4x MSAA, three batches of
  16 timestamped frames; no mobile or complete-frame claim.

## Result

The overdraw reorder changed neither selected geometry nor the serialized DAG
for either asset. The normalized output hashes are byte-identical to the
unsplit-chart outputs:

| Asset | Faces | Overdraw selected PLY | Existing unsplit PLY | Geometry result |
|---|---:|---|---|---|
| Chinese armchair | 1,337 | `ae3eba7596d47cc6ece71884dd44f7bf442151eef394f3e5faf8377a4bbe6f84` | same | identical |
| Bronze ray statue | 922 | `7183cf6063f34ddb946c7413056bda8bf4455cc9db114d5f478433ee295a4ce1` | same | identical |

The armchair receipt therefore remains 37.3273 dB mean PSNR and 0.133542 ms
GPU p50 versus meshoptimizer's 39.1457 dB and 0.127292 ms. The bronze-ray
receipt remains 37.9886 dB and 0.110312 ms versus meshoptimizer's 45.8849 dB
and 0.109922 ms. Both strict quality-plus-cost gates are **0/1**; no new
hardware capture is needed because the candidate bytes are identical.

## Decision and limits

Close overdraw-aware reordering as a no-op under these hierarchy settings. It
does not expose a performance mechanism or a SIGGRAPH contribution. The
research option is covered by a legal-coverage unit test and remains disabled
by default; do not tune its threshold on these assets.

## Reproduction and receipts

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /root/ManyMesh-build/tools/mmgeo/mmgeo `
  /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj `
  --out /mnt/e/ManyMesh/out/armchair-overdraw-20261209 --mode dag --levels 10 `
  --ratio 0.55 --target-ratio-cut 0.55 --cluster-verts 128 --cluster-tris 128 `
  --dag-group 8 --tier balanced --split-charts 0 --cluster-build overdraw `
  --dump-format ply --write-dag 1 --write-json 1
```

Run the same command with `bronze_ray_statue`, `--out
.../bronze-ray-overdraw-20261209`, and ratio/target `0.5`.

| Artifact | SHA-256 |
|---|---|
| Armchair DAG JSON | `9de7b27de9314f54cd8ce53b5b2f12177693ebe3351cc37bbb4c161678e60a31` |
| Armchair DAG MMB | `5bd85cae0256722491cce5eec05164565199e5841a0eb48d76a36d38228851f0` |
| Bronze DAG JSON | `1c055de5d8a020985a27f3b6b5f61bf6835caf0400b651e06a8522b768641026` |
| Bronze DAG MMB | `e3ffe180bb6bc672691e7c2a8cfeb6ba7aaf338778f3ada935d93f505aa9ab6b` |
| Linux `mmgeo` binary | `42a40c4d8c87c712a097f86139b7e960bb079223cbabf1ec091aab9bd37cc339` |
| Linux `test_manymesh` binary | `3796d51590538168b5954864d9298cd7fc45cd0b14776576e63dbb7cadab8439` |

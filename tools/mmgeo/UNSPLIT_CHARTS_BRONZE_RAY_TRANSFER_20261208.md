# Unsplit-chart transfer screen - bronze ray statue - 2026-12-08

## Decision question

Does the frozen `splitCharts=0` hierarchy construction that recovered quality
on the Chinese armchair transfer to a second untouched asset? This is a
cross-asset confirmation of the method as-is, not a parameter retuning or a
new asset-specific search.

## Frozen protocol

- Asset: PolyHaven `bronze_ray_statue`, source OBJ SHA-256
  `7cc46b4acb7b695fbe1e2b2c24d3ce653e83a2a1c6fe0a3fff6dd3f2741f12ec`.
- Builder: DAG mode, 128/128 clusters, `dag-group=8`, 10 requested levels,
  ratio 0.50, balanced quality gate, target cut 922 faces. The ratio is frozen
  by the existing bronze-ray matched-face control (1,844 source triangles).
- Method: the exact armchair construction, `--split-charts 0`; no new weights,
  grouping, or simplifier settings.
- Comparator: saved default ManyMesh cut and same-face meshoptimizer, all with
  matched area-weighted normals.
- Views and capture: the three fixed eyes at 256x256, 45-degree field of view,
  4x MSAA, three batches of 16 timestamped frames.
- Hardware: Intel Iris Xe, D3D12, driver `31.0.101.4502`.
- Gate: exact 922 faces; no worse mean or worst-view PSNR, SSIM, LDR-FLIP, or
  silhouette XOR than meshoptimizer; and at least 5% lower GPU-pass p50.

## Result

The transfer build produced 47 DAG nodes, 8 levels, one root, and 15 leaves.
Its 922-face cut passed topology checks: 20 boundary edges, zero non-manifold
edges, duplicate faces, and degenerate faces. It did not transfer the armchair
quality improvement.

| Arm | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Mean LDR-FLIP | Mean silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 922 | **45.8849 dB** | **44.2521 dB** | **0.999258** | **0.0015852** | **0.0001424** | **0.110625** |
| ManyMesh baseline | 922 | 38.5543 dB | 36.7886 dB | 0.997018 | 0.0031701 | 0.0004018 | 0.109062 |
| unsplit charts | 922 | 37.9886 dB | 36.6034 dB | 0.996523 | 0.0043178 | 0.0004222 | 0.110312 |

Against meshoptimizer, unsplit charts lose 7.8963 dB mean PSNR and 7.6487 dB
in the worst view, lose 0.002735 mean SSIM, add 0.002733 mean LDR-FLIP, and
add 0.000280 mean silhouette XOR. GPU p50 is 0.28% faster, far below the 5%
cost gate. Relative to the default ManyMesh cut, it loses another 0.5657 dB
and increases mean FLIP by 0.001148. The complete quality/cost gate is **0/1**.

## Decision and limits

Close `splitCharts=0` as a transferable method. The armchair gain was asset-
specific and does not establish a Pareto improvement. This result does not
close all possible hierarchy objectives, but it rules out presenting chart
crossing alone as the algorithmic contribution. No mobile or complete-frame
performance claim is made; this is a two-asset desktop development screen.

## Reproduction and receipts

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /root/ManyMesh-build/tools/mmgeo/mmgeo `
  /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/bronze_ray_statue/geometry.obj `
  --out /mnt/e/ManyMesh/out/bronze-ray-unsplit-charts-20261208 `
  --mode dag --levels 10 --ratio 0.5 --target-ratio-cut 0.5 `
  --cluster-verts 128 --cluster-tris 128 --dag-group 8 --tier balanced `
  --split-charts 0 --dump-format ply --write-dag 1 --write-json 1
```

| Artifact | SHA-256 |
|---|---|
| DAG JSON | `1c055de5d8a020985a27f3b6b5f61bf6835caf0400b651e06a8522b768641026` |
| DAG MMB | `e3ffe180bb6bc672691e7c2a8cfeb6ba7aaf338778f3ada935d93f505aa9ab6b` |
| Selected PLY | `544121e02007c12959bfe250138fadedf9989ec6b2dcedb1ae14ef08e9f3b15` |
| Normalized PLY | `7183cf6063f34ddb946c7413056bda8bf4455cc9db114d5f478433ee295a4ce1` |
| Hardware JSON receipt | `fac5d61a85086704cc8e2b5c7b2ae94e83b620f142a7f678d33cbd7e860cc02d` |
| Capture script | `657d1e553766da7d55060bce5d9f4f1bc255d35a99f895df4634f7159e77dd5f` |

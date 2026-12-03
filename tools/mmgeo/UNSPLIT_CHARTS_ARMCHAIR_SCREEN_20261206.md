# Unsplit-chart hierarchy screen - Chinese armchair - 2026-12-06

## Decision question

Does allowing meshoptimizer's cluster partition to cross UV/normal chart
seams produce a different hierarchy whose fixed-budget cut is both closer to
the strong meshoptimizer image baseline and cheaper on the Iris Xe? This is a
construction change, not a selector-weight, grouping, or tile-size sweep.

## Frozen protocol

- Asset: PolyHaven `chinese_armchair`, source OBJ SHA-256
  `31ed6ab5cfe394f7607e8a19abc37764514c1a3abfbbd2ac54b080d64d26cd23`.
- Builder: DAG mode, 128/128 clusters, `dag-group=8`, 10 requested levels,
  ratio 0.55, balanced quality gate, target cut 1,337 faces.
- New construction: `--split-charts 0`; all other builder settings are frozen
  from the saved ManyMesh armchair screen.
- Comparator: the saved default ManyMesh cut and the same-face
  meshoptimizer control, both with matched area-weighted normals.
- Views and capture: the three fixed armchair eyes at 256x256, 45-degree field
  of view, 4x MSAA, three batches of 16 timestamped frames.
- Hardware: Intel Iris Xe, D3D12, driver `31.0.101.4502`.
- Gate: exact 1,337 faces; no worse mean or worst-view PSNR, SSIM, LDR-FLIP,
  or silhouette XOR than meshoptimizer; and at least 5% lower GPU-pass p50.

## Result

The construction changed the DAG substantially (81 nodes, 7 levels, one root,
21 leaves, versus the default 150-node graph) and retained legal topology:
1,337 triangles, 199 boundary edges, zero non-manifold edges, duplicate faces,
or degenerate faces. It improved the weak ManyMesh cut, but remained behind
meshoptimizer and slower than the matched-face control.

| Arm | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Mean LDR-FLIP | Mean silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,337 | **39.1457 dB** | **38.5951 dB** | **0.996912** | **0.0078751** | **0.0005391** | **0.126302** |
| ManyMesh baseline | 1,337 | 33.2748 dB | 33.1121 dB | 0.991166 | 0.0122433 | 0.0025584 | 0.130521 |
| unsplit charts | 1,337 | 37.3273 dB | 36.5804 dB | 0.994708 | 0.0105644 | 0.0010630 | 0.131589 |

Against meshoptimizer, unsplit charts lose 1.8184 dB mean PSNR and 2.0147 dB
in the worst view, lose 0.002204 mean SSIM, add 0.002689 mean LDR-FLIP, and
add 0.000524 mean silhouette XOR. GPU p50 is 4.19% slower, not 5% faster.
The complete quality/cost gate is **0/1**. Relative to the default ManyMesh
cut, the construction recovers 4.0525 dB mean PSNR and reduces mean FLIP by
0.001679, which is a useful diagnostic but not a baseline win.

## Decision and limits

Close unsplit-chart construction under this protocol. It is the first tested
change that materially alters hierarchy geometry and recovers much of the
quality deficit, but it does not meet the declared quality floor or expose a
cost reduction. Do not retune chart flags, cluster sizes, or thresholds on this
asset. The single active research line remains a quality-constrained,
complete-cost hierarchy construction; it has no validated SIGGRAPH method yet.
This is one development asset and desktop offscreen evidence, not held-out,
phone, or mobile evidence.

## Reproduction and receipts

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /root/ManyMesh-build/tools/mmgeo/mmgeo `
  /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj `
  --out /mnt/e/ManyMesh/out/armchair-unsplit-charts-20261206 `
  --mode dag --levels 10 --ratio 0.55 --target-ratio-cut 0.55 `
  --cluster-verts 128 --cluster-tris 128 --dag-group 8 --tier balanced `
  --split-charts 0 --dump-format ply --write-dag 1 --write-json 1
```

| Artifact | SHA-256 |
|---|---|
| DAG JSON | `9de7b27de9314f54cd8ce53b5b2f12177693ebe3351cc37bbb4c161678e60a31` |
| DAG MMB | `5bd85cae0256722491cce5eec05164565199e5841a0eb48d76a36d38228851f0` |
| Selected PLY | `53e8542dda4c848183b4ad612cc8dc5458ca3d8896c3baafe21c9bd7399f147e4` |
| Normalized PLY | `ae3eba7596d47cc6ece71884dd44f7bf442151eef394f3e5faf8377a4bbe6f84` |
| Hardware JSON receipt | `741932ec3b9bd82faffb9a557a8ac91e3b8f5dacbabd8146eabe683c34d32bfb` |
| Capture script | `657d1e553766da7d55060bce5d9f4f1bc255d35a99f895df4634f7159e77dd5f` |

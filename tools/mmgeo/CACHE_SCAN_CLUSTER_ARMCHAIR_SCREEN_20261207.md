# Cache-scan cluster construction screen - Chinese armchair - 2026-12-07

## Decision question

Can a vertex-cache-optimized triangle order followed by meshoptimizer's
`buildMeshletsScan` produce a hierarchy that keeps the quality of the greedy
meshlet construction while reducing complete GPU-pass time? This changes the
leaf-cluster boundaries and therefore the DAG geometry; it is not a cut,
grouping, chart flag, or cone-weight sweep.

## Frozen protocol

- Asset: PolyHaven `chinese_armchair`, source OBJ SHA-256
  `31ed6ab5cfe394f7607e8a19abc37764514c1a3abfbbd2ac54b080d64d26cd23`.
- Builder: DAG mode, 128/128 clusters, `dag-group=8`, 10 requested levels,
  ratio 0.55, balanced quality gate, target cut 1,337 faces.
- New construction: `--split-charts 0 --cluster-build scan`; the scan mode
  first applies `meshopt_optimizeVertexCache` and then calls
  `meshopt_buildMeshletsScan`. Greedy remains the default.
- Comparator: saved default ManyMesh cut, the preceding unsplit-chart cut,
  and same-face meshoptimizer, all with matched area-weighted normals.
- Views and capture: the three fixed armchair eyes at 256x256, 45-degree field
  of view, 4x MSAA, three batches of 16 timestamped frames.
- Hardware: Intel Iris Xe, D3D12, driver `31.0.101.4502`.
- Gate: exact 1,337 faces; no worse mean or worst-view PSNR, SSIM, LDR-FLIP,
  or silhouette XOR than meshoptimizer; and at least 5% lower GPU-pass p50.

## Result

The scan construction produced 82 DAG nodes, 7 levels, 2 roots, and 21 leaves.
The selected cut had 1,337 triangles and passed the static topology checks:
199 boundary edges, zero non-manifold edges, duplicate faces, and degenerate
faces. It did not preserve image quality and did not lower GPU time.

| Arm | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Mean LDR-FLIP | Mean silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,337 | **39.1457 dB** | **38.5951 dB** | **0.996912** | **0.0078751** | **0.0005391** | **0.127292** |
| ManyMesh baseline | 1,337 | 33.2748 dB | 33.1121 dB | 0.991166 | 0.0122433 | 0.0025584 | 0.131927 |
| unsplit charts | 1,337 | 37.3273 dB | 36.5804 dB | 0.994708 | 0.0105644 | 0.0010630 | 0.133542 |
| cache scan | 1,337 | 33.2706 dB | 32.9316 dB | 0.990418 | 0.0150937 | 0.0023549 | 0.129271 |

Against meshoptimizer, cache scan loses 5.8751 dB mean PSNR and 5.6635 dB in
the worst view, loses 0.006493 mean SSIM, adds 0.007219 mean LDR-FLIP, and
adds 0.001816 mean silhouette XOR. GPU p50 is 1.55% slower, not 5% faster.
The complete quality/cost gate is **0/1**. It is also slightly worse than the
default ManyMesh cut in PSNR and FLIP, so the lower construction time does not
translate into a useful runtime trade.

## Decision and limits

Close cache-scan construction under this protocol. The research-only option
is covered by a legal-coverage unit test and leaves the greedy production
default unchanged, but it is not a quality-preserving performance method.
Do not tune scan order or cache size on this asset. The active line remains a
quality-constrained hierarchy construction, with no validated SIGGRAPH method
yet. This is one development asset and desktop offscreen evidence, not held
out, phone, or mobile evidence.

## Reproduction and receipts

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /root/ManyMesh-build/tools/mmgeo/mmgeo `
  /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj `
  --out /mnt/e/ManyMesh/out/armchair-cache-scan-20261207 `
  --mode dag --levels 10 --ratio 0.55 --target-ratio-cut 0.55 `
  --cluster-verts 128 --cluster-tris 128 --dag-group 8 --tier balanced `
  --split-charts 0 --cluster-build scan --dump-format ply --write-dag 1 --write-json 1
```

| Artifact | SHA-256 |
|---|---|
| DAG JSON | `0fd5faad079d0194c7e5160b24f274928ef63637cffdd4947badd11b47f6fa3a` |
| DAG MMB | `fbcf620bd006995451c712e9c1af319d7d94a584091b3ff24eaf47b9c51d9e3f` |
| Selected PLY | `797420a8704b74f93291753d6bcc0201561cf8e69d5cc58126d9283195ba8ac2` |
| Normalized PLY | `21151f921384baf31009feed9e5f3b7589228d6e4aa466d8058617f743f88561` |
| Hardware JSON receipt | `481ed9ed9ae4f9211fca96999e6a57853ccd39ac0093dd4e8f03cea8ad8ef58d` |
| Linux `mmgeo` binary | `ac1f3aa9b25a4c91c7b67f0151a20db16aba3ba866593ca30f22dc07b53ba750` |
| Linux `test_manymesh` binary | `572f9372dd481c4fab731147830a67d03164c37a510c5ef5da162396723e2ad2` |

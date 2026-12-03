# Multi-node composite screen - Chinese armchair - 2026-12-06

## Decision question

Can a bounded multi-node reallocation recover the matched-face quality/cost
gap left by the current DAG and the single-node neighborhood? The Linux
`mmgeo` oracle exported 64 candidates, each with up to two DAG splits and two
ancestor merges. Every candidate was applied as a complete mesh and measured
directly; no per-node loss additivity assumption was used.

This is a bounded reallocation screen, not a claim that it constructs a new
hierarchy. It tests whether the saved hierarchy has an overlooked multi-node
escape before the project pays for a genuinely new construction.

## Frozen protocol

- Asset: PolyHaven `chinese_armchair`, source OBJ SHA-256
  `31ed6ab5cfe394f7607e8a19abc37764514c1a3abfbbd2ac54b080d64d26cd23`.
- Graph: the saved 128/128, `dag-group=8` graph; target exactly 1,337 faces.
- Candidate generation: Linux `mmgeo`, `--oracle-composites 64`, with
  `--mode dag --levels 10 --ratio 0.55 --target-ratio-cut 0.55` and the
  existing balanced simplifier settings.
- Views: the three fixed armchair eyes at 256x256, 45-degree field of view;
  4x MSAA; three batches of 16 timestamped samples.
- Hardware: Intel Iris Xe, D3D12, driver `31.0.101.4502`.
- Gate: exact 1,337 faces, no worse mean or worst-view PSNR, SSIM, LDR-FLIP,
  or silhouette XOR than meshoptimizer, and at least 5% lower GPU-pass p50.

## Result

All 64 candidates were exactly 1,337 faces and all 64 normalized geometry
hashes were distinct. None passed the quality bundle or the full quality-plus-
cost gate.

| Arm | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Mean LDR-FLIP | Mean silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,337 | **39.1457 dB** | **38.5951 dB** | **0.996912** | **0.0078751** | **0.0005391** | **0.125964** |
| best composite PSNR (`oracle_36`) | 1,337 | 33.9426 dB | 33.7332 dB | 0.992271 | 0.0092268 | 0.0025584 | 0.134818 |
| best composite FLIP (`oracle_34`) | 1,337 | 33.9077 dB | 33.7036 dB | 0.992168 | 0.0091130 | 0.0025736 | 0.134193 |
| fastest composite (`oracle_25`) | 1,337 | 31.5890 dB | 31.2991 dB | 0.987492 | 0.0158378 | 0.0029348 | 0.127917 |

The best PSNR candidate is **5.2032 dB** below meshoptimizer and the fastest
candidate is **1.55% slower**, not 5% faster. The best FLIP candidate is still
0.001238 worse in mean FLIP and 0.002034 worse in mean silhouette XOR. The
full gate result is therefore **0/64 quality passes and 0/64 full passes**.

## Decision and limits

Close the tested bounded multi-node reallocation on this asset. Together with
the 150 single-node forced candidates, the finite local search over the saved
DAG has no matched-face quality/cost escape. Do not spend another iteration
on selector weights, parent swaps, or small composite limits. The next active
experiment must construct different hierarchy geometry or introduce a measured
tile-aware construction objective, then compare complete cost against
meshoptimizer on untouched assets. This screen is not held-out confirmation,
phone evidence, complete-frame timing, or a SIGGRAPH contribution claim.

## Reproduction and receipts

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /root/ManyMesh-build/tools/mmgeo/mmgeo `
  /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj `
  --out /mnt/e/ManyMesh/out/armchair-oracle-composites-20261206 `
  --mode dag --levels 10 --ratio 0.55 --target-ratio-cut 0.55 `
  --cluster-verts 128 --cluster-tris 128 --dag-group 8 --tier balanced `
  --oracle-swaps 0 --oracle-composites 64 --dump-format ply --write-dag 1 --write-json 1
```

Normalize `oracle_composite_*.ply` with `recompute_ply_normals.py`, then pass
the 64 normalized candidates, `source_fair.ply`, `meshopt_fair.ply`, and
`oracle_baseline_fair.ply` to `bench_multiview_quality_floor_gpu.py` using the
three fixed eyes above.

| Artifact | SHA-256 |
|---|---|
| Linux `mmgeo` binary | `00267f03c581455a2cc2875feb89d9a84ed8a25f6826de4bc2ba1d908f1c0811` |
| `tools/mmgeo/src/main.cpp` | `1ca3c71a1f514129778858782b80ddfa24ee65441a59d80d3b4c6b1e44486820` |
| DAG JSON | `0a2ca78518a91076a45c5e613a792fb7c8b98c6084d5b99a19344600c330d63c` |
| Oracle CSV | `60f7b8fa92b9d55fdcf82d13d8bcc00fc74b1762977d021211305e2cbf16c6ef` |
| Hardware JSON receipt | `f2ae518d2a71bf9094e1ae47a232ab3b804967b30a721e091f41cc51e0a2b7ac` |

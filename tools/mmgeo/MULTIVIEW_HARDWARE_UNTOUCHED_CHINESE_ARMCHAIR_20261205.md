# Untouched Chinese-armchair multi-view hardware screen — 2026-12-05

## Decision question

Does the current ManyMesh DAG cut survive the same matched-face quality/cost
gate on a second PolyHaven pool entry from a different object class? The asset
was frozen in the confirmation pool and had not been image-scored before this
screen. The protocol is identical to the bronze-ray screen; only the asset and
generated hierarchy change.

## Frozen inputs and protocol

- Asset: PolyHaven `chinese_armchair`, Furniture category, 2,675 source
  triangles. The source OBJ and pool selection are retained under
  `out/polyhaven-fresh-asset-pool-20261125/`.
- Candidate budget: 1,337 triangles for both ManyMesh and meshoptimizer
  (49.98% of the source); 150-node, 8-level DAG.
- Views: the three fixed eyes; 256×256 grayscale, MSAA 4×, 3 batches of 16
  timestamped frames.
- Hardware: Intel Iris Xe Graphics, D3D12, driver `31.0.101.4502`.
- Normal parity: source, meshoptimizer, and ManyMesh PLYs all use the same
  area-weighted vertex-normal reconstruction. The earlier zero-normal receipt
  is superseded because it was not a fair lit comparison.
- Gate: non-inferior mean and worst-view PSNR, SSIM, LDR-FLIP, and silhouette
  XOR, plus at least 5% lower p50 GPU time. This is an offscreen GPU pass, not
  complete frame time or phone evidence.

## Result

| Mesh | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Worst FLIP | Worst silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Source reference | 2,675 | n/a | n/a | 1.000000 | 0.000000 | 0.0000% | 0.134010 |
| meshoptimizer | 1,337 | **39.1457 dB** | **38.5951 dB** | **0.996912** | **0.007875** | **0.0717%** | **0.126302** |
| ManyMesh DAG cut | 1,337 | 33.2748 dB | 33.1121 dB | 0.991166 | 0.012243 | 0.2731% | 0.129010 |

ManyMesh is 4.16% slower than meshoptimizer in this offscreen p50 and loses
5.8709 dB mean PSNR, 0.0057456 mean SSIM, and 0.004368 mean LDR-FLIP. It
still fails both the quality and cost floors. The 22 legal one-step parent replacements
also produce no passing candidate (`0/22`); their face counts are below the
1,337-face matched budget and are therefore retained as a separate local
eligibility audit.

## Reproduction

Use the same commands as the
[bronze-ray screen](MULTIVIEW_HARDWARE_UNTOUCHED_BRONZE_RAY_20261205.md),
replacing the asset and output directory with:

```text
out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj
out/selector-chinese-armchair-20261205
out/legal-parent-coarsening-chinese-armchair-20261205
```

The hardware command used normalized `source_fair.ply`,
`meshopt_fair_1337_new.ply`, `selected_fair.ply`, and all
`parent_*_fair.ply` files, with the normalized source as the first candidate
and therefore the reference image.

## Hashes and decision

| Artifact | SHA-256 |
|---|---|
| Source OBJ | `31ed6ab5cfe394f7607e8a19abc37764514c1a3abfbbd2ac54b080d64d26cd23` |
| Imported source PLY | `ff2b30d3e6455036627b3081bd02fb5ca6a48ead746a5b4616d4ff9ac1cb7cff` |
| Normalized source PLY | `67a6d3c9f2c616a5dc549e68f76afca594495e90edbe4455095d147cc7e14929` |
| DAG JSON | `0a2ca78518a91076a45c5e613a792fb7c8b98c6084d5b99a19344600c330d63c` |
| DAG MMB | `92b043fb8c9c4441ede4d5e2edf1d78ac0af6a89da66833d684440ee4bd4c441` |
| Meshoptimizer PLY with matched normals | `8eaa227f9b50d8972389cd4f2c816047d9d7578f2a0f0bb9564535d162f9ae18` |
| ManyMesh PLY with matched normals | `fa59d8d9d504a4f485270728585dacc88779e4a5708cde5a68dba34d6c8cd6c8` |
| Hardware receipt with normal parity | `a2a0c9526e5fba9e76a78579a4b8b564aa8f60f41ebb6a0a73baf9c1ec66b519` |
| Parent manifest | `efef114bed84c606aea9cdc3101b2994a00b2e93308cb0eae4277760ad391712` |
| Parent analysis | `8d7ac9d1f7699d865270aa7f497a3288615db6d6df8dfbc6a3ed175d1a9fcb2e` |

**Decision:** this second new-asset result closes the tested current
ManyMesh DAG/ratio and local-parent mechanisms as a performance candidate.
It does not close a newly constructed hierarchy or validate the future
worst-view selector, and it makes no mobile or complete-frame claim.

# Filament FSR1 joint-swap oracle: result

Status: **closed at the frozen upper-bound gate**. Coordinated legal DAG
changes did not add a practically meaningful quality opportunity over
single-swap choices on these four development assets.

## Protocol and eligibility

The run followed the [frozen protocol](FILAMENT_FSR1_DAG_COMPOSITE_ORACLE_PROTOCOL_20261129.md)
on Monkey, Cloth, Shapes, and Material Sphere, with eight fixed orbit views per
asset. Each view used the original source mesh as the reference and a
same-face ManyMesh cut as the base. The candidate sets contained 16 legal
single split/merge swaps and 16 legal composites (up to two splits and two
merges). All 32 views passed the geometry gate; every OBJ face count matched
its manifest, and every view had all 16 composites. The images used 640x360
output, source-reference 4x MSAA, and candidate half-resolution 4x MSAA plus
Filament FSR1 EASU/RCAS.

The renderer was the current-source `mm_bench` at commit
`825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d`. It reported Vulkan llvmpipe
(`Mesa 26.0.8-1ubuntu0.3`, LLVM 21.1.8); this is CPU software rendering and
supports no GPU performance claim.

## Result

For each view, the single oracle chose the minimum-MSE image from the baseline
and 16 singles. The composite oracle chose from the baseline and 16 composites.
Both used the same full-source reference. The table reports composite minus
single, averaged over views within each asset.

| Asset | Δ PSNR (dB) | Δ SSIM | Δ LDR-FLIP | Δ silhouette XOR |
|---|---:|---:|---:|---:|
| Cloth | +0.000360 | +0.00001609 | -0.00000513 | -0.00001519 |
| Material Sphere | -0.003908 | -0.00002629 | +0.00000248 | -0.00000380 |
| Monkey | +0.015137 | +0.00008242 | -0.00006070 | -0.00003581 |
| Shapes | +0.000674 | +0.00000192 | -0.00000239 | -0.00000163 |
| **Equal-asset mean** | **+0.003066** | **+0.00001853** | **-0.00001643** | **-0.00001411** |

The PSNR asset-bootstrap 95% interval was `[-0.002763, +0.011443] dB`.
Three asset means were positive, but the mean gain was about 82 times below the
frozen `+0.25 dB` practical threshold and the interval included zero. Mean
FLIP, SSIM, and per-asset regression limits passed; the conjunction failed on
the PSNR magnitude and uncertainty gates.

| Oracle family | Equal-asset mean PSNR | Mean SSIM | Mean LDR-FLIP |
|---|---:|---:|---:|
| Single-swap only | 24.877851 dB | 0.95831278 | 0.04703731 |
| Composite only | 24.880916 dB | 0.95833132 | 0.04702088 |
| Union of both sets | 24.882402 dB | 0.95834119 | 0.04701867 |

The union oracle's PSNR is only `+0.004551 dB` over the single-swap oracle.
Close this up-to-two-split/two-merge candidate family. Do not train a selector,
continue tuning candidates on these assets, or score the reserved confirmation
pool from this result. This upper bound is not a deployable method and makes no
novelty claim.

## Independent audit and limits

The independent verifier checked all 1,088 rendered PNG hashes, recomputed
MSE for all 1,056 candidates, reselected the single/composite/union winners,
and recomputed PSNR, SSIM, and LDR-FLIP for the three selected images at all 32
views. The asset means and 20,000-resample bootstrap interval matched the
scoring receipt. The audit status is `pass_independent_receipt_audit`.

The first scoring receipt did not include absolute means for all three oracle
families. The report schema was extended to include those already-specified
values, then all metrics were recomputed from the same PNGs. No candidate,
metric, aggregation rule, or decision threshold changed; the primary result was
unchanged.

The renderer process time summed to 1,286.03 seconds; it is llvmpipe CPU time,
not GPU timing. The candidate-generation wrapper did not record total
construction time, so that cost is unavailable. This is a four-asset
development-fixture screen. It does not compare with QEM or meshoptimizer,
establish asset generalization, evaluate temporal quality, or measure mobile
behavior or human preference. The raw geometry, renders, logs, and camera
files remain on the D-drive WSL filesystem under
`/root/ManyMesh-current-build/fsr1-dag-composite-oracle-20261129/`.

## Reproduction and hashes

The [geometry preflight](filament_fsr1_dag_composite_oracle_PREFLIGHT_20261129.json),
[machine-readable score](filament_fsr1_dag_composite_oracle_20261129.json),
and [independent audit](filament_fsr1_dag_composite_oracle_AUDIT_20261129.json)
contain per-view data and provenance. Use the commands in the frozen protocol.
Key SHA-256 values:

- Protocol: `af39643b23eb16bc2bb5655ac4a50498dd9f300474887fe258ff433c5258bb98`
- `mmgeo` binary: `f524503d70f80e0c81e7b327872be51c4b6a18f8bb629ec1b800f061269d2840`
- `mmgeo` source: `1ca3c71a1f514129778858782b80ddfa24ee65441a59d80d3b4c6b1e44486820`
- `mm_bench` binary: `23e48b3fb27e2f771ceeae7b9e22dc4ebaeea729afef86f406bac847920ec1a4`
- Render/preflight runner: `9b136d68ce1139e3cd895d753b56b0b5f97ffd099bd41839911a1a75341fbbf0`
- Scoring runner: `9bb0f5c0cf402ed3f76c0f42b0e47c8985bc6f2fc70ce3d4985b7a8b08c41940`
- Independent verifier: `bcfe7f8a9523dc4d56e07e3ca0ad294c5bf7f6ca9f6188ba461057ad3585d2c9`
- Candidate geometry JSON: recorded with each input and source hash in the preflight receipt.
- Preflight receipt: `29691c5abf4658a90f4bb9139708cbb1ca445de5dbe6cd9858f49cd6dbb9132c`
- Machine-readable score: `0013df3c58039e80eee92163d961e3980ec9d168bdd0f6f97b8219934cc130cf`
- Independent audit result: `c7f07fa05dd681e85b5a6b878cdafb21853d4555d580c2952e42e8ecb792a3a7`

Metrics ran under Python 3.14.4, NumPy 2.5.5, Pillow 13.0.0,
scikit-image 0.26.0, and flip-evaluator 1.7.

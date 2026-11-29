# Filament FSR1 legal-cut oracle screen: result

Status: **closed at the frozen development gate.** An oracle that sees each
view's final FSR1 images found only a negligible quality opportunity over the
existing geometry-ranked choice. This does not validate a deployable selector.

## Protocol and integrity

The comparison followed the [frozen protocol](FILAMENT_FSR1_DAG_SWAP_ORACLE_PROTOCOL_20261129.md)
on four reused repository fixtures: Monkey, Cloth, Shapes, and Material
Sphere. It covered eight fixed orbit views per asset. Each view contained one
baseline plus 16 serialized, topology-checked one-split/one-merge alternatives
at the same triangle count. The reference was the original source mesh at
640x360 with Vulkan 4x MSAA; all candidates used 640x360 output from Filament's
fixed half-resolution 4x-MSAA and FSR1 EASU+RCAS path. Four same-geometry
full-resolution renders confirmed that the FSR path produced different PNGs.

All 32 view sets contained 16 legal swaps, and every view rendered its
reference, baseline, and 16 alternatives. The renderer checked face counts,
output size, camera-file identity within a view, and image hashes. The raw
captures are on the D-drive WSL Linux filesystem at
`/root/ManyMesh-build/fsr1-dag-swap-oracle-20261129/`.

## Results

For each view, the FSR oracle chose the lowest full-frame RGB MSE among the
baseline and swaps. Its selected candidate was compared with the
highest-`geometric_score` choice after both had gone through FSR1.

| FSR oracle minus geometry-ranked choice | Equal-asset mean | 95% asset bootstrap interval | Frozen margin |
| --- | ---: | ---: | ---: |
| PSNR | +0.003041 dB | [+0.000624, +0.006134] | at least +0.25 dB |
| SSIM | +0.00002055 | — | no worse than -0.001 |
| LDR-FLIP (lower is better) | -0.00001431 | — | no worse than +0.0001 |
| Silhouette XOR fraction | -0.00000271 | — | diagnostic |

Per-asset mean PSNR deltas were Monkey +0.002274 dB, Cloth +0.002457 dB,
Shapes +0.000013 dB, and Material Sphere +0.007421 dB. All four means were
positive, and the PSNR bootstrap lower bound was above zero, but the mean
improvement was about 82 times smaller than the required practical margin.
The frozen gate therefore fails. Close this sampled FSR1 local-swap-ranking
configuration; do not train a predictor from this oracle or score the reserved
confirmation pool with it.

## Cost and limits

- DAG/candidate generation took approximately 31 minutes 21 seconds wall time
  across 32 sequential camera-specific builds, measured from the raw output
  directory birth time to `geometry.json` completion.
- The renderer ran 544 candidate images, 32 source references, and four
  activation controls. Summed `mm_bench` process wall time was 683.34 seconds
  (11 minutes 23 seconds) on Vulkan llvmpipe CPU software rendering.
- Metric-scoring runtime was not recorded. No hardware-GPU timing, mobile
  performance, or end-to-end runtime claim is supported.
- This is a four-asset upper-bound screen on reused development fixtures. The
  per-view oracle is not deployable and this screen does not compare the chosen
  cuts against exact-face QEM or meshoptimizer.

## Reproduction and provenance

The [protocol](FILAMENT_FSR1_DAG_SWAP_ORACLE_PROTOCOL_20261129.md) contains
the exact commands and frozen thresholds. The machine-readable
[receipt](filament_fsr1_dag_swap_oracle_20261129.json) contains every
per-view candidate score, asset aggregate, bootstrap result, command, output
hash, camera hash, and activation check. It records WSL source commit
`21cef5a92739edd6d1d751417a2c20efe4ec2a2d`, `mmgeo` SHA-256
`e7adc1668a6947819c534f4a5c3fc3ce23e00ac9a69063db5fa378381f58ec13`, and
`mm_bench` SHA-256
`955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31`.
Scoring runner SHA-256: `543006adb5f08c4459c3ec1b82585898cbc92eb8db72c200eb8d0f7efce5ce68`.
Frozen protocol SHA-256: `b4b72776597ca920bb04fc05511164ad4d479c77c82b738a4b4b1a16693c679d`.
Result receipt SHA-256: `aaa429ee03d4d92fa0c0f81e23e266cbd9df54f7acf5c2e8fc57f01c79012b7a`.

# Cluster-affine quantized sidecar screen (2026-12-04)

## Decision

A research-only sidecar that quantizes positions independently inside
128-face clusters preserves the already-selected ManyMesh cut at 16 bits, but
does not meet the pre-registered payload gate and does not improve the measured
GPU pass. The 16-bit sidecar is 18.94% smaller than the attribute PLY, below the
20% target; its decoded PLY is 0.08% faster than the unquantized selected cut,
which is timing noise and not a complete-frame result. The 10-bit row loses
visible quality, while 10--16 bits occupy the same two-byte storage in this
prototype.

This closes the naive cluster-affine quantization representation. It is an
asset-load baseline, not a new `.mmb` format, production API, mobile result, or
SIGGRAPH method. The underlying ManyMesh cut still trails same-face
meshoptimizer; quantization does not repair that geometry deficit.

## Frozen comparison

- Input: the existing 1,337-face `chinese_armchair` selected cut, with 782
  vertices and position/normal/UV/material/submesh attributes.
- Candidate: deterministic contiguous clusters of at most 128 faces. Each
  cluster stores an affine position box, quantized positions at 10/12/14/16
  bits, and uncompressed normal/UV/material/submesh data. Decoding emits a
  normal renderer PLY.
- Quality control: the exact unquantized selected PLY, so the encoding test is
  separated from the already-known ManyMesh-vs-meshoptimizer geometry result.
- Strong external control: same-face meshoptimizer at 1,337 faces, compared in
  a second capture against the full source reference.
- Hardware: Intel Iris Xe, D3D12, 256x256, 4x MSAA, three fixed eyes, 16 frames
  and three batches. GPU timing covers the decoded PLY draw only; sidecar
  transfer and CPU decode are separate.
- Pass gate: at least 20% sidecar payload reduction, no material image-quality
  regression against the selected cut, and no worse GPU pass. No row passed
  every condition.

## Results

| Row | Sidecar bytes | Reduction | Decoded vertices | Decode ms | p50 GPU ms | PSNR vs selected | SSIM | LDR-FLIP | Silhouette XOR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10-bit | 43,300 | 18.94% | 931 | 1.26 | 0.129375 | 47.456 dB | 0.999365 | 0.002314 | 0.000310 |
| 16-bit | 43,300 | 18.94% | 931 | 0.82 | 0.130104 | 69.074 dB | 0.999996 | 0.0000678 | 0.00000509 |

The exact selected control's p50 was 0.130208 ms. The 16-bit decoded row was
therefore 0.08% lower, far below the 5% performance gate. The 10-bit row is
not a quality-preserving setting. The 12- and 14-bit rows have the same storage
layout as 16-bit and were retained in the raw receipt; they do not change the
decision.

Against the original source reference, the 16-bit decoded sidecar scored
32.825 dB / 0.990973 SSIM / 0.013129 LDR-FLIP, whereas same-face
meshoptimizer scored 39.146 dB / 0.996912 / 0.007875. The quantizer preserves
the selected cut; it does not make that cut competitive with meshoptimizer.

## Reproduction and receipts

```text
python tools/mmgeo/cluster_quantized_sidecar.py \
  --input out/armchair-compaction-screen-20261211/selected_fair.ply \
  --output-dir out/cluster-quant-sidecar-armchair-20261204 \
  --bits 10 12 14 16 --cluster-faces 128

python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate selected=out/armchair-compaction-screen-20261211/selected_fair.ply \
  --candidate q10=out/cluster-quant-sidecar-armchair-20261204/cluster_q10.ply \
  --candidate q16=out/cluster-quant-sidecar-armchair-20261204/cluster_q16.ply \
  --asset cluster_quant_sidecar_armchair_selected_20261204 \
  --output out/cluster-quant-sidecar-armchair-20261204/hardware_selected.json \
  --size 256 --frames 16 --batches 3
```

| Artifact | SHA-256 |
| --- | --- |
| Input selected PLY | `DA5FFBB79669D5347EA31D47197188BFDCC5242A11A56B22FB5F519CF8F93B0E` |
| Sidecar receipt | `CD4F301A82A15905B44CD85598AEFEAB06F3A2C05F00156E8899A02189029357` |
| Selected-cut hardware receipt | `FD2D574F27B20E402F74B7EB6C2324CEBA44E3C41C9B34FAAD504939390C2E1C` |
| Source-relative hardware receipt | `82717EF4E3BFF1AD8F9C0216B31E40A36202FF0E66B71D4DE410604FBE830468` |
| Sidecar script | `BBDC06002C6415275D7FE25324240CF8B212376AD361F88BAB9463FAB143BF54` |

The experiment is one reused development asset and an offscreen desktop GPU
pass. It supplies no phone, WAN, power, complete-frame, or held-out result.

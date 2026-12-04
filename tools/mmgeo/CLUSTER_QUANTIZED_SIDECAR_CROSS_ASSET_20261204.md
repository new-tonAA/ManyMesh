# Bit-packed cluster sidecar cross-asset screen (2026-12-04)

## Decision

The bit-packed position stream preserves the selected render closely on three
development assets, but its byte benefit is asset-size dependent. Only the
armchair reaches the 20% complete-payload gate (20.24--22.85% at 10--14 bits).
Bronze ray reaches 10.29--13.27% and the larger cabinet reaches 14.74--17.56%
because fixed cluster metadata and uncompressed attributes dominate. The
three-asset screen therefore supports a representation baseline, not a general
compression claim and not a new geometry method.

## Frozen comparison

- Assets: the existing `chinese_armchair`, `bronze_ray_statue`, and
  `chinese_cabinet` selected cuts. These are development assets, not the
  reserved confirmation pool.
- Encoding: deterministic contiguous clusters of at most 128 faces; affine
  position boxes; little-endian bit-packed 12/14/16-bit position scalars;
  float32 normals/UVs and uint32 material/submesh records unchanged.
- Quality control: the exact selected PLY for each asset. The screen isolates
  quantization from the already-known ManyMesh-versus-meshoptimizer geometry
  deficit.
- Hardware: Intel Iris Xe, D3D12, 256x256, 4x MSAA, three fixed eyes, 16 frames
  and three batches. GPU timing covers the decoded PLY draw only.
- Gate: at least 20% complete sidecar payload reduction. No formal image-loss
  tolerance was preregistered; image metrics are reported as paired diagnostics.

## Payload and decode

| Asset | Faces | Input bytes | 12-bit | 14-bit | 16-bit |
| --- | ---: | ---: | ---: | ---: | ---: |
| `bronze_ray_statue` | 922 | 34,842 | 30,218 / 13.27% / 1.87 ms | 30,740 / 11.77% / 1.79 ms | 31,258 / 10.29% / 1.67 ms |
| `chinese_armchair` | 1,337 | 53,414 | 41,905 / 21.55% / 2.18 ms | 42,604 / 20.24% / 1.99 ms | 43,300 / 18.94% / 2.02 ms |
| `chinese_cabinet` | 7,834 | 307,932 | 253,849 / 17.56% / 13.68 ms | 258,207 / 16.15% / 12.37 ms | 262,536 / 14.74% / 14.59 ms |

Each cell is `sidecar bytes / reduction / CPU encode-decode ms`. The armchair
10-bit result is retained in the single-asset report; it is omitted here so
the cross-asset table compares the common 12/14/16-bit settings.

## Rendered diagnostics against the exact selected cut

| Asset / row | p50 GPU delta | Mean PSNR | Worst PSNR | Mean LDR-FLIP | Mean silhouette XOR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bronze q12 | -0.72% | 60.000 dB | 55.849 dB | 0.000140 | 0.0000102 |
| Bronze q14 | -0.31% | 60.354 dB | 59.192 dB | 0.0000763 | 0.00000509 |
| Bronze q16 | -0.39% | 79.154 dB | 58.296 dB | 0.0000325 | 0 |
| Armchair q12 | -0.93% | 51.195 dB | 49.955 dB | 0.001109 | 0.0000712 |
| Armchair q14 | -0.72% | 61.634 dB | 60.097 dB | 0.000266 | 0.0000356 |
| Armchair q16 | -0.50% | 69.074 dB | 68.200 dB | 0.0000678 | 0.00000509 |
| Cabinet q12 | +0.59% | 64.821 dB | 62.743 dB | 0.0000702 | 0.0000203 |
| Cabinet q14 | +0.50% | finite mean unavailable (exact-view match) | 71.006 dB | 0.00000968 | 0 |
| Cabinet q16 | +0.43% | finite mean unavailable (exact-view match) | finite (exact-view match) | 0 | 0 |

The GPU deltas are draw-only timing noise at this scale, not a complete-frame
speedup. The exact selected cut is the first candidate and reference in every
receipt; `Infinity` means one or more paired views were pixel-identical, not
that quality was estimated from a different source.

## Reproduction

```text
python tools/mmgeo/cluster_quantized_sidecar.py \
  --input out/bronze-compaction-screen-20261211/selected_fair.ply \
  --output-dir out/cluster-quant-sidecar-bronze-20261215 \
  --bits 12 14 16 --cluster-faces 128

python tools/mmgeo/cluster_quantized_sidecar.py \
  --input out/chinese-cabinet-frontier-20261212/selected_complete.ply \
  --output-dir out/cluster-quant-sidecar-cabinet-20261215 \
  --bits 12 14 16 --cluster-faces 128

python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate selected=out/bronze-compaction-screen-20261211/selected_fair.ply \
  --candidate q12=out/cluster-quant-sidecar-bronze-20261215/cluster_q12.ply \
  --candidate q14=out/cluster-quant-sidecar-bronze-20261215/cluster_q14.ply \
  --candidate q16=out/cluster-quant-sidecar-bronze-20261215/cluster_q16.ply \
  --asset cluster_quant_sidecar_bronze_selected_20261215 \
  --output out/cluster-quant-sidecar-bronze-20261215/hardware_selected.json \
  --size 256 --frames 16 --batches 3
```

Run the same hardware command with the cabinet paths and asset label changed
to `cluster_quant_sidecar_cabinet_selected_20261215` for the second receipt.

## Receipts and limits

| Input selected PLY | SHA-256 |
| --- | --- |
| Armchair `selected_fair.ply` | `DA5FFBB79669D5347EA31D47197188BFDCC5242A11A56B22FB5F519CF8F93B0E` |
| Bronze `selected_fair.ply` | `0369E13AE8136B0FFF6489C86ACB346BCE0613EA82E24940662FE43F0888720E` |
| Cabinet `selected_complete.ply` | `67642186468BF7A1C2D59AA18FAF0F13B4AC5AF2708F48EC5DAD147C4F53496A` |

| Artifact | SHA-256 |
| --- | --- |
| Sidecar script | `F344FC3061C240A32FE78DCD73F34872F95C484B59777CB2C914ED5DC23DAA5C` |
| Bronze sidecar receipt | `F6F7BBBB982C29738EAA865409E4C6AC8963053F6CB53A2FBB4FE945B448974F` |
| Bronze hardware receipt | `0169833822D7A483D229D855CB9C77623CA8ED94A1B9AE5F9857F275099A6536` |
| Cabinet sidecar receipt | `E0B13F991DB9272F82A2F9DB0E06D7C94516ECF5D4EB79FA2C7EF25F30BDE7F5` |
| Cabinet hardware receipt | `B3914F8471725A72A7968359C9ED5D460ABE38C7D51A6EB49ACAFCA6010CDDD1` |

No `.mmb` format, renderer API, meshopt/Draco codec comparison, network trace,
held-out confirmation, phone measurement, or complete-frame measurement is
included. The next decision is whether this representation is worth a
transfer/device screen; it does not reopen the failed quality-constrained DAG
selection as a SIGGRAPH method.

# Cluster-affine quantized sidecar screen (2026-12-04)

## Decision

A research-only sidecar that quantizes positions independently inside
128-face clusters now has a bit-packed representation. The complete attribute
payload is reduced by 22.85%, 21.55%, and 20.24% at 10, 12, and 14 bits,
respectively; the 16-bit row remains 18.94% below the input because its scalar
stream is no longer padded, but the fixed metadata and uncompressed attributes
dominate at this asset size. The decoded selected cut stays close to the exact
selected control in the three-view Iris Xe calibration, with p50 draw changes
of -1.47% to -0.50% and progressively smaller image differences at 12--16
bits. These are encoding and asset-load results, not complete-frame results.

This reopens the bit-packed representation as an engineering baseline worth
testing with real transfer and device measurements. It is not a new `.mmb`
format, production API, mobile result, or SIGGRAPH method. The underlying
ManyMesh cut still trails same-face meshoptimizer; quantization does not repair
that geometry deficit.

## Frozen comparison

- Input: the existing 1,337-face `chinese_armchair` selected cut, with 782
  vertices and position/normal/UV/material/submesh attributes.
- Candidate: deterministic contiguous clusters of at most 128 faces. Each
  cluster stores an affine position box, little-endian bit-packed quantized
  positions at 10/12/14/16 bits, and uncompressed normal/UV/material/submesh
  data. Decoding emits a normal renderer PLY.
- Quality control: the exact unquantized selected PLY, so the encoding test is
  separated from the already-known ManyMesh-vs-meshoptimizer geometry result.
- Strong external control: same-face meshoptimizer at 1,337 faces, compared in
  a second capture against the full source reference.
- Hardware: Intel Iris Xe, D3D12, 256x256, 4x MSAA, three fixed eyes, 16 frames
  and three batches. GPU timing covers the decoded PLY draw only; sidecar
  transfer and CPU decode are separate.
- Engineering gate: at least 20% complete sidecar payload reduction. The
  bit-packed 10/12/14-bit rows pass this byte-only gate. A formal image-quality
  tolerance was not preregistered, so the table reports the paired metrics
  without calling them a quality pass. No row is a complete performance win.

## Results

| Row | Sidecar bytes | Reduction | Decoded vertices | Decode ms | p50 GPU ms | PSNR vs selected | SSIM | LDR-FLIP | Silhouette XOR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10-bit | 41,209 | 22.85% | 931 | 2.17 | 0.129036 | 47.456 dB | 0.999365 | 0.002314 | 0.000310 |
| 12-bit | 41,905 | 21.55% | 931 | 1.85 | 0.129740 | 51.195 dB | 0.999800 | 0.001109 | 0.0000712 |
| 14-bit | 42,604 | 20.24% | 931 | 2.17 | 0.130026 | 61.634 dB | 0.999965 | 0.000266 | 0.0000356 |
| 16-bit | 43,300 | 18.94% | 931 | 2.15 | 0.130312 | 69.074 dB | 0.999996 | 0.0000678 | 0.00000509 |

The exact selected control's p50 was 0.130964 ms in this receipt. The decoded
rows are therefore 1.47%, 0.93%, 0.72%, and 0.50% lower at 10/12/14/16 bits;
these sub-1.5% differences are below the declared 5% performance gate and are
not a complete-frame or phone result. The 10-bit row has the largest image
perturbation. The 12- and 14-bit rows are the useful byte/quality trade-offs in
this calibration, while 16 bits is the conservative quality setting.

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
  --candidate q12=out/cluster-quant-sidecar-armchair-20261204/cluster_q12.ply \
  --candidate q14=out/cluster-quant-sidecar-armchair-20261204/cluster_q14.ply \
  --candidate q16=out/cluster-quant-sidecar-armchair-20261204/cluster_q16.ply \
  --asset cluster_quant_sidecar_armchair_selected_packed_20261204 \
  --output out/cluster-quant-sidecar-armchair-20261204/hardware_selected_packed.json \
  --size 256 --frames 16 --batches 3
```

| Artifact | SHA-256 |
| --- | --- |
| Input selected PLY | `DA5FFBB79669D5347EA31D47197188BFDCC5242A11A56B22FB5F519CF8F93B0E` |
| Sidecar receipt | `841FEAA577A23427193E0EAFFA58F6FA6E9CF245CFD7A4A212EE08451580E848` |
| Selected-cut hardware receipt | `D10ECFFA4175E01625BAECC886B65633180B17C69183C628425A52F4A8A810AF` |
| Sidecar script | `F344FC3061C240A32FE78DCD73F34872F95C484B59777CB2C914ED5DC23DAA5C` |

The experiment is one reused development asset and an offscreen desktop GPU
pass. It supplies no phone, WAN, power, complete-frame, or held-out result.
The source-relative meshoptimizer comparison remains the controlling geometry
diagnostic: the quantized sidecar preserves the selected cut but does not make
that cut competitive with the stronger simplifier.

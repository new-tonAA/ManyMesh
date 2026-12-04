# Attribute-complete Draco baseline (2026-12-04)

## Decision

The existing geometry-only Draco comparison was extended to encode position,
normal, and UV attributes in the Draco stream, while counting the unchanged
uint32 material/submesh records in the total payload. On the two lit-valid
development assets, this is a stronger baseline than the research sidecar:
12-bit Draco is about **50--53% of the sidecar bytes** and decodes about
4--7x faster in the same Node/Python desktop setup. The decoded Iris Xe images
remain close to the exact selected cut, although the armchair q12 row has a
larger FLIP perturbation than q14.

The cabinet input contains zero normals for all 4,472 vertices. Draco decodes
that degenerate constant normal attribute as +X, so its cabinet hardware rows
are rejected as lit-quality evidence; only their bytes and decoder timings are
retained. This closes the attribute-packed sidecar as a compression-leading
candidate. It remains a research baseline until a production loader preserves
face attributes and measures upload/complete-frame cost.

## Frozen comparison

- Inputs: the selected cuts from bronze ray, Chinese armchair, and Chinese
  cabinet. The first two have non-zero vertex normals; cabinet is a
  zero-normal diagnostic.
- Draco: position, normal, and UV attributes use the same explicit 10/12/14-bit
  quantization; Edgebreaker and speed options 5/5 are inherited from the
  repository baseline. Material and submesh IDs add 8 bytes per input face to
  the reported payload but are not decoded into the diagnostic PLY.
- Reference: the exact selected PLY for each asset. This isolates codec error
  from the known selected-geometry versus meshoptimizer comparison.
- Hardware: Intel Iris Xe, D3D12, 256x256, 4x MSAA, three fixed eyes, 16 frames
  and three batches. GPU timing covers the decoded diagnostic PLY draw only.
- No production `.mmb` or renderer API is changed.

## Payload and decode

| Asset | Attribute-packed sidecar q12 | Draco q12 total | Draco decode p50 | Draco q14 total | Draco decode p50 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bronze ray | 21,853 B | 10,802 B | 0.701 ms | 11,393 B | 0.625 ms |
| Armchair | 30,709 B | 16,256 B | 0.706 ms | 17,236 B | 0.501 ms |
| Cabinet (zero-normal) | 183,820 B | 75,159 B | 2.231 ms | 78,782 B | 2.440 ms |

The q12 Draco stream is therefore 49.4% / 52.9% of the sidecar bytes for
bronze / armchair, and its decode is 4.4x / 6.5x faster in this measurement.
These are desktop Node timings, not phone startup or complete-frame numbers.

## Hardware quality against exact selected cut

| Asset / row | p50 GPU delta | Mean PSNR | Worst PSNR | Mean LDR-FLIP | Mean silhouette XOR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bronze q12 | +2.52% | 55.947 dB | 54.381 dB | 0.000273 | 0.0000102 |
| Bronze q14 | -0.90% | 63.610 dB | 57.720 dB | 0.0000848 | 0 |
| Armchair q12 | +1.58% | 49.253 dB | 48.129 dB | 0.001582 | 0.0002136 |
| Armchair q14 | +1.77% | 55.722 dB | 54.890 dB | 0.000555 | 0.0000509 |
| Cabinet q12 | rejected | 16.843 dB | 16.436 dB | 0.18838 | 0.0001882 |
| Cabinet q14 | rejected | 16.845 dB | 16.436 dB | 0.18835 | 0.0000356 |

The cabinet rows are shown for audit only and are not quality claims because
the source's all-zero normals are not a valid lit reference. The p50 GPU deltas
are decoded-draw timing noise at this size, not a complete-frame speedup.

## Reproduction

```text
python tools/mmtrain/bench_attribute_codec_baseline.py \
  --input out/armchair-compaction-screen-20261211/selected_fair.ply \
  --output-dir out/attribute-draco-armchair-20261204 --bits 10 12 14

python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate selected=out/armchair-compaction-screen-20261211/selected_fair.ply \
  --candidate draco12=out/attribute-draco-armchair-20261204/draco_attr_q12.ply \
  --candidate draco14=out/attribute-draco-armchair-20261204/draco_attr_q14.ply \
  --asset attribute_draco_armchair_selected_20261204 \
  --output out/attribute-draco-armchair-20261204/hardware_selected.json \
  --size 256 --frames 16 --batches 3
```

The same commands were run for bronze and cabinet with their corresponding
paths. The diagnostic PLY writes zero material/submesh IDs because the helper
does not yet reconstruct Draco's face remapping; this is why the result is a
baseline and not a production format recommendation.

## Receipts

| Artifact | SHA-256 |
| --- | --- |
| Python harness | `EFDDECD95A47E2A965FFFA24800FD37B4740BF1A00AC4E53515C5284C9EC234E` |
| Node helper | `382EB610E67E8288C855EC77A6FFBD44515858316CC552B239BBF280CF25A9F3` |
| Bronze codec receipt | `9C1D996DE7F7E88A1002266852A68B122DCD07B43273DBD0CBD9D528E366247A` |
| Bronze hardware receipt | `C8339D36B95EB1034C80976BD74363B8F03CFB67CD10863ED8B1C23E61CF4D1D` |
| Armchair codec receipt | `D319B46FC21085F754167DAFF63CEF654434DDCBE075658B9FCBCA7F77093561` |
| Armchair hardware receipt | `C8E2EC315EF8DB00850A4D6E8AB4F6B72270EA552B8839BE143AC8995200FE74` |
| Cabinet codec receipt | `68E7D00A0F17A21152F041BD715F57DC0CE5E3A433077A43041682153E4A39C1` |
| Cabinet hardware receipt | `08D218C5EEC56B2FC1B84228EBC147F4DCA305DD4C30185F14B549B1DBE71C55` |

No phone, network, power, held-out, or complete-frame claim follows.

# Attribute-packed cluster sidecar screen (2026-12-04)

## Decision

Packing only positions was limited by the unchanged float32 normal/UV payload.
This follow-up bit-packs all position, normal, and UV scalars independently
inside the same 128-face clusters. At 10/12/14 bits it reduces the complete
attribute PLY payload by **33.28--45.98%** on all three development assets.
The decoded renders remain close to the exact selected cut at 12 and 14 bits
on the two assets with non-zero normals; the 10-bit row has the largest but
still measurable image perturbation. The cabinet source used for this screen
has zero normals in all 4,472 vertices, so its hardware rows are geometry/
coverage parity diagnostics rather than lit-render evidence. This is a
stronger asset-load baseline, not a geometry algorithm or a SIGGRAPH result:
CPU decode takes about 3--24 ms in this Python prototype, the decoded draw
still uses float32 attributes, and no complete-frame or phone result is
available.

## Frozen comparison

- Assets: the existing `chinese_armchair`, `bronze_ray_statue`, and
  `chinese_cabinet` selected cuts. They are development assets, not the
  reserved confirmation pool.
- Encoding: deterministic contiguous clusters of at most 128 faces; affine
  position, normal, and UV ranges; little-endian bit-packed scalar streams;
  uint32 material/submesh face records unchanged. Decoding normalizes the
  reconstructed normal vector and emits an ordinary renderer PLY.
- Quality control: the exact selected PLY for each asset. This isolates
  attribute encoding from the known ManyMesh-versus-meshoptimizer geometry
  deficit. The cabinet PLY is explicitly a zero-normal diagnostic and is not
  a valid lit-render reference.
- Hardware: Intel Iris Xe, D3D12, 256x256, 4x MSAA, three fixed eyes, 16 frames
  and three batches. GPU timing covers only the decoded PLY draw.
- Gate: at least 20% complete sidecar payload reduction. No formal image-loss
  tolerance was preregistered, so image values are paired diagnostics rather
  than a claimed quality pass.

## Payload and CPU decode

| Asset | Input bytes | 10-bit | 12-bit | 14-bit |
| --- | ---: | ---: | ---: | ---: |
| `bronze_ray_statue` (922 faces) | 34,842 | 20,466 / 41.26% / 3.34 ms | 21,853 / 37.28% / 3.11 ms | 23,247 / 33.28% / 3.17 ms |
| `chinese_armchair` (1,337 faces) | 53,414 | 28,853 / 45.98% / 4.18 ms | 30,709 / 42.51% / 4.61 ms | 32,574 / 39.02% / 4.14 ms |
| `chinese_cabinet` (7,834 faces) | 307,932 | 172,243 / 44.06% / 20.57 ms | 183,820 / 40.31% / 23.43 ms | 195,453 / 36.53% / 24.45 ms |

Each cell is `sidecar bytes / reduction / CPU encode-decode ms`. Every row
passes the byte-only 20% gate. The CPU values are Python research-prototype
timings and must not be read as a production loader budget.

## Rendered diagnostics against the exact selected cut

| Asset / row | p50 GPU delta | Mean PSNR | Worst PSNR | Mean LDR-FLIP | Mean silhouette XOR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bronze q10 | -0.39% | 50.833 dB | 48.460 dB | 0.000576 | 0.0000661 |
| Bronze q12 | -1.15% | 59.992 dB | 55.849 dB | 0.000143 | 0.0000102 |
| Bronze q14 | +0.79% | 60.355 dB | 59.190 dB | 0.0000756 | 0.00000509 |
| Armchair q10 | -0.99% | 47.446 dB | 46.605 dB | 0.002367 | 0.0003103 |
| Armchair q12 | -0.91% | 51.196 dB | 49.951 dB | 0.001114 | 0.0000712 |
| Armchair q14 | -0.81% | 61.619 dB | 60.096 dB | 0.000275 | 0.0000356 |
| Cabinet q10 (zero-normal diagnostic) | +0.90% | 58.972 dB | 56.251 dB | 0.000250 | 0.0001322 |
| Cabinet q12 (zero-normal diagnostic) | +0.41% | 64.821 dB | 62.743 dB | 0.0000702 | 0.0000203 |
| Cabinet q14 (zero-normal diagnostic) | -0.27% | exact-view match in one view | 71.006 dB | 0.00000968 | 0 |

The GPU deltas are draw-only timing noise at this scale, not a complete-frame
speedup. The first candidate is the reference in every receipt; an exact-view
match produces an infinite PSNR in the harness rather than a missing sample.
The strongest common trade-off in this screen is 12-bit: it clears 37.28%,
42.51%, and 40.31% byte reduction on bronze, armchair, and cabinet while
remaining below 0.001 LDR-FLIP on the bronze and cabinet diagnostics and
0.0012 on the armchair calibration. Only the bronze and armchair rows support
lit-render quality evidence in this screen.

## Codec accounting check

The repository's existing Draco screen is geometry-only. Adding its recorded
raw normal/UV/material/submesh bytes gives a conservative attribute-complete
lower bound, not a decoded Draco comparison:

| Asset | Attribute-packed q12 | Draco geometry + raw-attribute lower bound | Difference |
| --- | ---: | ---: | ---: |
| Bronze ray | 21,853 B | 20,184 B | +8.27% |
| Armchair | 30,709 B | 31,763 B | -3.32% |
| Cabinet | 183,820 B | 177,191 B | +3.74% |

The existing Draco geometry decode medians are 0.102/0.166/0.854 ms for
bronze/armchair/cabinet, compared with 3.11/4.61/23.43 ms for this Python
attribute-packed prototype. That comparison is intentionally inconclusive:
Draco does not decode the attributes in the cited screen, while this prototype
does. A production decision requires an attribute-complete Draco or meshopt
codec, identical materials and topology, and full load/upload timing.

## Reproduction

```text
python tools/mmgeo/cluster_attribute_packed_sidecar.py \
  --input out/armchair-compaction-screen-20261211/selected_fair.ply \
  --output-dir out/cluster-attr-sidecar-armchair-20261204 \
  --bits 10 12 14 --cluster-faces 128

python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate selected=out/armchair-compaction-screen-20261211/selected_fair.ply \
  --candidate q10=out/cluster-attr-sidecar-armchair-20261204/cluster_attr_q10.ply \
  --candidate q12=out/cluster-attr-sidecar-armchair-20261204/cluster_attr_q12.ply \
  --candidate q14=out/cluster-attr-sidecar-armchair-20261204/cluster_attr_q14.ply \
  --asset cluster_attr_sidecar_armchair_selected_20261204 \
  --output out/cluster-attr-sidecar-armchair-20261204/hardware_selected.json \
  --size 256 --frames 16 --batches 3
```

Run the same two commands for the bronze and cabinet input/output paths to
reproduce the other receipts.

## Inputs, receipts, and limits

| Input selected PLY | SHA-256 |
| --- | --- |
| Armchair `selected_fair.ply` | `DA5FFBB79669D5347EA31D47197188BFDCC5242A11A56B22FB5F519CF8F93B0E` |
| Bronze `selected_fair.ply` | `0369E13AE8136B0FFF6489C86ACB346BCE0613EA82E24940662FE43F0888720E` |
| Cabinet `selected_complete.ply` | `67642186468BF7A1C2D59AA18FAF0F13B4AC5AF2708F48EC5DAD147C4F53496A` |

| Artifact | SHA-256 |
| --- | --- |
| Attribute-packing script | `56548D0387BF471F7B06D58D9F0728D74EDC6278A0EF198CAE6641D0383FCF3E` |
| Armchair sidecar receipt | `2FCA7BF5B28482BABD2CB054743110CF7309C167A16A89E75E8370F8FCA45C78` |
| Armchair hardware receipt | `4AD3D4FAE93035C4568B37B7C11F1D388EB8E01A6C642516B77CB2201634F0EF` |
| Bronze sidecar receipt | `09E1F3148099F6DBC0CC60926F9CE3D77F27D4E126026B10181E7B70C0F171A9` |
| Bronze hardware receipt | `F1D75A0870663B1D27E6A559D607363D54992907DEB4DB82F71DFA6A59C567A6` |
| Cabinet sidecar receipt | `AC78D59222C62AB707F2814B2D6DE1C57DB5B1FFCB8BF744BCB88B706C525ADB` |
| Cabinet hardware receipt | `B9F83956E40459D90283F44622701B789817626698FFA448E90325C2B4181879` |

This is still one reused development cohort and an offscreen desktop draw
calibration. It supplies no `.mmb` format change, production decoder,
meshopt/Draco comparison, network trace, held-out confirmation, phone result,
or complete-frame measurement. The next gate is a real loader/transfer screen
and then a held-out asset set; the representation does not reopen the failed
quality-constrained DAG selector as a SIGGRAPH method.

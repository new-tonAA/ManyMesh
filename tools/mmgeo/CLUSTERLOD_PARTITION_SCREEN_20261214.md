# ClusterLOD partition-size screen (2026-12-14)

## Decision question

Can the pinned meshoptimizer ClusterLOD builder expose a useful spatial
refinement hierarchy simply by reducing its `partition_size`, while keeping
the stock simplifier and cluster limits unchanged? The pre-registered sweep
was `2, 4, 8, 16`; a candidate had to match the 1,335-face meshoptimizer
control and be no worse on the frozen quality bundle while reducing the Iris
Xe p50 by at least 5%. A result that does not match faces is reported as
budget-ineligible, not ranked by image quality.

This is a construction control, not a novelty claim. The research copy is
outside production C++, `.mmb`, and the renderer API.

## Frozen protocol

- Source: PolyHaven `chinese_armchair`, 2,675 source triangles.
- Pinned upstream meshoptimizer revision: `9e1f07b159d3cb777f1c67ed31fc11fd117986f4`.
- ClusterLOD: `clodDefaultConfig(128)`, with only
  `CLUSTERLOD_PARTITION_SIZE` changed; `CLUSTERLOD_SIMPLIFY_RATIO=0.5`.
- Cuts: upstream `DUMP=1` level, exported to PLY and rebuilt with the same
  area-weighted normal pass as the source and controls.
- Hardware: Intel Iris Xe/D3D12, 256x256 grayscale, 4x MSAA, three fixed eyes,
  16 frames and 3 batches. Metrics are mean PSNR/SSIM/LDR-FLIP/silhouette XOR
  and p50 GPU pass time.
- Comparator: the existing 1,335-face meshoptimizer PLY, not a hierarchy cut
  with a different face budget.

## Sweep eligibility

| partition size | exported groups | level-1 faces | eligibility |
|---:|---:|---:|---|
| 2 | 27 | 1,334 | ineligible (not 1,335) |
| 4 | 13 | 1,334 | ineligible (not 1,335) |
| 8 | 9 | 1,335 | eligible |
| 16 | 7 | 1,336 | ineligible (not 1,335) |

Only `partition_size=8` can enter the quality/cost ranking under the frozen
budget. Its result is:

| arm | faces | mean PSNR | mean SSIM | mean LDR-FLIP | mean silhouette XOR | p50 GPU ms |
|---|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,335 | **39.1467 dB** | **0.996912** | **0.007872** | **0.000539** | **0.126146** |
| partition size 8 | 1,335 | 38.6469 dB | 0.996394 | 0.008409 | 0.000702 | 0.133698 |

Relative to the matched control, the spatial partition loses 0.4998 dB PSNR,
loses 0.000518 SSIM, increases mean FLIP by 0.000537 and silhouette XOR by
0.000163, and is 5.99% slower. It fails both the quality floor and the cost
floor.

## Why this is not yet a mixed-cut hierarchy

The `partition_size=8` graph does create spatial groups at depth zero, but its
next level is not an independent region cover:

| depth | group | triangles | refined groups |
|---:|---:|---:|---|
| 0 | 0 | 987 | — |
| 0 | 1 | 1,024 | — |
| 0 | 2 | 664 | — |
| 1 | 3 | 953 | 0, 1 |
| 1 | 4 | 382 | 0, 1, 2 |

Groups 3 and 4 share child groups 0 and 1. Replacing one coarse group with
its children would therefore duplicate or omit source regions unless the
boundary geometry is rebuilt and explicitly checked. The stock refinement
links do not certify a legal crack-free mixed cut. This is the concrete
remaining algorithmic gap, not a reason to claim that spatial partitioning
alone works.

The overlap check is reproducible with:

```text
python -I tools/mmgeo/audit_clusterlod_partition_graph.py \
  out/clusterlod-partition-screen-20261214/p8/hierarchy.json \
  --out out/clusterlod-partition-screen-20261214/p8/graph_audit.json
```

## Reproduction artifacts

Ignored raw outputs are under
`out/clusterlod-partition-screen-20261214/p{2,4,8,16}/`. The eligible receipt
uses `p8/hardware.json`.

| artifact | SHA-256 |
|---|---|
| research `nanite.cpp` | `91428daf5214b4d17c2c272dd479a3f3108d0e0b9f3af8c50fc6861fd62d1d19` |
| Linux research demo | `61dba01c1727051af9181e768f55b2cd27c4ec8c6406936bf7d1fe8aa8ac4c34` |
| p8 hierarchy JSON | `cab974c9acbd80a61f0b5c4b92f6d9104b15d4cb5cfd142e61e3dfbd1df33c20` |
| p8 level-1 PLY | `8205001e8ead0f147fbc823cad27935813160ddec37e675e0cf6e0a27ffe205d` |
| p8 graph audit | `3ce6790acfe7e7d25e0ee37d172e697c225efa4b17a6c4bf8f3025a33f05d649` |
| hardware receipt | `dd9e5a716d1c7559552190e720bb9f37cd211d05f51dd68fab80a02e1175fdfc` |
| source normal-parity PLY | `67a6d3c9f2c616a5dc549e68f76afca594495e90edbe4455095d147cc7e14929` |
| meshoptimizer 1,335-face PLY | `4f0d4411b9d045d456e07f74c3eb0237103bc179b7ee2a97c249284972a01681` |

**Decision:** close partition-size-only construction. A surviving candidate
must rebuild disjoint spatial refinement regions with locked interfaces, then
measure mixed cuts against the same quality and complete-cost gate. Do not
retune partition size or call this a SIGGRAPH method.

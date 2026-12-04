# Disjoint-parent ClusterLOD screen (2026-12-14)

## Decision question

Can the partitioned ClusterLOD graph be made into a legal mixed-cut hierarchy
by keeping every refined parent group intact at the next level? This is the
smallest construction that removes the overlapping child links found in the
[partition-size screen](CLUSTERLOD_PARTITION_SCREEN_20261214.md).

The research-only mode keeps the stock simplifier and `partition_size=8`, but
when a cluster has a refined parent it groups all clusters from that parent
together instead of repartitioning individual clusters. The initial source
partition is unchanged. The intended gate is strict: disjoint coverage,
duplicate-free geometry, non-inferior LDR-FLIP/PSNR/SSIM/silhouette, and lower
complete cost against a matched stock control.

## Frozen inputs and construction

- Asset: PolyHaven `chinese_armchair`, 2,675 source triangles.
- Upstream meshoptimizer revision: `9e1f07b159d3cb777f1c67ed31fc11fd117986f4`.
- Cluster limits: `clodDefaultConfig(128)`, `partition_size=8`.
- Research switch: `CLUSTERLOD_DISJOINT_GROUPS=1`.
- Hardware: Intel Iris Xe/D3D12, 256x256 grayscale, 4x MSAA, three fixed eyes,
  16 frames and 3 batches. Source and candidates use the same area-weighted
  normal reconstruction.
- Mixed frontier: groups `[0, 19, 5]`, one chain choice per spatial region,
  totaling 1,332 faces.
- Exact-budget stock control: the same pinned upstream
  `meshopt_simplifyWithAttributes` path with `CLUSTERLOD_STOCK_TARGET=1332`.
  This is a research control, not a production API change.

## Graph result

The disjoint-parent rule removes the overlapping refinement links:
`audit_clusterlod_partition_graph.py` reports
`independent_mixed_cut_links=true`. The first level remains a matched 1,335
face construction, but it is not a quality win:

| arm | faces | mean PSNR | mean SSIM | mean LDR-FLIP | mean silhouette XOR | p50 GPU ms |
|---|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,335 | **39.1467 dB** | **0.996912** | **0.007872** | **0.000539** | **0.126458** |
| disjoint-parent level 1 | 1,335 | 38.6469 dB | 0.996394 | 0.008409 | 0.000702 | 0.132500 |

The disjoint construction is 0.4998 dB lower in PSNR, increases mean FLIP by
0.000537 and silhouette XOR by 0.000163, and is 4.78% slower.

## Mixed-cut result and topology gate

The 1,332-face frontier `[0, 19, 5]` is not an eligible final candidate:

| arm | faces | mean PSNR | mean SSIM | mean LDR-FLIP | mean silhouette XOR | p50 GPU ms |
|---|---:|---:|---:|---:|---:|---:|
| exact-budget stock control | 1,332 | **38.7476 dB** | **0.996587** | **0.008392** | **0.000631** | **0.125234** |
| disjoint mixed frontier | 1,332 | 22.0219 dB | 0.967608 | 0.024964 | 0.018031 | 0.130208 |

The mixed frontier has one duplicate geometric face and 142 boundary edges;
the stock control has zero duplicate faces. It therefore fails the strict
topology/boundary gate before its image-quality regression is considered.
Relative to stock it is 16.7258 dB lower in PSNR, increases FLIP by 0.016572,
and is 3.97% slower. The result demonstrates that non-overlapping group links
are necessary but not sufficient: the simplifier must preserve compatible
boundary geometry across every possible mixed frontier.

## Frontier enumeration follow-up

The 3-region graph has 392 one-group-per-region frontiers. A geometry audit
finds 45 with no duplicate, degenerate, or non-manifold faces. Of the eight
topology-valid frontiers within 150 faces of the 1,335-face target, the native
level-1 frontier (`[3,4,5]`, 1,335 faces) and the two nearest stock-comparable
frontiers were rendered:

| groups | faces | PSNR delta | FLIP delta | silhouette delta | p50 time delta | decision |
|---|---:|---:|---:|---:|---:|---|
| `[3,4,5]` | 1,335 | −0.4998 dB | +0.000537 | +0.000163 | +4.78% | fail |
| `[21,1,5]` | 1,366 | −20.6278 dB | +0.056749 | +0.057419 | −10.00% | quality fail |
| `[0,7,8]` | 1,406 | −0.7522 dB | −0.002232 | +0.000234 | +6.27% | quality/cost fail |

The 1,261-face valid frontier was not ranked because the strict stock
attribute-aware control could not reach that exact target; it is a budget
eligibility failure, not a quality result. The enumeration and the two extra
hardware rows are retained in the raw `frontiers.json` and
`hardware-frontiers.json` receipts.

## Reproduction

The graph and mixed OBJ are exported with:

```text
python -I tools/mmgeo/audit_clusterlod_partition_graph.py \
  out/clusterlod-disjoint-screen-20261214/p8/hierarchy.json \
  --out out/clusterlod-disjoint-screen-20261214/p8/graph_audit.json
python -I tools/mmgeo/export_clusterlod_mixed_cut_obj.py \
  out/clusterlod-disjoint-screen-20261214/p8/hierarchy.json \
  --groups 0,19,5 \
  --out out/clusterlod-disjoint-screen-20261214/p8/mixed-1332.obj
```

The raw hierarchy, PLYs, topology diagnostic, and hardware receipts remain in
the ignored `out/clusterlod-disjoint-screen-20261214/p8/` directory.

| artifact | SHA-256 |
|---|---|
| research `nanite.cpp` | `d9830aca15dd196a75db016181f0aa4c17c7278529b198b2310a7ebaeedc5be3` |
| research `clusterlod.h` | `69b9f694ddeb6907bde745541df055cc4a8f2993f7152d498ab8a7cff38f9318` |
| Linux research demo | `d564871f72cb17c1ff7c4b988b4aac2f092c8c60b3c68b407e431b8f00b056dc` |
| disjoint hierarchy JSON | `a130e3509a172b8c489d482e24777a6d612c756e5a6cce771e068a8a913a4d7b` |
| graph audit | `fabff3b391e77bd23f6ef217a1a24cc4be05d84a37add7764caf4c6bffca54b0` |
| disjoint level-1 PLY | `e350e45a18341c780e9372a7603477ccdad3a37927c8a612ab7b872164ed07de` |
| level-1 hardware receipt | `3e826277566f2ad945645875edb9ef53c2401a313389b476903bca9d5fec2354` |
| mixed 1,332-face PLY | `89025ac8f5332860809bd0e1c92e6675ba36259441336c94286233003665da9e` |
| stock 1,332-face PLY | `5a058c9adf3432c379c80567f4ec153f45949eafa5dc07d45c22ce96182f30ba` |
| mixed hardware receipt | `256bbac03296c00256b847d5892bf0bca73223f12d1b4b5572f1687d74d73e8d` |
| frontier enumeration | `a8f79b76006be6540446cbeb3d06d579a2b5088fbcf24c707ddd61db1ca97d26` |
| frontier hardware receipt | `fb19c230287052115e0b65b454bb52171d441f82a6176ba518b8160db7199fb0` |

**Decision:** close the naive disjoint-parent construction. The remaining
algorithmic requirement is boundary-compatible simplification (or a different
representation) that preserves crack-free mixed frontiers before any further
quality/cost claim. This screen is not a SIGGRAPH contribution or a mobile
result.

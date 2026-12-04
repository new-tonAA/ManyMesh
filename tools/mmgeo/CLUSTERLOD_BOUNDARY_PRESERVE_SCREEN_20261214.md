# Boundary-preserving ClusterLOD screen (2026-12-14)

## Decision

This research-only boundary-preserving simplifier is **closed** as a
quality--cost candidate. It produces legal disjoint mixed cuts, but the exact
1337-face cut is worse than the matched stock meshoptimizer control on every
quality metric and is slower on the Iris Xe screen. It does not establish a
SIGGRAPH method.

The result is useful because it isolates the remaining failure: disjoint
spatial grouping and crack avoidance are no longer the dominant issue in this
screen, but preserving every triangle touching an inter-region boundary spends
the budget without recovering the lost image quality.

## Frozen comparison

- Asset: the existing PolyHaven `chinese_armchair` development asset (2,675
  source triangles, 1,451 source vertices). This is not held-out evidence.
- Reference: the original 2,675-triangle source mesh with the existing
  area-weighted normals, not a hierarchy cut.
- Candidate: pinned meshoptimizer v1.3 ClusterLOD research copy, partition
  size 8, disjoint parent groups, and
  `CLUSTERLOD_PRESERVE_BOUNDARY_TRIANGLES=1`. Triangles touching a locked
  inter-region vertex remain fixed; only interior triangles are simplified.
- Matched control: stock attribute-aware meshoptimizer simplification at the
  exact 1,337-face budget, with the same source and normal reconstruction.
- Raster: the existing three fixed eyes, 256x256 grayscale, 4x MSAA, 16
  timestamped frames per batch and three batches.
- Hardware: Intel Iris Xe Graphics, D3D12, driver `31.0.101.4502`.
- Gate: non-inferior mean and worst PSNR, SSIM, LDR-FLIP, and silhouette XOR,
  plus at least 5% lower p50 GPU time. A pair passes only if all quality
  metrics pass and the cost margin passes.

## Results at 1,337 faces

The deltas below are `boundary-preserve - meshoptimizer`.

| metric | meshoptimizer | boundary-preserve | delta |
|---|---:|---:|---:|
| mean PSNR (dB) | 39.145732 | 38.376254 | -0.769479 |
| worst-view PSNR (dB) | 38.595114 | 37.569455 | -1.025659 |
| mean SSIM | 0.996912 | 0.995982 | -0.000930 |
| mean LDR-FLIP | 0.007875 | 0.008781 | +0.000906 |
| mean silhouette XOR | 0.000539 | 0.000931 | +0.000392 |
| p50 GPU pass (ms) | 0.127083 | 0.137396 | +8.11% |
| p95 GPU pass (ms) | 0.130706 | 0.141151 | +8.00% |

The boundary candidate and control both contain exactly 1,337 triangles. The
candidate therefore fails both the all-metric quality floor and the 5% cost
requirement; it is not a Pareto improvement.

## Topology and hierarchy audit

The boundary-preserving hierarchy has 16 groups and three independent root
chains. The graph audit reports no overlapping refinement pairs, and the
frontier enumerator found 150 mixed frontiers, 24 of which have zero duplicate
faces, zero degenerate triangles, and zero non-manifold edges. The native
`[3,4,5]` frontier is the exact 1,337-face candidate and has 223 boundary
edges, matching the source asset's open-chart structure rather than introducing
a duplicate/non-manifold cut.

This is a topology success but an image/cost failure. It does not justify
changing the production hierarchy or `.mmb` format.

## Reproduction

The experiment used the ignored research copy only:

```text
CLUSTERLOD_PARTITION_SIZE=8 \
CLUSTERLOD_DISJOINT_GROUPS=1 \
CLUSTERLOD_PRESERVE_BOUNDARY_TRIANGLES=1 \
CLUSTERLOD_JSON=out/clusterlod-boundary-screen-20261214/p8/hierarchy.json \
out/research-baselines/meshoptimizer-v1.3-instrumented-linux-build/meshoptdemo \
  out/polyhaven-fresh-asset-pool-20261125/assets/chinese_armchair/geometry.obj

python tools/mmgeo/obj_to_render_ply.py \
  out/clusterlod-boundary-screen-20261214/p8/level-1.obj \
  out/clusterlod-boundary-screen-20261214/p8/level-1.ply

python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate source=out/armchair-quality-frontier-20261210/source_fair.ply \
  --candidate meshoptimizer=out/armchair-official-clod-20261204/selector_meshopt_fair.ply \
  --candidate boundary_level1=out/clusterlod-boundary-screen-20261214/p8/level-1.ply \
  --asset chinese_armchair_boundary_preserve \
  --output out/clusterlod-boundary-screen-20261214/p8/hardware-level1.json
```

The WSL copy of the quality harness exposes only llvmpipe and lacks timestamp
queries, so it was not used as hardware evidence. The receipt above was run by
the existing Iris Xe/D3D12 Python harness; no CUDA, Android SDK, or new WSL
package was installed.

## Artifact hashes

| artifact | SHA-256 |
|---|---|
| patched `clusterlod.h` | `fdc1655f11cd69bd3fa2d23ab8ba687e9a34ecf269ad2111bfe6ca4638ae11d` |
| patched `nanite.cpp` | `d9830aca15dd196a75db016181f0aa4c17c7278529b198b2310a7ebaeedc5be3` |
| research Linux demo | `56dbb387fefa5efe6733bf8a5ab9ae5046c82c3057efde42d0ab656bab2ce509` |
| hierarchy JSON | `fda18a6a6063e4f51005cb071dac690e232e93230fb8e3a6d753bd03f07b5b9e` |
| graph audit | `aeb99336d44e16896676083a7f4e522b904e5d550dd54f0d28fbf02f96218fa6` |
| frontier audit | `706fb3f642be304cb76ea43a0940595d2ea211a56006a28ab3ef85bc86170fd2` |
| boundary level-1 PLY | `a7f9a7ecdb781334cc278d5f0d7332b92324a94f86c5dbcb4a12cfc565a8b187` |
| hardware receipt | `2e106a7b19f56e736d6b53c911d6880b4bb916adbff2c5212fa9455e1da7bb7b` |

The research demo hash is recorded with the exact value emitted by the local
build. The spaced form sometimes printed by a shell is not a separate hash.

## Consequence for the paper

There is still no tested SIGGRAPH-ready algorithm. The active branch remains a
single performance-first quality-floor investigation, but this mechanism is
now closed. A credible next step must change the representation or objective
and be preregistered against the same stock control; adding another boundary
weight or cluster-size toggle is not justified. Until a new method passes on
untouched assets, the honest deliverable is a benchmark/negative-result study,
not a mobile or neural reconstruction claim.

## Cross-asset transfer check: bronze ray

The same frozen settings were run on the already used PolyHaven
`bronze_ray_statue` development asset (1,844 source triangles, 922-face stock
control). The graph audit again found independent refinement links, but the
exact 922-face `[2,3]` frontier had **one non-manifold edge**, so it is
ineligible for the strict quality gate. Four of 16 enumerated frontiers passed
the topology counters, but none matched the 922-face stock budget; the nearest
topology-valid frontier was 1,081 faces.

For transparency only, the ineligible 922-face raster diagnostic scored 40.4072
dB mean PSNR versus 45.8849 dB for meshoptimizer (−5.4777 dB), increased mean
LDR-FLIP by 0.000943 and silhouette XOR by 0.000122, and was 4.85% slower
(0.114375 versus 0.109089 ms p50). These values are not admitted as a
quality result because the candidate fails the topology rule; they reinforce
the decision to close the mechanism rather than retune it.

The cross-asset raw artifacts are retained under
`out/clusterlod-boundary-screen-20261214/bronze/`:

```text
CLUSTERLOD_PARTITION_SIZE=8 \
CLUSTERLOD_DISJOINT_GROUPS=1 \
CLUSTERLOD_PRESERVE_BOUNDARY_TRIANGLES=1 \
CLUSTERLOD_JSON=out/clusterlod-boundary-screen-20261214/bronze/hierarchy.json \
out/research-baselines/meshoptimizer-v1.3-instrumented-linux-build/meshoptdemo \
  -n out/polyhaven-fresh-asset-pool-20261125/assets/bronze_ray_statue/geometry.obj

python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate source=out/selector-bronze-ray-20261205/source_fair.ply \
  --candidate meshoptimizer=out/selector-bronze-ray-20261205/meshopt_fair.ply \
  --candidate boundary_level1=out/clusterlod-boundary-screen-20261214/bronze/level-1.ply \
  --asset bronze_ray_boundary_preserve \
  --output out/clusterlod-boundary-screen-20261214/bronze/hardware-level1.json
```

| artifact | SHA-256 |
|---|---|
| hierarchy JSON | `df4179a66de688d0207a05cc5c66ba6d6039141f7f7aabe0d95e0e2bd1e1e19b` |
| graph audit | `599d8c693301120a5bd8f24070d92f4d119d4ecf914255eb39f03eb1e9672781` |
| frontier audit | `30c0a004510cd757883149d62e8e3af6d98613166800e73cb1d5bf49972f8649` |
| 922-face PLY | `071d2ae425505500fb8931bb0f816fbf66cad04b369ac5f4ec129da69ce3e8e4` |
| diagnostic hardware receipt | `2c991f8baac5cc68a1ec146cd1047100cf83164721f5680912a66e4ea216bb0e` |

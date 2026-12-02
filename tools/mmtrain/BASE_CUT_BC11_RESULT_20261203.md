# Where to place a locked cluster seam

The same pinned meshoptimizer WASM solver simplified each partition at
the original source and output face counts per node. We compared the
archived ManyMesh partition and two balanced pairwise exchanges. One
minimizes the number of internal seam edges. The other discounts edges
with larger source normal differences, which are likelier to separate
front- and back-facing triangles under isotropic orthographic directions.
All partitions keep the pair exterior and source positions fixed.

## Geometry and coverage

All 12 models reproduced the compatible stock OBJ hashes and matched all
488 node quotas, totaling 48,370 output faces per arm. Of 207 pairs, 104
admitted an edited layout, 100 offered no accepted exchange and three
fell back to the original geometry. One fallback failed directed edge
incidence and two changed the cut-open surface type. Admitted partitions
passed the original versus simplified patch checks, whole-mesh topology
and representative mixed-state checks. The atomic-pair check also tested
mixing different partitions across pair exteriors.

The 93 pairs where the compact and angular partitions differed contained
41,050 of 96,750 source faces. Nine models met the predeclared coverage
threshold. Across the 104 admitted pairs, the archived, compact and
angular cuts had 1,827, 1,757 and 1,715 internal seam edges, respectively.
The compact search reassigned 70 source faces and angular reassigned 382.
The edge-averaged opposite-facing probability on their seams was 5.31%
and 6.88%. The angular search changed both seam length in edges and
ownership more extensively. The comparison measures the complete
objective-driven repartition and cannot attribute a quality change
solely to increased contour alignment.

Median Python preparation was 2.29 s per model including the original
replay, both searches, geometry checks and export, with two workers.
The single meshoptimizer batch per model took 0.215 s at the median.
The batch includes all original and attempted patches. These timings are
offline and do not measure runtime hierarchy or raster cost.

## Matched-face image results

The source-group means weight 10 groups equally after averaging views
and models. Figures use the full source reference, 24 views per model
and 640×360 with 4× MSAA on Iris Xe through WSLg OpenGL/D3D12. The global
stock control matches total faces and can use a different partition.

| Partition | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Original compatible meshoptimizer | 54.811 | 0.998287 | 0.000982 | 0.0901 |
| Compact | 55.008 | 0.998327 | 0.000967 | 0.0878 |
| Angular | 55.055 | 0.998350 | 0.000960 | 0.0872 |
| Global meshoptimizer | 58.055 | 0.998963 | 0.000774 | 0.0545 |

| Contrast | Paired PSNR change (dB), 95% interval | Paired LDR-FLIP change, 95% interval |
|---|---:|---:|
| Angular minus compact | +0.047 [−0.021, +0.160] | −0.0000068 [−0.0000208, +0.0000018] |
| Angular minus original | +0.244 [+0.039, +0.494] | −0.0000214 [−0.0000426, −0.0000027] |
| Compact minus original | +0.197 [−0.020, +0.473] | −0.0000147 [−0.0000375, +0.0000028] |
| Angular minus global stock | −3.000 [−3.538, −2.471] | +0.0001858 [+0.0001463, +0.0002268] |

The angular variant improved both means against the archived partition.
The direct angular-versus-compact intervals include zero and miss the
frozen gate. Close this greedy angular configuration. Global stock
continues to lead at equal total faces, and the confirmation pool remains
unused. The independent audit verified the balanced source exchanges,
rehash-checked the 576 candidate captures and logs, and recovered the
paired PSNR estimates to within `1.42e-14` dB per frame.

At 100,000 samples in each direction, the group-mean p95 bidirectional
surface distance was 0.007375 for original, 0.007369 for compact and
0.007367 for angular, in normalized units. Their mean absolute normal
dots were 0.987249, 0.987443 and 0.987409, respectively.

| Asset | Faces per arm | Source faces in distinct pairs (%) | Compact minus original (dB) | Angular minus original (dB) | Angular minus compact LDR-FLIP |
|---|---:|---:|---:|---:|---:|
| rock_09 | 6,208 | 40.2 | +0.030 | +0.024 | +0.0000019 |
| Ottoman_01 | 2,120 | 74.6 | −0.227 | +0.293 | −0.0000645 |
| moon_rock_03 | 2,798 | 52.6 | +0.044 | +0.036 | 0.0000000 |
| moon_rock_06 | 3,460 | 57.5 | −0.039 | +0.050 | −0.0000065 |
| food_pears_asian_01 | 6,286 | 44.8 | +0.189 | +0.195 | −0.0000017 |
| lemon | 2,006 | 10.7 | 0.000 | −0.059 | +0.0000044 |
| drain_cleaner | 2,168 | 60.9 | +0.028 | +0.073 | −0.0000129 |
| dustpan | 2,164 | 11.8 | −0.001 | +0.015 | −0.0000007 |
| antique_ceramic_vase_01 | 4,704 | 19.0 | +1.126 | +1.085 | +0.0000050 |
| bronze_whale_statue | 1,908 | 53.5 | −0.014 | −0.020 | +0.0000053 |
| bull_head | 8,574 | 53.0 | +0.825 | +0.817 | +0.0000015 |
| concrete_cat_statue | 5,974 | 32.1 | +0.009 | −0.026 | −0.0000006 |

## Exact two-pair geometry probe

A separate geometry-only probe chose the pair with the most archived
internal seam edges on each of `rock_09` and `Ottoman_01`. It minimized
unweighted seam edges at exact side sizes and fixed exterior labels with
mixed-integer linear programming. It relaxed the topology constraints
for the bound, then checked the resulting cut-open source patches and
each side's exact stock simplification quota as postconditions.

| Model | Pair nodes | Original edges | Greedy compact edges | Proven minimum and feasible candidate | Reassigned faces |
|---|---|---:|---:|---:|---:|
| rock_09 | 302, 303 | 31 | 25 | 21 | 62 |
| Ottoman_01 | 102, 103 | 40 | 36 | 24 | 82 |

Both optimal partitions passed the local topology and budget checks.
This demonstrates room beyond the greedy objective in two cases. The
optimized assignments have no whole-model image or mixed-cut measurements.

- [Frozen protocol](BASE_CUT_BC11_PROTOCOL_20261203.md)
- [Geometry, quotas and moved face labels](base_cut_bc11_geometry_20261203.json)
- [Per-view image and surface scores](base_cut_bc11_scores_20261203.json)
- [Independent label and frame audit](base_cut_bc11_scores_AUDIT_20261203.json)
- [Exact two-pair cut bounds](base_cut_bc11_headroom_20261203.json)

## Reproduction

Use the existing WSL and the same archived references and camera pairs,
with neutral material, 640×360, 4× MSAA and Iris Xe OpenGL/D3D12.

```sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
python tools/mmtrain/prepare_repartitioned_meshoptimizer.py \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --out out/base-cut-bc11-repartition-20261203
python tools/mmtrain/score_repartitioned_meshoptimizer.py \
  --geometry out/base-cut-bc11-repartition-20261203/geometry_receipt.json \
  --out out/base-cut-bc11-repartition-scores-20261203
python tools/mmtrain/audit_repartitioned_meshoptimizer.py \
  out/base-cut-bc11-repartition-scores-20261203/score_receipt.json \
  --geometry out/base-cut-bc11-repartition-20261203/geometry_receipt.json \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --out out/base-cut-bc11-repartition-scores-20261203/score_audit.json
python tools/mmtrain/check_repartition_headroom.py \
  --geometry out/base-cut-bc11-repartition-20261203/geometry_receipt.json \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --out out/base-cut-bc11-repartition-headroom-20261203
```

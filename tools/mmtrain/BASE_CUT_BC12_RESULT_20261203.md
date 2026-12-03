# Whole-model test of certified balanced seams

The experiment allowed a pair to replace its BC-11 compact partition
only when the replacement had a strictly smaller certified seam and
preserved both node budgets and exterior face labels. All geometry was
simplified by the same pinned meshoptimizer `LockBorder` WASM build.

## Geometry admission

Among 207 pairs, 195 had an optimum certificate, 129 could not improve
their greedy cut, three had a shorter candidate that failed source
topology, and 63 passed local replacement checks. The remaining 12 were
uncertified and used the original greedy control. A complete model
could still fail the shared ownership or mixed-cut checks after locally
admitted replacements were assembled.

`rock_09` failed assembly and was excluded from scoring. In a follow-up
reconstruction, two new simplified patches used the same non-interface
edge with two incident triangles each. Combining those two states with
the remaining source patches produced a nonmanifold edge. This confirms
why a locally feasible optimum and an unchanged exterior are insufficient
for independent patch composition.

The 11 admitted models preserved 419 output quotas and 42,162 faces per
arm. Fifty pair replacements reassigned 1,412 source faces and removed
180 internal seam edges, from 2,687 to 2,507 across the audited pairs.
Accepted pairs cover 28,790 of 84,334 source faces. Eight models met the
quarter-source-face coverage threshold. Median preparation was 9.06 s
per admitted model with two workers, including replay, optimization,
validation and export. The median solver time per pair was 0.205 s.

The first attempt at rebuilding the control with a repacked stock request
batch failed the archived OBJ hash check. The completed attempt kept
BC-11's original batch in its original order and appended the new
requests. Every archived response entry and compact OBJ hash matched.
Neither attempt used candidate images to select geometry.

## Matched-face images

Means weight nine source groups equally after averaging each model's 24
views. All comparisons below use the same 11 admitted models and the same
full source reference, 640×360 output, 4× MSAA and Intel Iris Xe path.

| Partition | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Original compatible stock | 55.339 | 0.998436 | 0.000958 | 0.0877 |
| Greedy compact | 55.555 | 0.998481 | 0.000942 | 0.0851 |
| Greedy angular | 55.608 | 0.998508 | 0.000934 | 0.0844 |
| Certified compact | 55.516 | 0.998479 | 0.000939 | 0.0870 |
| Global stock | 58.745 | 0.999079 | 0.000745 | 0.0519 |

Against greedy compact, the primary PSNR difference was **−0.039 dB**
[−0.303, +0.164] and LDR-FLIP changed by **−0.0000028**
[−0.0000298, +0.0000234]. Shorter seams under the same objective missed
both thresholds. Certified compact beat original stock by 0.177 dB
[0.028, 0.381] and trailed global stock by 3.230 dB [2.725, 3.749].
Global stock matches total faces and can use a different partition.

At 100,000 samples in each direction, group-mean p95 bidirectional
distance in normalized units was 0.007501 for certified, 0.007506 for
greedy compact, and 0.007505 for greedy angular. Mean absolute normal
dot was 0.990023, 0.990046, and 0.990064, respectively.

| Asset | Faces per arm | Source faces in accepted pairs | Certified minus greedy PSNR (dB) | LDR-FLIP difference |
|---|---:|---:|---:|---:|
| Ottoman_01 | 2,120 | 62.5% | +0.466 | −0.0000867 |
| moon_rock_03 | 2,798 | 43.4% | +0.184 | −0.0000373 |
| moon_rock_06 | 3,460 | 53.8% | +0.083 | −0.0000022 |
| food_pears_asian_01 | 6,286 | 11.2% | +0.015 | −0.0000004 |
| lemon | 2,006 | 0.0% | 0.000 | 0.0000000 |
| drain_cleaner | 2,168 | 60.9% | −0.057 | +0.0000139 |
| dustpan | 2,164 | 0.0% | 0.000 | 0.0000000 |
| antique_ceramic_vase_01 | 4,704 | 33.3% | −0.943 | +0.0000757 |
| bronze_whale_statue | 1,908 | 30.2% | +0.131 | −0.0000007 |
| bull_head | 8,574 | 28.4% | +0.083 | −0.0000106 |
| concrete_cat_statue | 5,974 | 56.8% | −0.116 | +0.0000029 |

The independent audit replayed the face assignments, verified the 180-edge
reduction for admitted models, and recomputed the primary effect from 264
raw frames and the archived controls. Close the certified unweighted seam
objective as a quality intervention. Any subsequent partition objective
needs to test where seam placement affects rendered error and retain an
explicit cross-patch ownership gate. The confirmation set remains reserved.

- [Frozen protocol](BASE_CUT_BC12_PROTOCOL_20261203.md)
- [Pair certificates and geometry admission](base_cut_bc12_geometry_20261203.json)
- [Per-view image and surface scores](base_cut_bc12_scores_20261203.json)
- [Independent face and frame audit](base_cut_bc12_scores_AUDIT_20261203.json)

## Reproduction

Use the existing ManyMesh WSL Python metrics environment and the original
BC-11 worker receipts. The scorer uses the archived source, camera and
Iris Xe WSLg OpenGL/D3D12 path at 640×360 with 4× MSAA.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python tools/mmtrain/prepare_certified_seams.py \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --bc11-run out/base-cut-bc11-repartition-20261203 \
  --out out/base-cut-bc12-certified-replay-20261203
OMP_NUM_THREADS=2 python tools/mmtrain/score_certified_seams.py \
  --geometry out/base-cut-bc12-certified-replay-20261203/geometry_receipt.json \
  --out out/base-cut-bc12-certified-scores-20261203
python tools/mmtrain/audit_certified_seams.py \
  out/base-cut-bc12-certified-scores-20261203/score_receipt.json \
  --geometry out/base-cut-bc12-certified-replay-20261203/geometry_receipt.json \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --out out/base-cut-bc12-certified-scores-20261203/score_audit.json
```

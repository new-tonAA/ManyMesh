# Simplification domain size at equal face count

> BC-16 found a vertex-count error in the vendored JavaScript simplifier
> wrapper used for this run. The original face counts, topology checks, and
> frame scores remain properties of the archived outputs. Repeating the
> same patch with a different batch changed the generated triangles. The
> figures below describe the original run. The corrected primary comparison
> admitted ten pairs. See the [BC-16 audit](BASE_CUT_BC16_RESULT_20261203.md)
> and [BC-17 rerun](BASE_CUT_BC17_RESULT_20261203.md).

Groups of up to eight nodes recovered **1.903 dB PSNR** [1.572, 2.258]
over per-node stock simplification and reduced LDR-FLIP on all 12 models.
This closed **58.7%** of the baseline PSNR gap to global stock in dB.
The residual gap was **1.341 dB** [0.796, 1.992] at the same total faces.

BC-15 starts from the same individual source patches, quotas, and
position-only WASM meshoptimizer solver as BC-7. It pools the face quotas
of adjacent patches, locks the outer boundary of the union, and lets the
same simplifier remove internal boundaries. The archived whole-mesh
meshoptimizer output uses the same overall face count. Grouping operates
on the source adjacency graph and uses no image scores.

## Geometry

All 12 models passed the exact quota and mixed-state checks at every
group size, with 48,370 output faces per arm across 96,750 source faces.
The preparation replayed every per-node BC-7 OBJ byte-for-byte. The
per-node control starts from 488 patches and 11,015 shared source edges.

| Maximum group size | Effective groups | Successful multi-node source faces | Internalized edges | Fallback groups / attempted |
|---:|---:|---:|---:|---:|
| 2 | 331 | 63,444 | 2,331 | 57 / 214 |
| 4 | 213 | 76,514 | 4,372 | 24 / 135 |
| 8 | 91 | 94,458 | 6,851 | 2 / 73 |

Failed groups retained their previously validated solo-node meshes.
The geometry receipt includes both successful and failed attempts, their
node membership, and each quota. The median offline preparation time was
1.729 s per model, including all three group sizes, mesh export, and
mixed-state checks. The solver used the existing Node.js/WASM setup.

The two failures at capacity eight had nonmanifold or inconsistently
oriented edges. Both reinstated valid singleton outputs. Successful
groups covered at least 87.1% of every source mesh at that capacity.
Across all group sizes, 77 of 83 fallback entries were quota misses, with
the other six triggered by topology. These counts are per sweep arm, so
a group carried across capacities can appear in more than one arm.

## Image results

Each model was scored on 24 archived view-distance pairs with neutral
material, 640×360, native 4× MSAA, and Iris Xe via WSLg OpenGL/D3D12.
The reference is the full original source. All five arms use 48,370
triangles across the 12 models. Means give equal weight to the 10 source
groups after averaging views and models.

| Solver domain | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Per-node stock | 54.811 | 0.998287 | 0.000982 | 0.0901 |
| Up to 2 nodes | 55.449 | 0.998456 | 0.000933 | 0.0791 |
| Up to 4 nodes | 55.898 | 0.998536 | 0.000907 | 0.0757 |
| Up to 8 nodes | 56.714 | 0.998761 | 0.000846 | 0.0653 |
| Global stock | 58.055 | 0.998963 | 0.000774 | 0.0545 |

| Solver domain | PSNR vs per-node (dB) [95% CI] | LDR-FLIP vs per-node (×10⁻⁶) [95% CI] | Original dB gap recovered |
|---|---:|---:|---:|
| Up to 2 nodes | +0.638 [+0.187, +1.064] | −48.51 [−81.13, −21.29] | 19.7% |
| Up to 4 nodes | +1.087 [+0.475, +1.631] | −74.42 [−117.30, −41.10] | 33.5% |
| Up to 8 nodes | +1.903 [+1.572, +2.258] | −135.63 [−178.38, −93.77] | 58.7% |

Intervals use 20,000 paired source-group bootstrap draws. At capacity eight,
silhouette XOR fell by 0.0248 percentage points [−0.0323, −0.0171]. The mean
p95 bidirectional surface distance fell from 0.007375 to 0.007321 in normalized
source units. Mean absolute normal dot increased from 0.987249 to 0.988464.
Surface errors use 100,000 samples in each direction per model.
The independent audit rebuilt the group coverage and seam counts from the
source ownership and reproduced both gate metrics across 864 candidate
frames and 576 archived stock control frames.

| Model | Matched faces | Source in successful 8-node groups | PSNR gain, cap 2 (dB) | Cap 4 | Cap 8 | Cap 8 vs global stock |
|---|---:|---:|---:|---:|---:|---:|
| rock_09 | 6,208 | 100.0% | +0.267 | +0.847 | +1.334 | −0.450 |
| Ottoman_01 | 2,120 | 98.9% | +1.316 | +2.039 | +2.372 | −1.019 |
| moon_rock_03 | 2,798 | 100.0% | +0.432 | +1.547 | +1.732 | −0.146 |
| moon_rock_06 | 3,460 | 87.1% | +0.348 | −0.395 | +1.353 | −0.381 |
| food_pears_asian_01 | 6,286 | 100.0% | −0.868 | +0.950 | +1.697 | −2.156 |
| lemon | 2,006 | 100.0% | +0.592 | +1.045 | +1.882 | −1.167 |
| drain_cleaner | 2,168 | 97.0% | +0.564 | +0.553 | +1.105 | −3.700 |
| dustpan | 2,164 | 100.0% | +2.692 | +4.186 | +3.087 | −0.163 |
| antique_ceramic_vase_01 | 4,704 | 100.0% | +1.169 | +1.780 | +1.450 | −1.843 |
| bronze_whale_statue | 1,908 | 91.5% | +0.008 | +0.702 | +1.193 | −1.702 |
| bull_head | 8,574 | 94.8% | −0.013 | −1.007 | +2.777 | −1.349 |
| concrete_cat_statue | 5,974 | 100.0% | +1.616 | +1.641 | +2.733 | −0.529 |

Capacity eight passed the frozen diagnostic gate against per-node stock.
The gain comes with joint changes to which edges are locked, how the face
budget is pooled, and the domain of the optimizer. It justifies testing
larger simplification domains against current upstream clustered LOD at
matched switching granularity and frame cost. The static geometry result
leaves hierarchy transitions, global self-intersections, phone performance,
and quality on the reserved independent assets open.

- [Frozen protocol](BASE_CUT_BC15_PROTOCOL_20261203.md)
- [Geometry receipt](base_cut_bc15_geometry_20261203.json)
- [Frame and metric receipt](base_cut_bc15_scores_20261203.json)
- [Independent audit](base_cut_bc15_scores_AUDIT_20261203.json)

## Upstream baseline preflight

The unmodified meshoptimizer v1.3 Linux demo built with Clang 17.0.6. Its
`DUMP=1 meshoptdemo -n` smoke run on `rock_09` reported 12,416 source
triangles and emitted 5,889 faces, confirmed by counting OBJ face records.
The BC-15 arms for this model use 6,208 faces. The smoke run establishes
availability of the current upstream hierarchy and leaves cross-method
quality and runtime comparisons pending. The executable SHA-256 was
`53d61bc0553c48df0127d0aa8b337250980e7244c4fb938413597d319019f91b`.
[Pinned upstream source](https://github.com/zeux/meshoptimizer/tree/9e1f07b159d3cb777f1c67ed31fc11fd117986f4)

## Reproduction

Run the BC-15 scripts alongside the original worker and renderer archives
from the BC-7 and operator-floor experiments. The protocol, solver, renderer,
geometry, and frame hashes are recorded in the receipts. The base repository
revision before this study was `ce4a2e9ea81769115256100ed43617e68e65b863`.

```sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
python tools/mmtrain/prepare_grouped_meshoptimizer.py \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --bc6-run out/base-cut-bc6-partition-meshopt-20261203 \
  --out out/base-cut-bc15-grouped-20261203
python tools/mmtrain/score_grouped_meshoptimizer.py \
  --geometry out/base-cut-bc15-grouped-20261203/geometry_receipt.json \
  --out out/base-cut-bc15-grouped-scores-20261203
python tools/mmtrain/audit_grouped_meshoptimizer.py \
  --geometry out/base-cut-bc15-grouped-20261203/geometry_receipt.json \
  --scores out/base-cut-bc15-grouped-scores-20261203/score_receipt.json \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --out out/base-cut-bc15-grouped-scores-20261203/score_audit.json
```

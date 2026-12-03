# Replaying face allocations explains most of the pooled solver gain

Changing only the face quotas in the independent v1.3 group solves
improved PSNR by **+1.043 dB** [0.368, 1.868] and reduced LDR-FLIP by
**0.0000537** [−0.0001076, −0.0000082] across eight development models.
This recovers **94%** of the 1.109 dB point-estimate gain from pooling
those solves under the same internal locks. The lower PSNR limit missed
the frozen +0.5 dB practical threshold.

## Matched geometry and image results

Each pair uses 38,704 output faces across the eight original source
meshes. All 65 groups reached the exact quotas assigned by the archived
global locked solver. Each group preserved its directed exterior and
shared vertex-link ports. The whole meshes and representative mixed
assemblies passed topology checks. The v1.3 solves matched in both batch
orders. The old and replayed inputs differ only in their face targets.

The paired images use the original full source, 24 view-distance pairs
per model, neutral material, 640×360, and native 4× MSAA on Iris Xe via
WSLg OpenGL/D3D12. All eight source groups have equal weight. Intervals
use 20,000 paired source-group bootstrap draws.

| Independent v1.3 solve | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Original quotas | 56.682 | 0.998787 | 0.000802 | 0.06404 |
| Replayed quotas | 57.725 | 0.998917 | 0.000749 | 0.06095 |

Mean p95 bidirectional surface distance changed from 0.007332 to
0.007313 normalized source units. Mean absolute normal dot changed from
0.989110 to 0.989348. The sampler used 100,000 points per direction and
model. Median offline replay took 1.349 s per asset, including both
worker orders, geometry checks, and OBJ export. The independent audit
checked all 65 request pairs, 192 new frames and 960 archived frames.
The scorer independently recomputed PSNR and FLIP for the new frames.

| Comparison | PSNR (dB) [95% CI] | LDR-FLIP (×10⁻⁶) [95% CI] |
|---|---:|---:|
| Independent groups, replayed minus original quotas | +1.043 [+0.368, +1.868] | −53.70 [−107.63, −8.18] |
| Global locked minus independent at the same replayed quotas | +0.066 [−0.014, +0.123] | −3.91 [−11.37, +4.39] |
| Replayed groups minus official v1.3 cluster LOD | +0.075 [−0.258, +0.452] | +9.59 [−8.20, +28.04] |

| Asset | Faces | Quota replay gain (dB) | Remaining global-minus-replay gap (dB) |
|---|---:|---:|---:|
| rock_09 | 6,204 | −0.109 | +0.152 |
| moon_rock_03 | 2,796 | +0.070 | +0.046 |
| food_pears_asian_01 | 6,284 | +1.683 | +0.059 |
| lemon | 2,004 | +0.566 | +0.134 |
| drain_cleaner | 2,168 | +3.514 | +0.098 |
| antique_ceramic_vase_01 | 4,704 | +0.914 | −0.183 |
| bull_head | 8,570 | +1.401 | +0.064 |
| concrete_cat_statue | 5,974 | +0.307 | +0.157 |

The remaining change after matching quotas falls inside the frozen
small-effect PSNR band. The replay also falls inside that band against
the official hierarchy, where FLIP still has no resolved advantage.
This is an offline control driven by already solved global quotas. It
does not establish a new allocation rule, an equal-frame-time win, or a
result on the reserved confirmation assets.

- [Frozen protocol](BASE_CUT_BC19_PROTOCOL_20261203.md)
- [Geometry and quota receipt](base_cut_bc19_geometry_20261203.json)
- [Frame and metric receipt](base_cut_bc19_scores_20261203.json)
- [Independent quota and frame audit](base_cut_bc19_scores_AUDIT_20261203.json)

## Reproduction

Use the [BC-18 geometry and scores](BASE_CUT_BC18_RESULT_20261203.md), the
same WSL metrics environment, and the pinned upstream v1.3 module. The
base ManyMesh revision was `affe64e584f04ba9483fc436723b9cfa1dfd04af`.

```sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
python tools/mmtrain/measure_v13_quota_replay.py \
  --prior-geometry out/base-cut-bc18-modern-boundaries-20261203/geometry_receipt.json \
  --prior-scores out/base-cut-bc18-modern-scores-20261203/score_receipt.json \
  --module out/research-baselines/meshoptimizer-v1.3/js/meshopt_simplifier.js \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --out out/base-cut-bc19-quota-replay-20261203
python tools/mmtrain/audit_v13_quota_replay.py \
  --prior-geometry out/base-cut-bc18-modern-boundaries-20261203/geometry_receipt.json \
  --prior-scores out/base-cut-bc18-modern-scores-20261203/score_receipt.json \
  --geometry out/base-cut-bc19-quota-replay-20261203/geometry_receipt.json \
  --scores out/base-cut-bc19-quota-replay-20261203/score_receipt.json \
  --out out/base-cut-bc19-quota-replay-20261203/score_audit.json
```

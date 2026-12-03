# Quality cost of fixed interfaces with meshoptimizer v1.3

Replacing the corrected legacy solver with v1.3 at the same group quotas
changed PSNR by **−0.054 dB** [−0.220, +0.051]. Keeping v1.3 and the interfaces
fixed while pooling the solve gained **+1.109 dB** [0.451, 1.950]. Releasing
internal pins in the global call gained a further **+0.743 dB**
[0.451, 1.178]. The two global effects improved LDR-FLIP, and both PSNR
intervals fall short of the frozen +0.5 dB lower-bound criterion.

BC-18 uses the same eight source meshes, exact budgets, and effective
groups as BC-16. It changes how the simplifier handles domain boundaries
and group face allocations. All new arms use meshoptimizer v1.3's pinned
position-only endpoint solver and preserve original physical borders.

## Geometry and offline preparation

All eight models passed the three face-matching and topology checks,
with 38,704 output faces per arm. The grouped v1.3 arm reproduced each
BC-16 group quota. The global locked arm preserved the original group
interfaces and reconstructed the original group labels through the dual
graph. Its new group quotas were measured after simplification. The
two global calls used the same indices, positions, flags, and target.
They differed only in the internal vertex lock mask.

The cohort had 3,394 shared position slots. Every explicit shared lock
in the grouped arm was already on a group border, so there were zero
additional isolated locks relative to `LockBorder`. The global locked
solver transferred 3,630 faces between groups across the eight assets,
where transfers are half the sum of absolute quota changes. The per-model
range was 80–1,032 and the total face count stayed identical.

| Model | Exact faces | Groups | Shared pins | Reassigned faces |
|---|---:|---:|---:|---:|
| rock_09 | 6,204 | 10 | 705 | 446 |
| moon_rock_03 | 2,796 | 4 | 250 | 164 |
| food_pears_asian_01 | 6,284 | 11 | 323 | 1,032 |
| lemon | 2,004 | 4 | 190 | 80 |
| drain_cleaner | 2,168 | 4 | 136 | 254 |
| antique_ceramic_vase_01 | 4,704 | 6 | 390 | 398 |
| bull_head | 8,570 | 18 | 822 | 694 |
| concrete_cat_statue | 5,974 | 8 | 578 | 562 |

Median offline preparation took 2.769 s per model for both WASM worker
orders, the three new controls, mesh export, and topology validation. The
upstream v1.3 JavaScript simplifier test command passed in the same Node.js
environment used for the experiment. No runtime GPU or frame latency is
inferred from these offline timings.

## Paired image results

All arms use the original full source, 24 view-distance combinations per
model, neutral shading, 640×360, and native 4× MSAA on the same Iris Xe
WSLg OpenGL/D3D12 path. All eight source groups have equal weight.

| Arm | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Corrected legacy grouped | 56.736 | 0.998781 | 0.000795 | 0.06390 |
| Official v1.3 cluster LOD | 57.650 | 0.998919 | 0.000739 | 0.05864 |
| v1.3 grouped at fixed quotas | 56.682 | 0.998787 | 0.000802 | 0.06404 |
| v1.3 global with group locks | 57.791 | 0.998929 | 0.000745 | 0.05973 |
| v1.3 global with internal locks released | 58.534 | 0.999029 | 0.000696 | 0.05209 |

| Paired change | PSNR (dB) [95% CI] | LDR-FLIP (×10⁻⁶) [95% CI] |
|---|---:|---:|
| v1.3 grouped minus legacy grouped | −0.054 [−0.220, +0.051] | +7.40 [−1.20, +18.04] |
| Global locked minus v1.3 grouped | +1.109 [+0.451, +1.950] | −57.61 [−104.76, −16.67] |
| Global released minus global locked | +0.743 [+0.451, +1.178] | −48.16 [−69.27, −29.68] |
| v1.3 grouped minus official v1.3 cluster LOD | −0.968 [−1.601, −0.349] | +63.29 [+27.48, +105.37] |
| Global released minus official v1.3 cluster LOD | +0.884 [+0.315, +1.666] | −42.48 [−66.65, −20.33] |

The intervals use 20,000 paired source-group bootstrap draws. Global
release reduced group-mean p95 bidirectional surface distance from 0.007310
to 0.007302 and increased mean absolute normal dot from 0.989406 to
0.989727. The sampler used 100,000 points per direction and model.
The independent audit reproduced all 81 request pairs and their exact
pin changes, then rehashed 576 new frames and 384 archived frames and
recovered all paired PSNR intervals. The scoring process independently
recomputed FLIP for the new frames.

| Model | Version change (dB) | Pooling with locks (dB) | Lock release (dB) |
|---|---:|---:|---:|
| rock_09 | +0.039 | +0.043 | +0.450 |
| moon_rock_03 | −0.015 | +0.116 | +0.237 |
| food_pears_asian_01 | +0.077 | +1.742 | +0.369 |
| lemon | −0.066 | +0.700 | +0.721 |
| drain_cleaner | −0.588 | +3.612 | +2.091 |
| antique_ceramic_vase_01 | +0.074 | +0.731 | +0.845 |
| bull_head | −0.034 | +1.465 | +0.562 |
| concrete_cat_statue | +0.082 | +0.464 | +0.668 |

Updating the solver did not close the fixed-quota gap to official cluster
LOD. Pooling improves the score while preserving seams, but changes both
the distribution of faces and the simplification domain. The next control
replays the realized quotas with the original independent group solves.
The unlocked global cut has no independently selectable group interfaces.
The independent confirmation assets remain unused.

- [Frozen protocol](BASE_CUT_BC18_PROTOCOL_20261203.md)
- [Geometry, quotas, and WASM receipt](base_cut_bc18_geometry_20261203.json)
- [Frame hashes and image scores](base_cut_bc18_scores_20261203.json)
- [Independent request and frame audit](base_cut_bc18_scores_AUDIT_20261203.json)

## Reproduction

Run in the existing WSL metrics environment. Use the pinned meshoptimizer
v1.3 checkout from BC-16, the same ownership archives, and the archived
full references and paired comparator images. The base ManyMesh revision
was `affe64e584f04ba9483fc436723b9cfa1dfd04af`. Receipts record the module,
source, cameras, renderer, mesh and image SHA-256 hashes.

```sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
python tools/mmtrain/prepare_v13_boundary_controls.py \
  --upstream out/research-baselines/meshoptimizer-v1.3 \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --out out/base-cut-bc18-modern-boundaries-20261203
python tools/mmtrain/score_v13_boundary_controls.py \
  --geometry out/base-cut-bc18-modern-boundaries-20261203/geometry_receipt.json \
  --out out/base-cut-bc18-modern-scores-20261203
python tools/mmtrain/audit_v13_boundary_controls.py \
  --geometry out/base-cut-bc18-modern-boundaries-20261203/geometry_receipt.json \
  --scores out/base-cut-bc18-modern-scores-20261203/score_receipt.json \
  --out out/base-cut-bc18-modern-scores-20261203/score_audit.json
```

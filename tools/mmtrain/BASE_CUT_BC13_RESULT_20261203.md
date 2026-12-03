# Source occlusion as a seam-placement signal

BC-13 chooses the seam in each pair by either total projected contour
length or the projected length that survives source occlusion. It fixes
the number of seam edges at the BC-12 certified minimum and preserves the
two node face quotas and exterior owners. Both variants use the same
stock meshoptimizer build and the archived BC-12 worker prefix.

## Geometry and coverage

All 11 BC-12 geometry-admitted models passed assembly, with 42,162
output faces per arm. Of 161 candidate pairs, 71 produced identical
layouts and 50 failed to certify both optima within the per-arm time
limit. Those 121 pairs kept exactly the same BC-12 geometry in both
arms. The 40 pairs with different admitted layouts cover 14,894 of
84,334 source faces. Both variants use exactly 554 seam edges in those
pairs. Only Ottoman and Drain Cleaner met the quarter-source-face rule,
below the six-model gate. If every unfinished pair instead qualified
with distinct layouts, at most nine models could meet that gate. This
last bound measures possible coverage and makes no quality prediction.

For the accepted pairs, the projected contour lengths summed across
models and averaged over the 16 directions were 1.167 for facing-only
and 0.936 for the visibility-aware arm, in normalized source units.
After occlusion these totals were 0.390 and 0.536. The visibility-aware
arm therefore increased summed visible length by 37.6%, with strict
increases in 34 of 40 accepted pairs. The whole-triangle audit reproduced
both objectives within `6.94e-18`, independently of the grid used to find
potential occluders during construction. Median offline time through
WASM simplification was 18.54 s per model with two workers.

## Image results

Means weight nine source groups equally after averaging views per model.
The table includes all 11 models. Pairs that retain the shared control
contribute to the measured whole-model effect.

| Partition | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Original compatible stock | 55.339 | 0.998436 | 0.000958 | 0.0877 |
| Greedy compact | 55.555 | 0.998481 | 0.000942 | 0.0851 |
| Greedy angular | 55.608 | 0.998508 | 0.000934 | 0.0844 |
| Certified compact | 55.516 | 0.998479 | 0.000939 | 0.0870 |
| Facing-only | 55.538 | 0.998487 | 0.000938 | 0.0865 |
| Visibility-aware | 55.535 | 0.998489 | 0.000937 | 0.0863 |
| Global stock | 58.745 | 0.999079 | 0.000745 | 0.0519 |

Visibility minus facing-only was **−0.003 dB PSNR** [−0.035, +0.032]
and **−0.0000017 LDR-FLIP** [−0.0000077, +0.0000027]. Compared with
the archived greedy compact geometry, the PSNR change was −0.020 dB
[−0.302, +0.211]. Against certified compact, it was +0.019 dB
[−0.013, +0.061]. The visibility-aware arm trailed equal-total-face
global stock by 3.211 dB [2.701, 3.734].

At 100,000 samples per direction, group-mean p95 bidirectional distance
was 0.007506 for facing-only and 0.007503 for visibility-aware in
normalized source units. Mean absolute normal dot was 0.990044 and
0.990047, respectively.

| Asset | Matched faces | Source faces in changed pairs | PSNR difference (dB) | LDR-FLIP difference |
|---|---:|---:|---:|---:|
| Ottoman_01 | 2,120 | 45.3% | +0.107 | −0.0000230 |
| moon_rock_03 | 2,798 | 4.6% | −0.028 | +0.0000021 |
| moon_rock_06 | 3,460 | 11.1% | −0.001 | +0.0000016 |
| food_pears_asian_01 | 6,286 | 4.1% | −0.003 | 0.0000000 |
| lemon | 2,006 | 12.8% | −0.032 | +0.0000039 |
| drain_cleaner | 2,168 | 29.5% | +0.026 | −0.0000039 |
| dustpan | 2,164 | 17.7% | +0.007 | +0.0000003 |
| antique_ceramic_vase_01 | 4,704 | 12.2% | −0.066 | +0.0000033 |
| bronze_whale_statue | 1,908 | 23.5% | −0.160 | +0.0000134 |
| bull_head | 8,574 | 23.9% | +0.010 | −0.0000003 |
| concrete_cat_statue | 5,974 | 22.9% | +0.020 | −0.0000041 |

The independent audit replayed the accepted face assignments, verified
the matching seam counts, and recovered the primary interval from 528
raw frames. Close the two-second, exact-seam-count configuration at
the coverage gate. The descriptive image result covers the tested
assignments. Source contour length improved without a resolved change
in whole-model quality. The independent confirmation set remains unused.

- [Frozen protocol](BASE_CUT_BC13_PROTOCOL_20261203.md)
- [Geometry and pair eligibility](base_cut_bc13_geometry_20261203.json)
- [Independent contour weight audit](base_cut_bc13_weights_AUDIT_20261203.json)
- [Per-view image scores](base_cut_bc13_scores_20261203.json)
- [Independent frame and layout audit](base_cut_bc13_scores_AUDIT_20261203.json)

## Reproduction

Use the existing WSL metrics environment and the original BC-11 and
BC-12 worker receipts. The image comparison uses the full-resolution
source mesh, neutral material, Iris Xe WSLg OpenGL/D3D12, 640×360, 4×
MSAA and the archived 24 camera views per model.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python tools/mmtrain/prepare_visible_seams.py \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --bc11-run out/base-cut-bc11-repartition-20261203 \
  --bc12-run out/base-cut-bc12-certified-replay-20261203 \
  --out out/base-cut-bc13-visible-20261203
OMP_NUM_THREADS=2 python tools/mmtrain/score_visible_seams.py \
  --geometry out/base-cut-bc13-visible-20261203/geometry_receipt.json \
  --out out/base-cut-bc13-visible-scores-20261203
python tools/mmtrain/audit_visible_seams.py \
  out/base-cut-bc13-visible-scores-20261203/score_receipt.json \
  --geometry out/base-cut-bc13-visible-20261203/geometry_receipt.json \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --out out/base-cut-bc13-visible-scores-20261203/score_audit.json
python tools/mmtrain/audit_visible_seam_weights.py \
  --geometry out/base-cut-bc13-visible-20261203/geometry_receipt.json \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --out out/base-cut-bc13-visible-20261203/weight_audit.json
```

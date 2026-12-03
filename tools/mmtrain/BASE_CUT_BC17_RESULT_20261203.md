# Group-size effect after correcting the WASM vertex count

The eight-node layout recovered **+1.632 dB PSNR** over corrected per-node
simplification [1.076, 2.114 dB]. LDR-FLIP fell by **0.0001231**
[−0.0001764, −0.0000592]. Nine of the ten eligible models improved on
both metrics. The group-size effect reproduced on the frozen subset.

BC-17 rebuilds both sides of the BC-15 comparison with the corrected
WASM call from BC-16. The per-node arm retains each original face quota.
The grouped arm uses the same archived effective eight-node groups and
pooled quotas. Neither arm selects its geometry using rendered images.

## Eligibility

All four prepared layouts reached their exact original counts on all 12
models. The mixed-assembly audit excluded `rock_09` from the per-node,
two-node, and four-node arms because of nonmanifold or inconsistently
oriented edges. It excluded `dustpan` from the eight-node arm for the same
class of error. Ten models passed both primary arms, with 39,998 faces
per arm. Each remaining pair uses the same frozen 24 view-distance
combinations, original source, neutral material, 640×360 and native 4×
MSAA on Iris Xe. Both request orders agreed for every prepared layout.

## Image and geometry results

Means give equal weight to the nine source groups after averaging views
and models. The preregistered bootstrap resampled source groups 20,000
times. PSNR and LDR-FLIP were recomputed from 480 captured candidate frames.

| Arm | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Corrected per-node | 55.192 | 0.998436 | 0.000974 | 0.08780 |
| Corrected group-eight | 56.823 | 0.998833 | 0.000850 | 0.06476 |

Grouped minus per-node silhouette XOR was −0.02304 percentage points
[−0.03175, −0.01310]. Mean p95 bidirectional surface distance moved from
0.007539 to 0.007457 in normalized source units. Mean absolute normal dot
increased from 0.989820 to 0.990975. The geometry sampler used 100,000 points
per direction and model.

| Model | Matched faces | PSNR change (dB) | LDR-FLIP change (×10⁻⁶) |
|---|---:|---:|---:|
| Ottoman_01 | 2,120 | +2.351 | −272.49 |
| moon_rock_03 | 2,798 | +1.623 | −123.17 |
| moon_rock_06 | 3,460 | +1.052 | −139.33 |
| food_pears_asian_01 | 6,286 | +2.032 | −144.63 |
| lemon | 2,006 | +1.816 | −110.46 |
| drain_cleaner | 2,168 | +1.299 | −123.87 |
| antique_ceramic_vase_01 | 4,704 | −0.105 | +87.22 |
| bronze_whale_statue | 1,908 | +1.206 | −85.30 |
| bull_head | 8,574 | +1.883 | −156.56 |
| concrete_cat_statue | 5,974 | +2.866 | −170.35 |

The historical BC-15 gain on these same ten models was +1.861 dB. The
corrected result supports the static group-size effect with a lower point
estimate and different geometry eligibility. The separate exact-face
comparison against current clustered LOD still favors stock. This result
establishes no equal-time, temporal, or asset-held-out advantage.
[Current stock comparison](BASE_CUT_BC16_RESULT_20261203.md)

- [Frozen protocol](BASE_CUT_BC17_PROTOCOL_20261203.md)
- [Geometry and eligibility receipt](base_cut_bc17_geometry_20261203.json)
- [Raw frame hashes and scores](base_cut_bc17_scores_20261203.json)

## Reproduction

Use the same WSL metrics environment, BC-15 source archives, and Iris Xe
renderer as BC-16. Run these commands from the repository root.

```sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
python tools/mmtrain/prepare_corrected_group_budget_recheck.py
python tools/mmtrain/score_corrected_group_budget_recheck.py \
  --geometry out/base-cut-bc17-corrected-budget-preflight-20261203/geometry_receipt.json \
  --out out/base-cut-bc17-corrected-budget-scores-20261203
```

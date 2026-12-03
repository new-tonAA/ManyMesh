# Select fixed-budget seams by rendered error

BC-14 used actual MSAA output to choose among the BC-12 certified compact,
BC-13 facing-only, and BC-13 visibility-aware layouts for each of 40 seam
pairs. The composed meshes kept the exact node quotas and seam edge counts
of the partition controls. On held-out views of 11 development models, the
selector added **+0.044 dB PSNR** [0.017, 0.080] over certified compact.
The FLIP interval crossed zero. The selector missed the frozen quality
gate and trailed same-total-face global meshoptimizer by **3.241 dB**.

## Selection and verification

The candidates were reconstructed from the archived WASM worker requests
and responses, then verified against the complete BC-12 and BC-13 OBJ hashes.
Each trial changes one pair in the certified compact mesh and sums integer
RGB squared error against the pinned full source on six near even azimuths.
The selector kept 16 pairs at certified compact, chose facing-only for 11,
and chose visibility-aware for 13. The 75 distinct trial meshes contributed
450 selection frames. The median offline selection time was 17.96 s per
model, including trial captures and validation before composition.

All 11 composed meshes matched the exact per-node quotas and passed the
tested patch and whole-mesh topology checks, with 42,162 output faces in
each arm. The selector's composition was rendered again and evaluated on
132 held-out frames, the six odd azimuths at each of two distance scales
(3.3 and 5.2). Capture used 640×360, native 4× MSAA, neutral material and
Iris Xe via WSLg OpenGL/D3D12. Each reference is the full source mesh.

The independent audit rehashed 450 selection frames, 132 held-out
candidate frames, and 396 paired control frames. It recovered the local
choices and reproduced the held-out PSNR and LDR-FLIP intervals used in
the gate. On the selection cameras, the sum of the single-edit effects
predicted the composed RGB squared error exactly on 10 models and differed
by one integer squared-error unit on Bull Head.

## Held-out image results

Means weight the nine source groups equally after averaging views per
model. The global stock control uses the same total faces without the
per-node quota constraint.

| Control or candidate | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Certified compact | 55.508 | 0.998481 | 0.000939 | 0.0869 |
| Facing-only | 55.529 | 0.998488 | 0.000938 | 0.0865 |
| Visibility-aware | 55.525 | 0.998491 | 0.000937 | 0.0863 |
| Render-scored selection | 55.552 | 0.998498 | 0.000936 | 0.0859 |
| Global meshoptimizer | 58.793 | 0.999074 | 0.000746 | 0.0520 |

Differences below are selection minus control. Confidence intervals are
the 2.5th and 97.5th percentiles of 20,000 paired bootstrap draws over
source groups.

| Control | PSNR difference (dB) [95% CI] | LDR-FLIP difference (×10⁻⁶) [95% CI] |
|---|---:|---:|
| Certified compact | +0.044 [+0.017, +0.080] | −3.06 [−6.98, +0.61] |
| Facing-only | +0.023 [+0.005, +0.047] | −2.59 [−5.70, −0.34] |
| Visibility-aware | +0.027 [+0.011, +0.044] | −0.84 [−3.32, +2.14] |
| Global meshoptimizer | −3.241 [−3.802, −2.707] | +189.43 [+148.51, +230.60] |

Against certified compact, silhouette XOR changed by −0.00096 percentage
points [−0.00190, −0.00023]. The group-mean p95 bidirectional surface
distance at 100,000 samples per direction was 0.007502 in normalized
source units for the selector and 0.007501 for certified compact. Mean
absolute normal dot was 0.990073 and 0.990023, respectively.

| Model | Faces | Pairs changed | PSNR difference vs certified compact (dB) | LDR-FLIP difference (×10⁻⁶) |
|---|---:|---:|---:|---:|
| Ottoman_01 | 2,120 | 3 | +0.1733 | −15.60 |
| moon_rock_03 | 2,798 | 1 | +0.0767 | −5.84 |
| moon_rock_06 | 3,460 | 1 | +0.0090 | −0.12 |
| food_pears_asian_01 | 6,286 | 1 | +0.0005 | −0.001 |
| lemon | 2,006 | 1 | +0.0258 | −3.05 |
| drain_cleaner | 2,168 | 1 | −0.0109 | +7.83 |
| dustpan | 2,164 | 1 | +0.0231 | −0.77 |
| antique_ceramic_vase_01 | 4,704 | 2 | +0.0539 | −3.07 |
| bronze_whale_statue | 1,908 | 2 | +0.0240 | −2.19 |
| bull_head | 8,574 | 8 | +0.0474 | −3.89 |
| concrete_cat_statue | 5,974 | 3 | +0.0380 | −5.26 |

Close the tested selector. Its lower PSNR bound had to exceed +0.5 dB
and its upper FLIP bound had to fall below zero against each partition
control. A different candidate generator or joint search would need its
own evidence. The independent confirmation assets remain unscored.
Hierarchy transitions, equal-time runtime quality, and physical-phone
performance remain unmeasured in this experiment.

- [Frozen protocol](BASE_CUT_BC14_PROTOCOL_20261203.md)
- [Geometry preflight](base_cut_bc14_geometry_20261203.json)
- [Render choices and scored frames](base_cut_bc14_scores_20261203.json)
- [Independent frame audit](base_cut_bc14_scores_AUDIT_20261203.json)

## Reproduction

Start on repository revision `19faae86c2c9bf49ed7531bb9da994f495fd3a7d`
with these BC-14 scripts and the original worker and renderer archives. The
receipts pin the script, renderer, camera, and per-frame hashes. Run from the
repository root mounted in the existing WSL metrics environment.

```sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
python tools/mmtrain/prepare_render_scored_seams.py \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --bc11-run out/base-cut-bc11-repartition-20261203 \
  --bc12-run out/base-cut-bc12-certified-replay-20261203 \
  --bc13-run out/base-cut-bc13-visible-20261203 \
  --out out/base-cut-bc14-render-pairs-20261203
python tools/mmtrain/score_render_scored_seams.py \
  --geometry out/base-cut-bc14-render-pairs-20261203/geometry_receipt.json \
  --out out/base-cut-bc14-render-scores-20261203
python tools/mmtrain/audit_render_scored_seams.py \
  out/base-cut-bc14-render-scores-20261203/score_receipt.json \
  --geometry out/base-cut-bc14-render-pairs-20261203/geometry_receipt.json \
  --out out/base-cut-bc14-render-scores-20261203/score_audit.json
```

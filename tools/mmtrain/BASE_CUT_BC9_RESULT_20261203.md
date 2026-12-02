# Pair-local face allocation with locked and synchronized seams

This study adds the two complementary face-allocation controls to BC-8.
They use the same 12 development assets, the same original meshes, and
the same pairs and total face counts. Each qualified pair keeps two
separate patches and varies their exact face split. The solver chooses
among existing prefix meshes by the sum of the accepted area-weighted
QEM costs. It uses the same collapse trajectory for the archived split
and for the new split separately under each seam condition.

## Geometry and coverage

All 12 models reproduced the locked, synchronized and union BC-8 OBJ
hashes and passed the fixed-block topology and exact-count checks. The
201 previously qualified pairs supplied the candidate splits. The six
fallback pairs and unpaired patches stayed unchanged. On the locked
seams, 185 pairs changed their split and transferred 1,750 faces across
their budgets. On the synchronized seams, 187 pairs changed their split
and transferred 2,010 faces. These pairs represent 80,506 and 81,018 of
96,750 original faces respectively. Under both conditions, all 12 models
exceeded the preregistered half-source-face coverage rule.

Median Python preparation time was 15.24 s per model with two workers.
This includes both allocation sweeps, replaying the seam and union
controls, topology checks, and OBJ export. The experiment uses pair-local
budget reallocation and fixed atomic pair blocks. The cumulative queue
cost counts accumulated quadric error more than once and serves as a
selection heuristic. The study does not assess global self-intersection,
hierarchy transitions, equal frame time or phones.

## Matched-face image results

The source-group means weight the 10 groups equally after averaging views
and models. The union and meshoptimizer comparisons use the same total
face counts.

| Arm | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Locked, original split | 51.387 | 0.996860 | 0.001310 | 0.1300 |
| Locked, reallocated | 51.511 | 0.996888 | 0.001306 | 0.1298 |
| Synchronized, original split | 51.238 | 0.996797 | 0.001330 | 0.1318 |
| Synchronized, reallocated | 51.311 | 0.996821 | 0.001333 | 0.1293 |
| Union QEM | 51.850 | 0.997107 | 0.001254 | 0.1195 |
| Compatible meshoptimizer | 54.811 | 0.998287 | 0.000982 | 0.0901 |
| Global meshoptimizer | 58.055 | 0.998963 | 0.000774 | 0.0545 |

| Paired contrast | PSNR change (dB), 95% interval | LDR-FLIP change, 95% interval |
|---|---:|---:|
| Reallocation with locked seams | +0.124 [+0.015, +0.241] | −0.000003 [−0.000021, +0.000016] |
| Reallocation with synchronized seams | +0.073 [−0.029, +0.198] | +0.000004 [−0.000013, +0.000018] |
| Difference between those allocation gains | −0.051 [−0.147, +0.038] | +0.000007 [−0.000006, +0.000020] |
| Synchronized minus locked under reallocation | −0.199 [−0.562, +0.153] | +0.000027 [−0.000012, +0.000072] |
| Union minus reallocated locked | +0.339 [+0.222, +0.470] | −0.000052 [−0.000071, −0.000036] |
| Reallocated locked minus compatible stock | −3.300 [−4.128, −2.613] | +0.000325 [+0.000229, +0.000420] |

Locked reallocation recovered 0.124 dB of the 0.463 dB mean gap between
locked and union QEM. The remaining 0.339 dB includes the union's ability
to change the seam and to choose a different collapse sequence. The
experiment cannot attribute that gap to either factor in isolation. Mean
bidirectional p95 surface distance moved from 0.007977 to 0.007930 with
locked seams and from 0.008020 to 0.007995 with synchronized seams, using
100,000 samples per direction in normalized source units. Mean absolute
normal dot changed from 0.981967 to 0.982190 and from 0.981407 to
0.981457, respectively.

| Asset | Total faces | Faces transferred, locked | Faces transferred, synchronized | PSNR gain, locked (dB) | PSNR gain, synchronized (dB) |
|---|---:|---:|---:|---:|---:|
| rock_09 | 6208 | 146 | 186 | +0.197 | −0.053 |
| Ottoman_01 | 2120 | 44 | 42 | +0.174 | −0.012 |
| moon_rock_03 | 2798 | 86 | 102 | −0.016 | +0.002 |
| moon_rock_06 | 3460 | 134 | 162 | +0.219 | −0.064 |
| food_pears_asian_01 | 6286 | 386 | 400 | −0.039 | +0.070 |
| lemon | 2006 | 58 | 72 | −0.070 | +0.012 |
| drain_cleaner | 2168 | 44 | 64 | +0.035 | +0.159 |
| dustpan | 2164 | 112 | 124 | +0.363 | +0.016 |
| antique_ceramic_vase_01 | 4704 | 148 | 166 | −0.157 | −0.155 |
| bronze_whale_statue | 1908 | 78 | 90 | +0.189 | −0.093 |
| bull_head | 8574 | 286 | 342 | +0.211 | +0.266 |
| concrete_cat_statue | 5974 | 228 | 260 | +0.509 | +0.512 |

Both allocation arms missed the frozen PSNR and FLIP thresholds. Close
the tested cumulative-cost allocator. Compatible stock still leads at
identical total faces, and the reserved confirmation assets remain unused.
The independent audit rehashed 576 new frames, checked the exact-sum
selections, and reproduced the primary and interaction PSNR intervals.

- [Frozen protocol](BASE_CUT_BC9_PROTOCOL_20261203.md)
- [Face splits, objective curves and topology receipt](base_cut_bc9_geometry_20261203.json)
- [Per-view scores and capture receipt](base_cut_bc9_scores_20261203.json)
- [Independent image and split audit](base_cut_bc9_scores_AUDIT_20261203.json)

## Reproduction

The measurement uses Iris Xe through WSLg OpenGL/D3D12, native 640×360,
4× MSAA, neutral material, and 24 fixed camera poses per source mesh.
The workstation command sequence is:

```sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
python tools/mmtrain/prepare_paired_face_allocation.py \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --bc6 out/base-cut-bc6-partition-meshopt-20261203/geometry_receipt.json \
  --out out/base-cut-bc9-paired-face-allocation-20261203
python tools/mmtrain/score_paired_face_allocation.py \
  --geometry out/base-cut-bc9-paired-face-allocation-20261203/geometry_receipt.json \
  --out out/base-cut-bc9-paired-face-scores-20261203
python tools/mmtrain/audit_paired_face_allocation.py \
  out/base-cut-bc9-paired-face-scores-20261203/score_receipt.json \
  --geometry out/base-cut-bc9-paired-face-allocation-20261203/geometry_receipt.json \
  --out out/base-cut-bc9-paired-face-scores-20261203/score_audit.json
```

The first capture stopped at the synchronized `moon_rock_03` 5.2-distance
batch with an empty renderer log. The identical batch rendered all 12 frames
in a separate retry. The score run resumed with its first two completed
models and preserved the unfinished capture directory. The renderer,
commands, camera hashes and geometry remained bound to the frozen inputs.

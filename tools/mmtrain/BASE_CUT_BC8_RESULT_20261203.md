# Synchronized internal seam edits at matched face counts

The fixed-partition prototype paired adjacent nodes and compared locked
endpoint QEM, synchronized seam collapses at the original node quotas, and
single-patch union QEM at the sum of those quotas. Each pair's exterior
was fixed. The 12 development assets are the geometry-admitted BC-7
subset, with 10 source groups. Each arm used the original full mesh,
24 fixed cameras per asset, 640×360, neutral material and 4× MSAA on
Intel Iris Xe via WSLg OpenGL/D3D12.

## Geometry admission

All 12 models matched the exact total face budgets, preserved the checked
topology and exterior boundaries, and admitted synchronized edits over
more than half their source faces. Across the cohort, 201 of 207 adjacent
node pairs qualified, representing 85,754 of 96,750 source faces. The
edited pairs used 1,270 shared-edge collapses. Four candidate pairs could
not supply an even prefix of two collapses, and two failed the directed
seam splice check. The six failures used identical compatible stock
geometry in all three arms. The geometry receipt retains those reasons,
all replacements, target counts and exported mesh hashes.

The audits cover fixed pair blocks, whose two sides transition together.
Each check includes the source and all candidate states, their directed
exterior and protected vertex fans, assembled meshes and one mixed-state
sample per asset. Global intersections, all original hierarchy cuts,
temporal stability, runtime cost and phone performance remain open.

## Image quality and decision

Means weight source groups equally after averaging each model's views.
The two archived meshoptimizer arms share the face count and acquisition
conditions. The BC-8 locked arm solves each patch in isolation and shares
the fallback geometry with the other two BC-8 arms. The BC-3 endpoint
control instead solved the quota-constrained mesh as a whole.

| Arm | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Locked | 51.387 | 0.996860 | 0.001310 | 0.1300 |
| Synchronized | 51.238 | 0.996797 | 0.001330 | 0.1318 |
| Union | 51.850 | 0.997107 | 0.001254 | 0.1195 |
| Compatible meshoptimizer | 54.811 | 0.998287 | 0.000982 | 0.0901 |
| Global meshoptimizer | 58.055 | 0.998963 | 0.000774 | 0.0545 |

Synchronized minus locked was **−0.149 dB** PSNR with a 95% source-group
bootstrap interval of [−0.483, +0.162] and **+0.000020 LDR-FLIP**
[−0.000018, +0.000069]. Both fail the frozen improvement thresholds.
Synchronized trailed union by 0.612 dB [0.310, 0.926], compatible
meshoptimizer by 3.573 dB [2.944, 4.357], and global meshoptimizer by
6.817 dB [5.846, 7.990]. The union comparison changes both the interface
and the allocation of faces between sides.

| Asset | Faces per arm | Edited source faces (%) | Synchronized minus locked (dB) | LDR-FLIP difference |
|---|---:|---:|---:|---:|
| rock_09 | 6208 | 89.7 | +0.101 | −0.000014 |
| Ottoman_01 | 2120 | 80.7 | −0.936 | +0.000206 |
| moon_rock_03 | 2798 | 77.1 | −0.162 | +0.000012 |
| moon_rock_06 | 3460 | 94.5 | +0.040 | −0.000019 |
| food_pears_asian_01 | 6286 | 90.3 | −1.099 | +0.000043 |
| lemon | 2006 | 90.4 | +0.379 | −0.000045 |
| drain_cleaner | 2168 | 93.4 | −0.023 | +0.000035 |
| dustpan | 2164 | 85.7 | −0.015 | +0.000061 |
| antique_ceramic_vase_01 | 4704 | 89.1 | +0.136 | −0.000032 |
| bronze_whale_statue | 1908 | 76.9 | −1.012 | +0.000074 |
| bull_head | 8574 | 88.8 | −0.138 | −0.000010 |
| concrete_cat_statue | 5974 | 92.5 | +0.668 | −0.000046 |

The group-mean p95 bidirectional surface distance in normalized source
units was 0.007977 for locked, 0.008020 for synchronized and 0.007810 for
union, using 100,000 samples per direction. Mean absolute normal dot was
0.981967, 0.981407 and 0.982973, respectively. Median Python preparation
time was 11.45 s per eligible asset, including all three arms, checks
and OBJ export, with two models processed concurrently.

The separate image audit rehashed 864 candidate frames and their source
reference frames, checked camera and adapter logs, and reproduced the
primary PSNR statistic from integer RGB. The largest PSNR discrepancy
was 1.42×10⁻¹⁴ dB. Close the bounded seam prepass on this development
cohort. A different partition or collapse objective would need a frozen
comparison against at least the locked, union and compatible stock arms
before using the reserved confirmation pool.

- [Frozen protocol](BASE_CUT_BC8_PROTOCOL_20261203.md)
- [Geometry and fallback receipt](base_cut_bc8_geometry_20261203.json)
- [Per-view scores and capture receipt](base_cut_bc8_scores_20261203.json)
- [Independent image audit](base_cut_bc8_scores_AUDIT_20261203.json)

## Reproduction

Use the archived BC-6 meshoptimizer responses, source ownership, source
seam data and Iris Xe camera archive. Run in the existing workstation WSL
session from `/mnt/e/ManyMesh` with the existing metrics environment.

```sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
python tools/mmtrain/prepare_synchronized_seams.py \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --bc6 out/base-cut-bc6-partition-meshopt-20261203/geometry_receipt.json \
  --out out/base-cut-bc8-synchronized-seams-20261203
python tools/mmtrain/score_synchronized_seams.py \
  --geometry out/base-cut-bc8-synchronized-seams-20261203/geometry_receipt.json \
  --out out/base-cut-bc8-synchronized-scores-20261203
python tools/mmtrain/audit_synchronized_seam_scores.py \
  out/base-cut-bc8-synchronized-scores-20261203/score_receipt.json \
  --geometry out/base-cut-bc8-synchronized-seams-20261203/geometry_receipt.json \
  --out out/base-cut-bc8-synchronized-scores-20261203/score_audit.json
```

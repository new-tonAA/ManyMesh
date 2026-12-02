# Removing inherited error from endpoint-QEM ranking

BC-10 repeats the global BC-3 endpoint simplifier while preserving source
ownership, locked boundaries and every node quota. One intervention subtracts
the cost that a fixed vertex inherited from previous collapses in other
patches. The other ranks each proposal by its signed change in total quadric
energy. Both use the original endpoint positions and BC-3 legality checks.

At a fixed endpoint, the signed change reduces to the removed vertex's
quadric evaluated at the destination minus its current evaluation. The
fixed endpoint's accumulated matrix cancels. This identity explains the
removal of the cross-patch term in the objective. It leaves potential
dependencies in the topology and legality checks.

## Geometry and priority checks

All 12 assets reproduced the BC-3 OBJ and material hashes and passed all
488 exact node counts, for 48,370 faces per arm across the cohort. Both
interventions preserved the checked assembled topology, protected position
membership and directed patch borders. The composability audit checked
each source and simplified patch's protected fan endpoints, edge and face
owners, and one representative mixed cut per asset.

| Arm | Accepted collapses | Absorptions at protected slots | With inherited error from other patches | Negative queue costs | Median solve (s) |
|---|---:|---:|---:|---:|---:|
| BC-3 endpoint QEM | 24,190 | 3,018 | 179 | 0 | 8.38 |
| Subtract other-patch error | 24,190 | 3,115 | 296 | 0 | 9.41 |
| Marginal error | 24,190 | 2,722 | 232 | 26 | 6.84 |

The inherited-error column counts prior contributions above `1e-12`
in normalized quadric units along each arm's own trajectory. The marginal
ranking cancels those terms even when they are present in its matrix.
Priority replay matched the accepted queue keys to within `4.94e-17`.
At pinned destinations, the cancellation identity held to within `2.09e-17`.
The subtraction changed 11 final OBJ hashes and marginal ranking changed
all 12. Median Python solve time is descriptive, with two assets run
concurrently. The marginal implementation queues just the two endpoint
proposals, whereas the old solver can also queue placements later rejected
by the endpoint filter. These timings alone cannot isolate ranking cost.

## Image quality and decision

Means weight the 10 source groups equally after averaging views and models.
Compatible stock uses the same per-node quotas. Global stock matches the
overall face budget.

| Arm | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| BC-3 endpoint QEM | 54.475 | 0.998279 | 0.000954 | 0.0880 |
| Subtract other-patch error | 54.461 | 0.998271 | 0.000955 | 0.0889 |
| Marginal error | 54.585 | 0.998332 | 0.000930 | 0.0856 |
| Compatible meshoptimizer | 54.811 | 0.998287 | 0.000982 | 0.0901 |
| Global meshoptimizer | 58.055 | 0.998963 | 0.000774 | 0.0545 |

| Intervention and comparator | Paired PSNR difference (dB), 95% interval | Paired LDR-FLIP difference, 95% interval |
|---|---:|---:|
| Subtraction minus endpoint QEM | −0.014 [−0.035, +0.004] | +0.0000013 [−0.0000008, +0.0000034] |
| Subtraction minus compatible stock | −0.350 [−0.824, +0.011] | −0.0000269 [−0.0000510, −0.0000031] |
| Marginal minus endpoint QEM | +0.110 [−0.084, +0.262] | −0.0000236 [−0.0000361, −0.0000121] |
| Marginal minus compatible stock | −0.226 [−0.769, +0.218] | −0.0000517 [−0.0000816, −0.0000218] |
| Marginal minus global stock | −3.470 [−4.451, −2.623] | +0.0001556 [+0.0001013, +0.0002069] |

The marginal arm improved LDR-FLIP over endpoint QEM and compatible stock
on the reused cohort. Against endpoint QEM, its PSNR interval crossed zero,
and the upper bound was below the predeclared +0.5 dB improvement target.
Neither arm passed the development gate. Keep the metric-specific benefit
visible and leave the reserved confirmation pool untouched.

With 100,000 samples per direction, group-mean p95 bidirectional distance
was 0.007362 for endpoint QEM, 0.007364 for subtraction, and 0.007355 for
marginal error in normalized units. Mean absolute normal dot was 0.987637,
0.987641 and 0.987810, respectively.

| Asset | Faces per arm | Subtraction ΔPSNR (dB) | Subtraction ΔFLIP | Marginal ΔPSNR (dB) | Marginal ΔFLIP |
|---|---:|---:|---:|---:|---:|
| rock_09 | 6,208 | −0.028 | +0.000004 | +0.290 | −0.000031 |
| Ottoman_01 | 2,120 | −0.008 | −0.000004 | +0.279 | −0.000044 |
| moon_rock_03 | 2,798 | 0.000 | 0.000000 | +0.310 | −0.000041 |
| moon_rock_06 | 3,460 | −0.005 | 0.000000 | +0.077 | −0.000018 |
| food_pears_asian_01 | 6,286 | +0.027 | −0.000001 | +0.061 | −0.000005 |
| lemon | 2,006 | −0.007 | −0.000001 | +0.114 | −0.000023 |
| drain_cleaner | 2,168 | 0.000 | 0.000000 | −0.063 | −0.000012 |
| dustpan | 2,164 | 0.000 | 0.000000 | −0.590 | 0.000000 |
| antique_ceramic_vase_01 | 4,704 | +0.015 | +0.000003 | +0.430 | −0.000063 |
| bronze_whale_statue | 1,908 | +0.020 | −0.000004 | −0.649 | +0.000009 |
| bull_head | 8,574 | −0.079 | +0.000006 | +0.373 | −0.000028 |
| concrete_cat_statue | 5,974 | −0.065 | +0.000007 | +0.036 | −0.000004 |

The per-model differences use endpoint QEM as the comparator. The
independent audit recomputed PSNR on 576 new raw images and reproduced
the paired intervals against all three archived controls.

## Independent patch solving probe

A post-hoc geometry comparison checked whether the marginal priority
also makes independent patch solving produce the welded output. All
69 nodes on `rock_09` matched the welded oriented triangles. On
`Ottoman_01`, 13 of 22 nodes matched and 108 faces were replaced. Giving
each independent solver the welded source's protected-edge catalog
left 11 of 22 Ottoman nodes identical and replaced 635 faces. All
assemblies matched their face budgets and the checked welded topology.
The counterexample separates cancellation of the scalar queue term
from equivalence of the permissible contraction sequences.

- [Frozen protocol](BASE_CUT_BC10_PROTOCOL_20261203.md)
- [Geometry, cost replay and exact quotas](base_cut_bc10_geometry_20261203.json)
- [Per-view scores and captures](base_cut_bc10_scores_20261203.json)
- [Independent PSNR audit](base_cut_bc10_scores_AUDIT_20261203.json)
- [Two-mesh independent solve probe](base_cut_bc10_isolation_20261203.json)

## Reproduction

Use the existing workstation WSL, the original source and ownership
artifacts, and the pinned Iris Xe renderer with neutral material, 640×360
and 4× MSAA. Each model uses the same 24 camera and distance pairs as BC-7.

```sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
python tools/mmtrain/prepare_collapse_priority.py \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --out out/base-cut-bc10-collapse-priority-20261203
python tools/mmtrain/score_collapse_priority.py \
  --geometry out/base-cut-bc10-collapse-priority-20261203/geometry_receipt.json \
  --out out/base-cut-bc10-collapse-priority-scores-20261203
python tools/mmtrain/audit_collapse_priority.py \
  out/base-cut-bc10-collapse-priority-scores-20261203/score_receipt.json \
  --geometry out/base-cut-bc10-collapse-priority-20261203/geometry_receipt.json \
  --out out/base-cut-bc10-collapse-priority-scores-20261203/score_audit.json
python tools/mmtrain/check_collapse_priority_isolation.py \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --out out/base-cut-bc10-collapse-priority-20261203/isolation_receipt.json
```

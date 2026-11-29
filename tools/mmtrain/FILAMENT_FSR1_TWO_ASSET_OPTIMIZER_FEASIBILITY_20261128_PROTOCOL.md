# Two-asset FSR1 geometry optimizer feasibility protocol

Status: **frozen before candidate captures for this experiment.** This is a
development feasibility screen, not a confirmation study or novelty claim.
Its decision question is whether the geometry-qualified midpoint CPU FSR1
estimator can produce one legal training-loss-decreasing update for the
boundary-locked ManyMesh geometry and each exact-face simplifier control on two
reused assets, under a matched 32-direction probe and line-search budget.

## Method, controls, and reject condition

Apply one fixed-topology position update to each frozen base geometry, using a
midpoint CPU FSR1 loss gradient projected onto measured Filament input secants.
Compare the updated ManyMesh cut with independently updated exact-face
meshoptimizer and QEM cuts where the frozen assets provide eligible matches.
All arms use the original full-resolution source render as reference and the
same final Filament 4x-MSAA plus FSR1 EASU/RCAS path. Reject this feasibility
route before held-out scoring if any arm lacks 32 legal serialized direction
pairs, fails renderer parity or directional-estimator checks, or has no legal
strictly decreasing training update.

This screen follows the passed one-geometry boundary-locked estimator check
and the passed second-geometry derivative-transfer check. It does not reopen
the earlier invalid multi-cut result: that receipt had serialized perturbations
below its normal floor. The current test uses one cut per asset, a fresh
geometry-only direction freeze, and exact OBJ-serialized audits.

## Assets and matched geometry

The pair is a development pair only; both assets have appeared in prior
development work. Neither may be described as independent confirmation.

| Asset | Full source reference | ManyMesh arm | Exact-face controls | Source |
| --- | ---: | ---: | --- | --- |
| Thingi10K train item 84736 | 10,580 faces | MMLG v7, 5,290 faces, 29 selected nodes | meshoptimizer, 5,290 faces | CC-BY receipt and hashes in `CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.md` and the frozen multi-cut preflight |
| Poly Haven `crystalline_iceplant` | 13,094 faces | existing ManyMesh cut, 6,546 faces | meshoptimizer and boundary-preserving QEM, each 6,546 faces | CC0 cohort record in `polyhaven_quality_cohort_20261124.json` |

The precise base files are the 5,290-face assets captured by
`run_fsr1_multicut_secant_optimizer.py` and the three exports under
`out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/`. The
reference is the separate full-source OBJ for each asset, never the DAG full
cut. The geometry preflight receipt records hashes and actual counts. If any
expected file, face count, license receipt, or source/candidate coordinate
frame lineage check fails, stop without rendering. Verify coordinate-frame
lineage from the hash-pinned source, MMLG/export, and normalization preflight
receipts. Record simplified-mesh bounds as diagnostics, but do not require
their bounding boxes to equal the source bounds because simplification can
remove extreme vertices.

ManyMesh keeps its frozen locked mask: the 1,109 selected-cluster boundary
vertices for the Thingi10K cut and every one-face-edge boundary vertex for the
Poly Haven export. Controls lock their own one-face-edge boundary vertices.
All locks are exact in serialized coordinates. Faces and indices are fixed.

## Views, rendering, and split

Use the existing 12-view rings for each asset, pinned by their camera file
hashes in the geometry-only preflight receipt. Views 0 to 7 are the training
set for this feasibility stage. Do not use views 8 to 11 in this run. Some
were already inspected in earlier estimator and optimizer development, so they
are not pristine holdouts and this protocol does not report them as such. Train
against the separately captured full
source reference at 640x360 with 4x MSAA. Render each candidate at 320x180
with 4x MSAA and apply the same Filament FSR1 EASU/RCAS upscale to 640x360.
Use the pinned `mm_bench` binary and source hashes from
`filament_fsr1_build_provenance_20261128.json`. Vulkan llvmpipe results are CPU
software-renderer evidence, not GPU or mobile performance evidence.

Before candidate losses are examined, require CPU FSR1 versus captured
Filament-output base parity for every arm: mean RGB RMSE <= 0.015, maximum
per-view RGB RMSE <= 0.030, and mean Pearson RGB correlation >= 0.990. Stop on
any failure.

## Geometry-only probe freeze

The geometry-only script seeds a 256-field Rademacher pool separately for each
arm, graph-smooths it with `(I + 4L)^-1`, and zeros the frozen lock mask. The
seeds, in table order, are `20261210` for the Thingi10K ManyMesh arm,
`20261211` for its meshoptimizer control, `20261212` for the Poly Haven
ManyMesh arm, `20261213` for Poly Haven meshoptimizer, and `20261214` for Poly
Haven QEM. Select the first 32 eligible directions per arm using geometry
only. Normalize the pool by its common maximum per-vertex norm. For each
direction, find the largest symmetric epsilon no greater than 0.001 source
radii for which both serialized signs preserve every face index, every locked
coordinate, and an oriented face-normal ratio >= 0.20. Require epsilon >=
0.0001 source radii. Store the selected vectors, signed serialized OBJs,
epsilon, normal ratios, seeds, and hashes. If any arm has fewer than 32
eligible pairs, stop before any candidate render.

## Estimator and optimizer feasibility gates

Capture plus/minus low-resolution inputs and actual Filament FSR1 outputs for
each signed geometry on training views 0 to 7. Estimate the actual output-loss
directional derivative using the CPU FSR1 gradient evaluated at the midpoint
of the paired captured inputs and projected onto their centered input secant.
Compare with actual Filament output finite differences against the full-source
reference. Each of the five arms must independently
pass Spearman rho >= 0.50, 2,000-resample direction-bootstrap 95% lower bound
> 0, and sign agreement >= 70%. Bootstrap directions, not correlated views;
use NumPy seed `20261215`. Do not calculate new statistics on views 8 to 11.
If any arm fails, stop before constructing an optimizer step.

For every passing arm, form the same secant-sketch descent proposal from its
own 32 predicted derivatives and graph-smoothed directions. Cap a proposed
step at 0.002 source radii per vertex and 0.012 source radii cumulative from
the base. Try fixed training-loss line-search multipliers `1, 1/2, 1/4, 1/8`
in order, using only CPU FSR1 loss on views 0 to 7 to select the first strictly
decreasing geometry-safe update. Preserve exact locks, fixed faces, topology,
boundary constraints, and the 0.20 oriented-normal floor. All five arms must
accept one legal update. This all-arm gate tests whether a fair comparative
optimizer run is feasible; it is not a quality gate.

## Scope and next gate

This run stops after the all-arm training-feasibility result. It does not
produce or inspect candidate outputs for views 8 to 11, make an image-quality
comparison, or authorize confirmation-set scoring. If all five arms accept a
legal update, the next action is to freeze a new quality protocol using fresh
camera directions not used by the prior development studies, then compare
updated ManyMesh against every eligible equally fitted control using PSNR,
SSIM, LDR-FLIP, silhouette XOR, sampled surface distance and normal agreement.
If any arm fails, close this FSR1 optimizer-feasibility configuration before
quality scoring. Because both meshes are reused development assets, even a
future pass on new camera directions would not be independent asset
confirmation or an asset-population confidence interval.

## Prior-art boundary and reproduction

Differentiable image-driven simplification and deployed-mesh optimization are
established; DiffSimp is the closest current prior art in the repository's
[screen](../../docs/manymesh/siggraph-prior-art-screen-20261123.md). This
experiment tests only whether the FSR1 objective and locked ManyMesh cut can
beat equally fitted single-cut controls under the specified setup. It makes no
novelty claim and does not establish mobile benefit.

The geometry-only eligibility runner is
[`preflight_fsr1_two_asset_optimizer_feasibility.py`](preflight_fsr1_two_asset_optimizer_feasibility.py).
It writes its non-overwriting receipt and serialized direction bundle under
`out/fsr1-two-asset-optimizer-feasibility-20261128/`. It must finish and bind
its input hashes to this protocol before any capture runner is written or
executed.

## Geometry-only preflight amendment

The initial local invocations stopped before candidate scoring or image-loss
inspection. One used an incorrect source-reference path; later checks also
incorrectly treated equality of source and cut bounding boxes as proof of a
shared coordinate frame. A simplified mesh can legitimately omit extreme
source vertices, so bounding-box differences are retained as diagnostics
only. The final preflight instead verifies the hash-pinned generation and
normalization lineage in the existing MMLG and Poly Haven preflight receipts.
No candidate image or quality metric was opened in the failed attempts.

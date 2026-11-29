# Cross-asset FSR1 geometry-direction estimator check

Status: **frozen prerequisite check; no candidate image has been rendered for
this experiment.** This tests whether the midpoint FSR1 directional estimator
used on Thingi10K asset 84736 remains predictive on a second geometry before
reopening any geometry-optimization study. It is estimator validation, not a
method or quality claim.

## Asset and scope

- Development asset: Poly Haven `crystalline_iceplant`, CC0 under the pinned
  Poly Haven cohort record. It was used in the earlier 21-model baseline/FSR
  development work, so this is a second geometry for the FSR optimizer, not an
  independent asset confirmation.
- Source: the frozen `geometry.obj` from the 21-model Poly Haven cohort.
- Candidate: the existing ManyMesh `manymesh.obj` at the exact frozen 6,546-face
  cut; reference is the separately exported 13,094-face full source.
- The slug is absent from the reserved 30-model confirmation pool. This test
  does not access that pool's image-quality data.
- Use the existing 12-view, 3.3-radius camera ring. Train derivative gate uses
  views 0-7. Views 8-11 are reported separately as view-held-out diagnostics;
  they do not authorize asset-level quality claims.
- Camera poses are pinned to
  `out/filament-fsr1-quality-640x360-20261128/crystalline_iceplant/distance_3.3r/reference_msaa4/cameras.txt`;
  SHA-256 `bd4a77ea2ffe71537b3326a63a6c17fe833c78db4b3e8e5343b9298106b3feea`;
  the corresponding candidate camera file must match row-for-row and has the
  same hash.

## Geometry and probe rules

- Before any new capture, verify source and export hashes, face counts, the
  common normalized coordinate frame, unique triangle indices, finite
  coordinates, and manifold/boundary eligibility. Preserve the exact OBJ face
  list and lock all vertices incident to one-face boundary edges. This is a
  single-cut fixed-topology test; it does not claim shared-DAG boundary
  consistency.
- Seed a pool of 64 Rademacher directions over movable vertices. Select the
  first 32 directions whose plus/minus variants remain valid after OBJ
  serialization, stay within 0.001 source radii of the base, and retain an
  oriented face-normal ratio of at least 0.20. Use NumPy seed `20261129`; each
  free vertex's three signed components are normalized to unit length, and
  locked components are exactly zero. Select the largest symmetric epsilon
  that passes both signs, capped at `0.001 * source_radius`, with a minimum
  eligible epsilon of `0.0001 * source_radius`. Direction selection uses
  geometry only. If fewer than 32 qualify, stop before rendering.
- Freeze the seed, camera rows, and direction set before opening any candidate
  image. Capture the full source with 4x MSAA as target and the candidate and
  signed perturbations through Filament 4x MSAA at half resolution followed by
  FSR1 EASU/RCAS. Use the same renderer binary and cameras for all arms.
- Predict each actual output-loss directional derivative by evaluating the CPU
  FSR1 gradient at the midpoint of the paired captured inputs and projecting
  onto their centered input secant. Compare with centered finite differences
  from the actual Filament outputs against the full-source reference.
- For each direction, average predicted and actual derivatives over views 0-7
  before computing the primary Spearman rho and sign agreement across the 32
  directions. Bootstrap directions (2,000 resamples, NumPy seed `20261130`),
  not individual correlated frames, for the 95% lower bound. Compute the same
  statistics separately over views 8-11 and each view as diagnostics.

## Decision rule

On the eight training views, require Spearman rho >= 0.50, the 2,000-resample
direction-bootstrap 95% lower bound > 0, and sign agreement >= 70%. Report the
same metrics separately for views 8-11, every direction, and each view. The
bootstrap resamples directions, not correlated frames. Any failed training
gate closes this estimator transfer configuration before optimization.

A pass permits only a separately frozen two-asset optimizer feasibility
screen. That screen must compare the locked-boundary ManyMesh cut against an
equally fitted exact-face single-cut control and its forward-only initializer,
using identical training views and update/probe budgets. The existing held-out
views are development evidence, not an independent confirmation. Do not use
the reserved Poly Haven pool unless that development gate later passes.

## Prior-art limit

Image-space mesh optimization and differentiable simplification are established
by DiffSimp (arXiv:2611.31018v1), among other work. This check makes no novelty
claim; it only tests whether the measured directional estimator transfers to a
different asset before more optimization cost is spent.

## Reproduction

The geometry-only eligibility script is
[`preflight_fsr1_cross_asset_adjoint.py`](preflight_fsr1_cross_asset_adjoint.py).
The serialized direction selector is
[`freeze_fsr1_cross_asset_directions.py`](freeze_fsr1_cross_asset_directions.py).
Both write non-overwriting receipts under
`out/fsr1-cross-asset-adjoint-20261128/`. The capture runner and its
source/binary hashes will be recorded in a separate execution receipt before
candidate scoring.

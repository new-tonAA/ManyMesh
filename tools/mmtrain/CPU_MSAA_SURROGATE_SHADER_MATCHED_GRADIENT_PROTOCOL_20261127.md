# Shader-matched CPU derivative fidelity protocol

Status: **frozen before the 32-direction score**. This development experiment
tests whether a CPU `direct_projective` derivative for the exact flat-face
shader predicts Iris Xe D3D12 4x-MSAA finite differences on the frozen
2,286-face meshoptimizer control from Thingi10K 84736.

## Gate

All 32 fresh directions must pass geometry eligibility and the CPU
`direct_projective` primal image must first pass static parity against D3D12 on
all six views (Pearson >= 0.99 and linear grayscale RMSE <= 0.02). Then require
Spearman rank correlation >= 0.50, derivative sign agreement >= 70%, and a
2,000-resample 95% bootstrap lower bound for Spearman rho above zero. Any
eligibility or primal parity failure stops before directional scoring. A
gradient-gate pass authorizes only a separately frozen optimizer study on
development data; it is not a geometry-quality result or contribution.

## Frozen inputs and perturbations

- Source OBJ SHA-256:
  `b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c`.
- Geometry archive SHA-256:
  `3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe`.
- Use the 10,580-face source reference and the exact 2,286-face fitted
  meshoptimizer cut; do not refit or change topology.
- Use camera rows `0, 4, 8, 12, 16, 20` from the pinned prior receipt.
- Generate 32 Rademacher vertex directions with NumPy RNG seed `20261129`,
  normalize each by its maximum per-vertex Euclidean length, and save/hash the
  float32 array before rendering. Do not replace directions.
- Geometry-only preflight finds the largest symmetric epsilon <= `0.001` with
  40 bisection steps while preserving signed face-normal ratio >= `0.20` in
  both directions. Require every epsilon >= `1e-4`; otherwise stop without
  rendering or quality scoring.

## Matched rendering and derivatives

Use the exact per-face value `0.20 + 0.75 * max(dot(n, (0.36, 0.80, 0.48)), 0)`.
Store it as standard PLY `red/green/blue` vertex attributes duplicated at each
triangle corner. For autodiff, derive triangle-soup positions and per-face
colors from the shared original vertex parameter using Dr.Jit gathers. Render
with Mitsuba `llvm_ad_rgb`, `direct_projective` (`sppp=1`, `sppc=1`, `sppi=0`),
one 1-spp render at each of the four measured D3D12 sample offsets, and the
same linear source-reference images as the parity diagnostic. Use render seed
`20261128 + 4 * view_index + sample_index` for CPU primal and gradient terms.
Average MSE equally over four samples and six views.

D3D12 uses the actual Iris Xe 4x-MSAA renderer and the same source reference,
geometry, directions, and preflighted epsilon for centered differences. Score
with the pinned [directional scorer](score_cpu_msaa_surrogate_fidelity.py).
The static primal-parity check is a prerequisite because a derivative from a
different image operator is ineligible.

This is one reused training asset and six correlated views. Direction-level
bootstrap does not estimate asset uncertainty. It measures no quality gain,
generalization, runtime advantage, mobile behavior, or SIGGRAPH novelty.

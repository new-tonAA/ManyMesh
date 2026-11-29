# Shader-matched fixed-topology optimizer feasibility protocol

Status: **frozen before optimizer execution**. This one-asset development
experiment asks whether fixed-topology vertex fitting through the corrected
CPU `direct_projective` operator improves the exact-face 2,286-face
meshoptimizer starting mesh when checked by local Iris Xe D3D12 4x MSAA.
It is a feasibility test, not a paper result or a test of the ManyMesh DAG
hierarchy.

## Inputs and split

- Original Thingi10K 84736 source: 10,580 faces, SHA-256
  `b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c`.
- Geometry archive: `out/cluster-dag-multicut-fit-20261127/result.geometry.npz`,
  SHA-256 `3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe`.
- Starting candidate: the exact 2,286-face fitted meshoptimizer control,
  `cut_02286_baseline_fit`, with its pinned face indices. The original full
  source mesh is the reference. Do not change the face list or vertex order.
- Cameras use rows `0, 4, 8, 12, 16, 20` from the pinned prior fit receipt.
  Rows 0, 4, 8, and 12 are training views; rows 16 and 20 are held-out
  development views and are not used for gradients or line search.
- Use the four measured Iris Xe MSAA sample positions from
  `CPU_MSAA_SURROGATE_SAMPLE_POSITIONS_20261127.json`. CPU references come from
  the hash-verified `cpu_source` archive in
  `CPU_MSAA_SURROGATE_PARITY_CPU_SHADER_MATCHED_20261127.npz`; D3D12
  references come from the corresponding `gpu_source` archive.

## Optimizer and constraints

Optimize mean linear RGB MSE on only the four training views, with four fixed
sample-offset renders per view and the exact flat-face value
`0.20 + 0.75 * max(dot(face_normal, (0.36, 0.80, 0.48)), 0)`. Use Mitsuba
`llvm_ad_rgb` and `direct_projective` (`sppp=1`, `sppc=1`, `sppi=0`) to compute
the full-batch gradient. Start from zero displacement. Run at most eight
steepest-descent updates. Normalize each proposed update to a maximum
per-vertex step of `0.0001` world units and backtrack by halves up to eight
trials; accept only a strict decrease in the frozen training objective.

At every trial, preserve the original 2,286 faces, lock all vertices on open
boundary edges, keep every vertex within `0.0005` of its starting position,
and require every face's signed-normal ratio relative to the starting mesh to
be at least `0.20`. Any non-finite value, topology change, failed boundary
lock, displacement violation, degenerate face, or normal-floor violation
invalidates that candidate. Record rejected trials; do not tune thresholds or
retry with a different view split after seeing results.

## Hardware score and decision

On the Intel Iris Xe D3D12 backend, render the untouched initializer and the
final candidate with the existing 4x-MSAA renderer. Compare both to the same
full-source 2x-downsampled reference on all six views. Report linear grayscale
MSE, PSNR, and silhouette XOR for each view; report training and held-out
subsets separately. This flat grayscale screen does not provide FLIP, SSIM,
LPIPS, full-color appearance, runtime benefit, or human-preference evidence.

The feasibility gate passes only if at least one optimizer step is accepted,
all structural constraints pass, mean held-out D3D12 MSE improves by at least
1% versus the unchanged meshoptimizer initializer, and neither held-out view
regresses by more than 1%. Otherwise close this exact configuration. A pass
authorizes only a new, separately frozen multi-asset and DAG-boundary study;
it does not establish a quality win against QEM or a SIGGRAPH contribution.

This split has one asset and two correlated held-out views. The starting mesh
is already a meshoptimizer control; no equal-face QEM arm is available in this
artifact. No asset-generalization or asset-level uncertainty claim is
permitted. Mobile performance and user preference are not measured.

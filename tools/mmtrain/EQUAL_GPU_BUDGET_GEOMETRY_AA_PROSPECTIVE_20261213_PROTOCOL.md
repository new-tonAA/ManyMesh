# Prospective equal-GPU-budget geometry and AA screen

Date: 2026-12-13. This is a development feasibility screen on one desktop GPU.
It is not a mobile result, a new simplification algorithm, or a SIGGRAPH claim.

## Question

Can the preserved cluster-LOD geometry, rendered with 4x MSAA, deliver better
image quality than full-source reconstruction/AA modes at approximately equal
GPU pass time on the current Iris Xe workstation? A positive result would
justify designing one geometry/AA budget-allocation method; it would not itself
establish that method.

## Frozen inputs and eligibility

- Asset source: the 13 Khronos glTF Sample Assets already recorded in
  `out/mixed-scene/baseline-720p.json`; model files are CC0-1.0 and pinned by
  the receipt. The OBJ and cluster-index files are reused development inputs.
- The geometry preparation audit is
  `out/equal-gpu-prospective-20261213/preflight.json`, SHA-256 recorded after
  generation. It selects assets using geometry-only checks before rendering:
  no increase in repeated-index, duplicate, degenerate, or nonmanifold
  topology counts for cluster2, and no increase in boundary-edge count.
- This is a weaker rule than preserving the exact boundary-edge set. The
  separate exact-face/topology/exact-boundary cohort is empty (0/13); no
  exact-boundary or crack-free guarantee will be claimed. Every scored image
  and topology row, including failures, remains in the result.
- Freeze the nine selected assets and their four stored layouts/views from the
  preflight and `bench_mixed_scenes.py`; do not drop assets or views after
  capture. The layouts reuse models and are not independent asset samples.

## Frozen capture

- Renderer: tracked `bench_equal_budget_reconstructed_inputs.py` and its
  recorded helper scripts; WGPU timestamp queries on Intel Iris Xe / D3D12.
- Output: 1280x720; quality reference: original reconstructed OBJ at 2x
  resolution with 4x MSAA, linearly resolved to output size.
- Capture every configured view in all four layouts, with default 24 measured
  frames per arm per batch and 3 batches. Keep arm rotation, warmups, retries,
  camera matrices, and renderer settings as implemented by the frozen runner.
- Within-arm timing spread is `(max(batch_p50) - min(batch_p50)) /
  median(batch_p50)` over the three batches of 24 frames.
- Candidate arm: `cluster2-msaa4`. Controls: all full-source arms, topology-
  eligible QEM and meshoptimizer at cluster2's budget, and the recorded
  cluster1/cluster2 arms. Do not tune cuts, thresholds, shaders, views, or
  simplifier settings after seeing captures.
- Score PSNR, SSIM, LDR-FLIP at 67 pixels/degree, and silhouette XOR against the
  same reference. Report every view and asset/layout aggregation. Retain GPU
  p50, p95, and all 72 frame timings per arm. These are offscreen GPU pass
  times, not complete application frame time.

## Pairing and decision rule

For each layout/view, match `cluster2-msaa4` against every full-source mode
whose GPU-p50 ratio is in `[1/1.05, 1.05]`. If multiple modes match, select the
best source-only mode by lowest FLIP, then highest PSNR, then highest SSIM; keep
all pair rows. If no source-only mode matches, mark that view unmatched and do
not infer a comparison.

A matched pair passes the image non-inferiority margins only when all hold:

- candidate-minus-control PSNR is at least -0.10 dB;
- candidate-minus-control SSIM is at least -0.001;
- candidate-minus-control LDR-FLIP is at most -0.0001 (a practical
  improvement, not merely non-inferiority);
- candidate-minus-control silhouette XOR is at most +0.0001.

Advance only if at least 75% of matched views pass, at least 3 of 4 layouts
pass their majority of matched views, and both arms have <=5% within-arm timing
spread in at least 3 layouts. The images are whole-layout renders, so per-asset
quality deltas and an asset-clustered bootstrap cannot be recovered from this
capture; report paired layout/view rows descriptively and do not treat them as
independent assets. If the gate
fails, close this cluster2/AA configuration. If it passes, the next step is a
single frozen construction that allocates cluster detail and AA jointly, then
compares it prospectively against meshoptimizer, QEM, and source-only AA on new
assets. This screen alone is not an algorithm contribution.

## Scope limits

The test uses reused development assets, a grayscale renderer, and Iris Xe
D3D12. It does not measure mobile hardware, complete frame time, energy,
textured/PBR appearance, temporal quality, LPIPS, or human preference. FSR1,
SGSR1, and TAAU results are separate and remain negative for their tested
desktop configurations. No reserved confirmation pool is scored here.

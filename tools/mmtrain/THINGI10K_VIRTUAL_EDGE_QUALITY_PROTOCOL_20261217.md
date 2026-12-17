# Thingi10K virtual-edge quality follow-up (2026-12-17)

## Question and decision

On licensed multi-component meshes where the pinned community Wild Mesh port
actually generates virtual edges and passes the source-boundary/topology gate,
does its simplification produce a material image-quality improvement over
stock meshoptimizer at the same exact face count, and what is the offscreen
GPU cost difference? This is a three-asset development screen of a published
baseline, not a ManyMesh algorithm or novelty test.

## Frozen assets and candidate outputs

Use only the eligible items from the frozen
`THINGI10K_VIRTUAL_EDGE_SCREEN_PROTOCOL_20261217.md` cohort, as determined by
its corrected raw receipt: Thingi10K file IDs 492896, 88566, and 102249
(Thingiverse Thing IDs 272234, 28976, and 35668). Their source
face counts are respectively 1,128, 5,344, and 18,080; target counts are 564,
2,672, and 9,040. The licenses recorded in the selection manifest are CC
BY-SA, CC BY-SA, and CC BY. Preserve the original Thingiverse attribution
URLs from that manifest in the report.

The Wild Mesh outputs are the outputs of the pinned, unmodified community port
at commit `3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9`, using its default
virtual-edge, welding, and geometry-only policies. The comparator is stock
meshoptimizer `meshopt_simplify` with `LockBorder`, run on the same welded
source positions. The full welded source is the image reference. Do not tune
the port, controls, views, normalization, or face budgets after rendering.

## Rendering and measurements

- Weld source STL triangle soup with the frozen 1e-9 coordinate tolerance and
  apply one common translation/uniform scale per asset to all three meshes.
  Recompute area-weighted vertex normals independently per mesh.
- Render each asset from 12 deterministic Fibonacci-sphere camera directions,
  radius 2.8, at 256x256 using the pinned Iris Xe / D3D12 offscreen WGPU
  harness and 4x MSAA. Use flat grayscale normals, the same clear color and
  projection for every method, 16 warmup/timed frames per batch, and 3 timing
  batches. No temporal reconstruction, texture, shadows, or post-upscaler is
  included in this diagnostic.
- Primary image metrics against the full-source reference: PSNR, SSIM,
  grayscale LDR-FLIP, and silhouette XOR. Aggregate views within an asset;
  show every asset and view. With only three development assets, do not make a
  population-level confidence claim.
- Report p50/p95 GPU timestamp duration separately from submit-and-wait time.
  This is a single offscreen draw, not full-frame time, CPU cost, power, or
  mobile evidence. Also report source/output faces, generated virtual edges,
  exact-budget status, topology audit, and exact source-boundary status.
- A pair enters the quality comparison only if both simplified outputs have
  exactly the frozen face count and pass the same degeneracy, duplicate,
  manifold, orientation, and source-boundary checks. Do not substitute a
  nearby face count or relax the boundary rule.

## Advancement rule

This screen only determines whether a wider, separately frozen Wild Mesh
baseline study is worthwhile. Continue only if Wild Mesh has lower mean
LDR-FLIP than meshoptimizer on at least two of the three assets, with no asset
exceeding the following regression margins: -0.5 dB PSNR, -0.002 SSIM, or
+0.001 silhouette-XOR fraction. Any GPU-time difference is descriptive at
these equal face counts and cannot establish an interactive performance win.
Regardless of outcome, the result cannot establish novelty or a ManyMesh
quality-cost contribution.

## Current evidence before scoring

The corrected virtual-edge eligibility rerun found 3/12 eligible outputs.
The result runner now requires `generatedVirtualEdges > 0`, exact target faces,
and the topology/boundary audit. The quality pool and thresholds above were
fixed before generating any rendered images.

# Matched external control, 2026-12-21

Use the already exposed [eight diagonal views](REFINEMENT_VIEW_TRANSFER_PROTOCOL_20261221.md)
and the frozen fine additive cut only. Compare to whole-mesh meshoptimizer
v1.3 commit 9e1f07b159d3cb777f1c67ed31fc11fd117986f4 with LockBorder,
position only, exactly 7,872 faces, error limit 1e6 via the existing
[Node helper](meshopt_v13_position_batch.mjs). Pin module SHA-256
87b13e0a2765973fce986ea5484ef2e31988615042ce4b825480dbb43ccf55ab
and helper 270464264f1760edcbaa74d346900e9ed115a534f205077af50cb177eb43968f.
Use the first-face-use geometry-only OBJ for both, float32 positions for
the simplifier and original positions for replay of its indices. Retain
the prior bounds, orthographic projections, faceted headlight grayscale
and sample locations. Require identical faces, no duplicates, degeneracy,
nonmanifold or orientation errors and exact original directed boundaries
before scoring. An ineligible pair has no ranking.

Report pooled SSE of the 4-sample sums and derived PSNR, per-view SSIM
(skimage defaults, data range 255) and achromatic LDR-FLIP at 67 ppd
on resolved gray values interpreted as display sRGB, plus sample
silhouette XOR. Report sampled symmetric surface distances and normal
agreement with 20,000 samples per direction, seed 20261221. Advance only
with at least 5% lower pooled SSE, six strictly lower views and no
regression in mean SSIM, mean FLIP, silhouette XOR, sampled mean distance
and normal consistency. No parameter search, hardware or independent
confirmation. This control does not substitute for stock cluster LOD or
CornerSimplifier.

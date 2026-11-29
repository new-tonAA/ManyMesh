# Independent-cut image-fit upper-bound diagnostic

Frozen 2026-11-27 before any capture or fitting. This is a diagnostic of
hierarchy constraints, not a candidate contribution or a legal shared-DAG
implementation.

## Question and decision

Does fitting each legal DAG cut independently recover held-out image quality
that the shared-position three-cut fit missed, when each cut is compared with
an equally fitted exact-face meshoptimizer/QEM control? This tests whether
cross-level parameter sharing is a material quality constraint. The diagnostic
uses per-cut position arrays, so it can violate cross-level position identity;
such a result cannot pass the production-hierarchy gate unless shared-vertex
consistency and mixed-cut boundaries also pass.

Use the same per-budget quality gate as the previous full-resolution study.
Require at least two of three budgets to pass before considering a separate
hierarchy representation study. If no budget passes, close this position-fit
family on the current DAG. Even if image quality passes, independent positions
are an oracle diagnostic only; the maximum mismatch on MMLG IDs shared between
cuts will be reported, and any nonzero mismatch blocks a claim of a valid
shared DAG.

## Related work and scope

Image-driven LOD fitting already has direct prior art in Hasselgren et al.,
[*Appearance-Driven Automatic 3D Model Simplification*](https://diglib.eg.org/handle/10.2312/sr20211293)
(EGSR 2021), and [LTM](https://openaccess.thecvf.com/content/CVPR2024/html/Choi_LTM_Lightweight_Textured_Mesh_Extraction_and_Refinement_of_Large_Unbounded_Scenes_for_Efficient_Storage_and_Real-time_Rendering_CVPR_2024_paper.html),
which combines simplification with image-supervised mesh refinement (CVPR
2024). Progressive cluster boundaries and crack-free refinement are also
established by [Quick-VDR](https://diglib.eg.org/server/api/core/bitstreams/c7622379-a7d8-4af9-ae6e-977df7a26ea3/content);
the official record for [HLOD ASAP](https://doi.org/10.1111/cgf.70380) describes
progressive boundary meshes. This run makes no novelty claim. It asks only
whether the specific shared-position constraint explains the observed
one-asset result.

## Frozen inputs, views, and arms

- Source: Thingi10K asset 84736, the original 10,580-face OBJ,
  SHA-256 `b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c`.
- Legal DAG geometry archive SHA-256
  `3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe`;
  originating receipt SHA-256
  `95ab6f518c57e1e7a34aa9c72ba0c16f763b0bb9716b2df6c59446ebecd8e200`.
- Fresh manifest
  `CPU_MSAA_SURROGATE_DAG_INDEPENDENT_VIEW_MANIFEST_20261127.json`, SHA-256
  `ef6d8cec4ed73372c5f105680fe3a251a29c25c6c10e0fd6bbdd3fb49b3636dd`.
  It contains 12 Fibonacci-sphere directions at azimuth phase
  `2.718281828459045` and scales 1.0 / 0.55. Training direction groups are
  `(0,2,3,5,6,8,9,11)`; held-out groups are `(1,4,7,10)`, held together at both
  scales. Fit on 16 views and score eight reserved views once.
- At each exact face budget (2,286, 5,290, 7,934), fit one independent ManyMesh
  cut and one exact-face control: meshoptimizer for the first two budgets, QEM
  for 7,934. Do not share fitted parameter arrays across DAG cuts. Lock each
  cut's frozen `local_locked` cluster-boundary vertices. Fit each control with
  its frozen control-boundary mask.
- Use the same shader-matched `direct_projective` grayscale emission, four
  measured D3D12 sample offsets, 640×640 source target, 16 training views,
  eight-step optimizer, 0.002 maximum step, 0.012 displacement bound, and
  signed-normal floor 0.20 as the prior full-resolution screen.
- Target each view with the original source rendered at 1280×1280 D3D12 4×
  MSAA and resolved by 2×2 linear box averaging to 640×640. Candidate quality
  is captured at 640×640 D3D12 4× MSAA on the local Iris Xe.

## Eligibility and metrics

- Before fitting, all six raw candidate geometries must pass CPU/D3D12 primal
  parity on all 24 views: Pearson correlation ≥0.99 and linear grayscale RMSE
  ≤0.02 for every pair. Otherwise stop before optimization.
- All fits must preserve exact face count, frozen per-cut boundaries, maximum
  displacement ≤0.012, and every signed-normal ratio ≥0.20. Ineligible arms
  remain in the receipt and cannot count as a quality pass.
- Report every held-out view's sRGB PSNR, Gaussian SSIM, LDR-FLIP at 67 ppd,
  and binary coverage XOR; also report sampled surface distance, normal
  consistency, exact face count, float32-position/uint32-index bytes,
  independent-fit sidecar bytes, CPU fit time, and peak RSS.
- For every MMLG ID present in multiple cuts, compare the fitted position in
  each cut. Report the number of shared IDs, maximum pairwise position
  divergence, and RMS divergence. This is a hierarchy-consistency diagnostic;
  independent per-cut fits are not runtime-eligible when the shared positions
  disagree.
- A budget passes the image gate only if independent-cut fit minus equally
  fitted control has pooled PSNR ≥+0.10 dB, mean LDR-FLIP ≤−0.0001, mean SSIM
  ≥−0.001, and each held-out direction-group PSNR delta ≥−0.10 dB. The quality
  screen advances only if at least two budgets pass. A quality pass alone does
  not advance the independent cuts to implementation or confirmation.

## Limits and stop rules

One reused development asset and four correlated held-out direction groups
cannot support asset-level confidence intervals. The per-cut fit does not
measure mixed-cut rendering, transitions, runtime selection, mobile hardware,
or user preference. Do not claim that an independently fitted set is a legal
ManyMesh hierarchy unless cross-level shared-vertex identity and mixed-cut
boundary checks are separately proven. Do not retune on held-out views. A
failed parity gate is renderer ineligibility, not a quality loss; a failed
quality gate closes this frozen per-cut fit diagnostic.

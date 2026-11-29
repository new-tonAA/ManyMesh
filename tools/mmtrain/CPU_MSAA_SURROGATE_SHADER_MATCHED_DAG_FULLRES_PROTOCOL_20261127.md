# Full-resolution shader-matched shared-DAG fit diagnostic

Frozen 2026-11-27 before capturing or scoring the new views. This is a
single-asset falsification diagnostic, not a contribution claim.

## Question and decision

Does training the shared legal DAG position field at the final 640×640
four-sample objective remove the held-out regression seen when all four fit
arms were trained against 96×96 downsampled references? The DAG must improve
on equally fitted exact-face meshoptimizer/QEM controls on the new held-out
directions. If fewer than two of the three face budgets pass the unchanged
quality gate, close the tested image-fit route at native evaluation scale.

This changes only the training render size and corresponding source target
scale relative to the previous fit; camera directions are freshly generated.
The geometry, three budgets, optimizer, step limit, displacement limit,
normal floor, sample pattern, and decision thresholds stay fixed. A passing
result only authorizes a multi-asset development study.

## Frozen inputs and views

- Source: Thingi10K asset 84736, 10,580 faces,
  SHA-256 `b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c`.
- Legal shared DAG geometry archive SHA-256
  `3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe`;
  prior DAG receipt SHA-256
  `95ab6f518c57e1e7a34aa9c72ba0c16f763b0bb9716b2df6c59446ebecd8e200`.
- Fresh fixed manifest:
  `CPU_MSAA_SURROGATE_DAG_FULLRES_VIEW_MANIFEST_20261127.json`, SHA-256
  `9a06ac5335ea8825aeef173a9adecfa6deed2e379a569f3e191ac51b0cfa1fa8`.
  It uses 12 Fibonacci-sphere directions with azimuth phase
  `1.618033988749895`, at screen scales 1.0 and 0.55. Whole directions
  `(0,1,3,4,6,7,9,10)` are training; `(2,5,8,11)` are held out at both scales.
  Fit on the 16 training views; score the eight held-out views once.
- Sample locations are the measured local D3D12 4× MSAA pattern pinned by the
  runner. Training and evaluation use the same four offsets.

## Arms and optimization

At each legal face count (2,286 and 5,290 faces with meshoptimizer controls;
7,934 faces with a QEM control), fit:

1. One shared ManyMesh DAG position vector used by all three cuts.
2. An independent exact-face control position vector for that cut.

Both arms use the exact shader-matched `direct_projective` flat-face primary
emission and the same CPU optimizer implementation: at most 8 full-batch
iterations, maximum preconditioned step 0.002, maximum displacement 0.012,
locked cluster/control boundaries, and minimum signed-normal ratio 0.20.
Only training size differs from the closed 96×96 configuration. The target is
the corresponding 640×640 source image made by averaging each 2×2 block of the
1280×1280 D3D12 4× MSAA source capture. No interpolation resize is used for
this fit.

## Capture, metrics, and gates

- Before fitting, compare the CPU primal renderer with local Iris Xe D3D12
  4× MSAA on all six raw candidate geometries and all 24 views. Parity must
  have Pearson correlation ≥0.99 and linear grayscale RMSE ≤0.02 for every
  pair. A parity failure stops the optimizer and leaves the hypothesis
  unscored.
- Capture all 24 views on the local Intel Iris Xe using D3D12. The reference
  is the original 10,580-face source rendered at 1280×1280 with 4× MSAA and
  averaged over 2×2 pixels; candidates render at 640×640 with 4× MSAA.
- Report raw per-view sRGB PSNR, Gaussian SSIM, LDR-FLIP at 67 pixels per
  visual degree, and binary coverage XOR. Also report sampled surface distance,
  normal deviation, exact face count, boundary invariance, maximum displacement,
  and signed-normal checks against the original source geometry.
- A face budget passes only if the fitted DAG minus its equally fitted control
  has pooled PSNR ≥ +0.10 dB, mean LDR-FLIP ≤ −0.0001, mean SSIM ≥ −0.001,
  and every held-out direction-group PSNR delta ≥ −0.10 dB. All structural
  constraints must pass. The overall gate requires at least 2/3 budgets.
- Keep every face budget visible. No asset-level confidence interval can be
  estimated from one reused asset; the four held-out directions are correlated
  samples, not four independent models. No phone, frame-time, user-preference,
  or SIGGRAPH novelty conclusion follows from this experiment.

## Stop and interpretation rules

Do not retune against held-out views. Do not substitute a DAG cut for the
original source reference. A failed parity gate is a renderer-eligibility
failure, not a quality loss. A failed structural gate makes that arm ineligible
and fails the overall gate. If the quality gate fails, close this native-scale
single-asset fit configuration; any subsequent work needs a separately frozen
mechanism or independently justified study, not a post-hoc optimizer change.

The previous 96×96 screen remains closed on its own data and is not overwritten.
This diagnostic can determine whether its training/evaluation scale mismatch
is worth pursuing, but a positive result would not establish why the earlier
arms regressed.

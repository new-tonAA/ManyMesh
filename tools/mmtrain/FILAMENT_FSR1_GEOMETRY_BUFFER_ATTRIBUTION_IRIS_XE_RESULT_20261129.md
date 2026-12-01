# FSR1 geometry-buffer attribution on Iris Xe

Status: **under full-resolution MSAA the final luminance residual tracks shading-
normal mismatch far more than view-depth mismatch; under half-resolution MSAA plus
FSR1 both per-pixel correlations collapse to near zero.** This is a post-hoc
diagnostic on the reused 21-model development cohort, not a method, optimizer, or
novelty result.

## Question and frozen design

The prior attribution put more than 99% of the measured FSR1 squared-luminance
error on shared-foreground pixels but did not separate position/depth error from
normal/shading error. This diagnostic pairs the original color residuals with
same-camera diagnostic buffers that encode radial view depth and the octahedral
shading normal, then compares each signal's per-pixel Spearman correlation with
the squared linear Rec.709 luminance residual inside common coverage.

The design, inputs, four geometry arms, two operators, material, threshold, and
bootstrap were frozen in the [protocol](FILAMENT_FSR1_GEOMETRY_BUFFER_DIAGNOSTIC_PROTOCOL_20261129.md).
It reuses all 21 assets, 16 source-family groups, 24 view-distance pairs per
asset, exact-face ManyMesh/QEM/meshoptimizer candidates, and the full-source
640x360 4x-MSAA reference from the completed Iris Xe score receipt. Operators
are full-resolution 4x MSAA and 320x180 4x MSAA plus Filament FSR1 EASU+RCAS to
640x360.

The 336 diagnostic renderer runs produced all 4,032 expected PNGs on the
`D3D12 (Intel(R) Iris(R) Xe Graphics)` device. The capture receipt re-pins the
frozen benchmark executable, source, pinned `matc`, and compiled
`depth_shading_normal.filamat` hashes; every geometry, camera, and diagnostic-image
hash re-verified. The analysis re-hashed all 3,528 original color images and
rejected any device, camera, geometry, material, or ordering mismatch. No view
fell below the 100-shared-pixel floor.

The protocol's constant-0.5 calibration gate was re-derived from the frozen smoke
captures of the same pinned build: both operators place well over 20 interior
pixels at 188 +/- 2 in every calibration view (full-resolution minimum 218,
half-resolution plus FSR1 minimum 27). See the
[calibration record](filament_fsr1_geometry_buffer_calibration_20261129.json).

## Results

Equal-source-group mean per-view Spearman correlation with the squared
luminance residual, 95% percentile intervals over 16 source groups (20,000
bootstrap resamples, seed 20261129):

| Geometry | Operator | rho vs depth error | rho vs shading-normal error | depth minus normal |
|---|---|---:|---:|---:|
| ManyMesh | Full-resolution 4x MSAA | 0.234 [0.200, 0.273] | 0.725 [0.669, 0.759] | -0.491 [-0.541, -0.431] |
| ManyMesh | Half-resolution 4x MSAA + FSR1 | -0.104 [-0.169, -0.028] | -0.081 [-0.159, 0.011] | -0.023 [-0.054, 0.005] |
| QEM | Full-resolution 4x MSAA | 0.091 [0.055, 0.131] | 0.565 [0.516, 0.609] | -0.474 [-0.504, -0.431] |
| QEM | Half-resolution 4x MSAA + FSR1 | -0.064 [-0.119, 0.002] | -0.013 [-0.070, 0.061] | -0.052 [-0.082, -0.022] |
| meshoptimizer | Full-resolution 4x MSAA | 0.146 [0.101, 0.195] | 0.613 [0.564, 0.653] | -0.467 [-0.517, -0.412] |
| meshoptimizer | Half-resolution 4x MSAA + FSR1 | -0.074 [-0.130, -0.008] | -0.026 [-0.090, 0.049] | -0.048 [-0.077, -0.021] |

Under full-resolution 4x MSAA the ordering is unambiguous: the shading-normal
correlation exceeds the depth correlation in **21 of 21 assets** for all three
geometries, and the depth-minus-normal interval excludes zero for every arm.
Under half-resolution plus FSR1, both correlations move to roughly zero or
slightly negative. The ManyMesh normal interval includes zero, and the asset-level
normal-over-depth ordering survives in only 12 of 21 assets (QEM 17/21,
meshoptimizer 15/21).

Mean absolute depth error and mean normal angle grow under FSR1 even though the
correlations vanish:

| Geometry | Full-res depth err / normal angle | FSR1 depth err / normal angle |
|---|---|---:|
| ManyMesh | 0.0497 / 5.92 deg | 0.1020 / 7.94 deg |
| QEM | 0.0330 / 4.80 deg | 0.0724 / 6.33 deg |
| meshoptimizer | 0.0240 / 3.34 deg | 0.0598 / 4.95 deg |

## Interpretation and limits

For this renderer, threshold, flat-material diagnostic, and cohort, the native
residual on shared surfaces is dominated by shading-normal disagreement rather
than per-pixel radial-depth disagreement. This refines the earlier
shared-foreground finding: the localization is toward orientation error, not
toward depth offset.

The second result is that the FSR1 EASU+RCAS operator decouples that relationship.
Per-pixel geometry error grows, yet neither the depth nor the normal signal
predicts where the final luminance error lands; the correlations fall to near
zero and several arms turn slightly negative. This is consistent with the earlier
contour and region attributions and offers a mechanistic reading of the failed
FSR-aware per-pixel optimizers: under the final operator, per-pixel geometry
deviation is a weak and possibly anti-aligned predictor of final image error, so a
per-pixel differentiable or adjoint objective is poorly matched to the quantity
being scored.

These are descriptive correlations, not causal attribution. The diagnostic
material is unlit and encodes geometry only; the color residual comes from the
original lit captures, and the two are paired only by camera and coverage mask.
The result is fixed-view, reused-asset, CPU-unlit-buffer evidence; it is not FLIP,
LPIPS, temporal quality, human preference, GPU cost, or mobile evidence, and it
does not test or validate any geometry optimizer. The 30-model confirmation pool
remains untouched.

No new method follows directly from this diagnostic. It argues against advancing a
per-pixel FSR1-fitting objective that this decorrelation undermines, and it leaves
the operator-aware objective question open. Any future A+B candidate must still be
frozen and beat same-face QEM and meshoptimizer controls on held-out assets.

## Artifacts

- Frozen definitions: [protocol](FILAMENT_FSR1_GEOMETRY_BUFFER_DIAGNOSTIC_PROTOCOL_20261129.md)
- Reproduction scripts: [capture](capture_filament_fsr1_geometry_buffers_20261129.py), [analysis](analyze_filament_fsr1_geometry_buffers_20261129.py)
- Calibration re-derivation: [JSON](filament_fsr1_geometry_buffer_calibration_20261129.json)
- Diagnostic materials: [materials](diagnostic_materials/)
- Full result and per-asset/per-view receipt: [JSON](filament_fsr1_geometry_buffer_attribution_iris_xe_20261129.json)<br>
  Generated from the ignored local raw capture tree `out/filament-fsr1-geometry-buffer-diagnostic-20261129/`.
- Bound source score and audit: [score](filament_fsr1_iris_xe_20261129.json), [audit](filament_fsr1_iris_xe_20261129_AUDIT.json)

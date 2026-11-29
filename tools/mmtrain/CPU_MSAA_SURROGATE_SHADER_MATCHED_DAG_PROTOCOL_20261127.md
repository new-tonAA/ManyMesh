# Shader-matched shared-DAG fitting screen

Status: **frozen before generating new captures or fitting**. This is a
single-asset development screen for the narrow question: does fitting one
shared vertex-position field across three legal ManyMesh DAG cuts improve
their appearance against independently fitted, exact-face meshoptimizer/QEM
controls when both are trained through the shader-matched CPU renderer and
scored on the local D3D12 4x-MSAA renderer?

This repeats the shared-cut mechanism with a corrected objective and a new
view split after the earlier un-matched multicut fit ranked negatively. It is
not independent asset confirmation and cannot establish a paper contribution.

## Frozen inputs and split

- Source is Thingi10K 84736, the original 10,580-face OBJ with SHA-256
  `b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c`.
- The legal-cut archive is
  `out/cluster-dag-multicut-fit-20261127/result.geometry.npz`, SHA-256
  `3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe`.
  Its originating receipt is SHA-256
  `95ab6f518c57e1e7a34aa9c72ba0c16f763b0bb9716b2df6c59446ebecd8e200`.
- The frozen camera manifest is
  `CPU_MSAA_SURROGATE_DAG_VIEW_MANIFEST_20261127.json`, SHA-256
  `ad0c63cd2f6279d21204ccb1a2d5c0eb34a70f401c67bfd299850788e1fa15ef`.
  It has 12 Fibonacci directions at screen scales 1.0 and 0.55. Train on
  direction groups 0, 1, 3, 4, 6, 7, 9, and 10 (16 views). Hold out whole
  direction groups 2, 5, 8, and 11 (8 views, with both scales kept together).
  Do not change the manifest or evaluate the held-out images during fitting.
- The test unit is a view direction, not an asset. These are new camera
  coordinates for a reused development asset; they are not asset-held-out.

## Arms and fit

At each exact face budget 2,286, 5,290, and 7,934, compare the raw legal DAG
cut and its fitted candidate against the raw and equally fitted control.
Use the exact-face meshoptimizer control at 2,286 and 5,290 faces, and the
existing QEM fallback at 7,934 faces. Face lists are immutable. The DAG arm
shares one position per MMLG ID across all three cuts. The control arms have
independent position arrays and are optimized with the same objective,
iterations, line search, displacement cap, and normal constraint. No arm may
use the earlier fitted-control positions as its initialization.

Use the actual flat-face grayscale function
`0.20 + 0.75 * max(dot(normal, (0.36, 0.80, 0.48)), 0)` as per-face emission,
with no BSDF or secondary/shadow rays. Use four fixed 1-spp camera passes at
the measured D3D12 sample offsets and average them. Resize the captured D3D12
640x640 source reference to 96x96 for training with scikit-image
`transform.resize(order=1, mode="reflect", anti_aliasing=True,
preserve_range=True)`; no candidate image is used as a target. CPU optimization
uses Mitsuba `llvm_ad_rgb` with `direct_projective`, a 96x96 training film, eight
full-batch steepest-descent updates at most, maximum step 0.002, and a maximum
per-vertex displacement of 0.012 in normalized object space. Initialize from
the raw exported geometry. Average the objective equally over all three DAG
cuts and all 16 training views; fit each control over the same 16 views.

At every line-search trial, lock every vertex on an open boundary in every
affected cut, preserve all faces and face counts, cap each vertex displacement
at 0.012, and require each face's signed-normal ratio relative to its own raw
initial geometry to remain at least 0.20. Reserve a float32 serialization
margin. Reject degenerate or non-finite faces/positions. Record all rejected
trials and CPU wall time/peak memory.

## Renderer eligibility gate

Before fitting, capture all 24 views on the local Intel Iris Xe D3D12 backend:
the original source at 1280x1280 with 4x MSAA followed by a 2x2 linear box
resolve, and each of the six raw DAG/control geometries at 640x640 with 4x
MSAA. Render the same six geometries with the shader-matched Mitsuba primary
emission path, using the same four measured subpixel offsets. Compare each
CPU image against its paired D3D12 image.

The eligibility gate passes only if every geometry/view pair has Pearson
correlation at least 0.99 and linear grayscale RMSE at most 0.02. If any pair
fails, stop before fitting; report the exact parity failure and do not infer a
geometry-quality result from the CPU objective. This renderer gate checks
primal images only, not gradient fidelity.

## Hardware score and decision rule

If eligible, run D3D12 4x-MSAA renders for raw and fitted DAG/control arms on
all frozen views against the same source reference. Score only the eight
held-out views for the decision; retain every per-view result. Convert
resolved linear grayscale to sRGB and report pooled PSNR, Gaussian SSIM,
LDR-FLIP at the pinned evaluator setting, and coverage-mask XOR. Also report
surface-distance/normal diagnostics, exact face counts, open-boundary lock
status, displacement, signed-normal minima, fitting time, serialized geometry
bytes, and peak memory.

The feasibility screen advances only if, at two or more of the three face
budgets, the shared-DAG fit versus its equally fitted exact-face control on
held-out views has all of: pooled PSNR improvement of at least 0.10 dB, mean
LDR-FLIP decrease of at least 0.0001, mean SSIM loss no worse than 0.001, and
no held-out direction-group mean PSNR regression worse than 0.10 dB; all
topology, boundary, displacement, and normal constraints must also pass. These
thresholds are fixed before the images are scored. There is one asset and only
four held-out direction groups, so no asset-level confidence interval or
generalization claim is allowed. A pass authorizes a separately frozen,
authorized multi-asset study only; a failure closes this corrected single-
asset configuration.

## Prior-art scope and limits

Appearance-driven simplification (Hasselgren et al., EGSR 2021), earlier
view-dependent simplification, and differentiable mesh optimization overlap
with the image-fit mechanism. The only tested distinction here is fitting
shared positions across already-authored legal cuts while locking exported
cluster boundaries. This experiment does not establish novelty over those
methods, optimize the hierarchy construction itself, compare mobile costs,
measure user preference, or validate an on-device runtime.

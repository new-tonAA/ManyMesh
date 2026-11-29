# FSR1 silhouette error attribution on Iris Xe

Status: **the post-hoc contour-dominance hypothesis is contradicted for this
rendering setup.** The 21-model development cohort was reused; this is neither
independent confirmation nor a method comparison.

## Frozen inputs and audit

The analysis reuses all 3,528 PNGs from the 2026-11-29 Iris Xe replication:
21 assets, 16 source-family groups, 24 view-distance pairs per asset, and three
exact-face geometries. It compares each candidate with the same full-source
640x360, 4x-MSAA reference, once with full-resolution 4x MSAA and once with
320x180 4x MSAA plus Filament FSR1 EASU+RCAS. The independent audit was bound
to the score receipt, and this script rechecked every PNG hash before decoding
any image.

The error is squared Rec.709 linear-luminance difference after sRGB decoding.
Silhouette XOR is the symmetric difference of binary coverage masks using the
frozen `max(sRGB RGB) > 8/255` threshold. For each asset, error and XOR pixel
counts are pooled across 24 views before computing the XOR error share. The
reported means and paired changes average assets within each of 16 source
groups; intervals use 20,000 group-bootstrap samples (seed 20261129).

## Results

Values below are equal-source-group means with 95% percentile intervals. XOR
pixel fraction is the fraction of image pixels whose binary coverage differs;
XOR error share is the fraction of total squared luminance error in those
pixels.

| Geometry | Operator | XOR pixel fraction | Squared error inside XOR |
|---|---|---:|---:|
| ManyMesh | Full-resolution 4x MSAA | 0.132% [0.102, 0.160] | 12.756% [10.679, 14.805] |
| ManyMesh | Half-resolution 4x MSAA + FSR1 | 0.422% [0.370, 0.473] | 0.658% [0.335, 1.182] |
| QEM | Full-resolution 4x MSAA | 0.088% [0.067, 0.110] | 4.172% [3.160, 5.358] |
| QEM | Half-resolution 4x MSAA + FSR1 | 0.415% [0.365, 0.464] | 0.565% [0.250, 1.099] |
| meshoptimizer | Full-resolution 4x MSAA | 0.056% [0.040, 0.073] | 3.870% [2.949, 5.010] |
| meshoptimizer | Half-resolution 4x MSAA + FSR1 | 0.413% [0.364, 0.460] | 0.556% [0.241, 1.093] |

The paired FSR1-minus-MSAA change in XOR error share was:

| Geometry | Change in XOR error share |
|---|---:|
| ManyMesh | -12.098 percentage points [-14.276, -9.711] |
| QEM | -3.607 percentage points [-4.881, -2.410] |
| meshoptimizer | -3.314 percentage points [-4.527, -2.228] |

No asset had more than half of its FSR1 squared luminance error inside the XOR
mask for any geometry arm. Asset-level FSR1 means were 0.601% for ManyMesh,
0.503% for QEM, and 0.494% for meshoptimizer; each arm had 0/21 assets above
50%. FSR1 increased the thresholded XOR area while reducing the error energy
within that area. Thus mask area alone would give the wrong conclusion.

## Interpretation and limits

For this exact flat-material desktop capture, the binary contour XOR does not
explain most of the remaining image error after FSR1. Do not use the earlier
native/MSAA contour-share observation to motivate contour-priority optimization
for this FSR1 path. This does not show that all silhouette displacement is
visually harmless: the thresholded mask is a diagnostic, its error is not FLIP,
and this cohort uses one renderer/material setup. It also does not identify
which non-XOR pixels dominate error, prove that FSR1 caused the change, or
establish a geometry optimization opportunity. The geometry arms are fixed;
no fitting, timing, mobile, temporal, or human-preference result was measured.

This finding narrows the retained A+B question: any FSR-conditioned hierarchy
method needs a non-contour objective justified by the actual post-reconstruction
error and must still beat same-face fitted controls. No such method is currently
validated, and the 30-model confirmation pool remains untouched.

## Artifacts

- Frozen analysis definitions: [protocol](FILAMENT_FSR1_SILHOUETTE_ATTRIBUTION_IRIS_XE_PROTOCOL_20261129.md)
- Hash-verifying analysis: [script](analyze_fsr1_silhouette_attribution_iris_xe_20261129.py)
- Per-asset, per-view scores and input hashes: [JSON receipt](filament_fsr1_silhouette_attribution_iris_xe_20261129.json)
- Source score and independent audit: [score](filament_fsr1_iris_xe_20261129.json), [audit](filament_fsr1_iris_xe_20261129_AUDIT.json)

Reproduce with the commands in the protocol. The capture and receipt are local
development artifacts; the hashed paths and raw images are not bundled in this
repository.

# FSR1 error-region attribution on Iris Xe

Status: **the remaining measured luminance error is inside shared foreground
coverage, not primarily in XOR or shared background.** This is a post-hoc
diagnostic on the reused 21-model development cohort, not a method result.

## Inputs and analysis

The follow-up rechecked all 3,528 PNG hashes against the completed Iris Xe
score receipt and its independent audit. It uses 21 assets from 16 source-family
groups, 24 view-distance pairs per asset, and the same three matched-face
geometries. Each candidate is paired with its full-source 640x360 4x-MSAA
reference. The modes are full-resolution 4x MSAA and 320x180 4x MSAA plus
Filament FSR1 EASU+RCAS.

PNG sRGB values are decoded to linear RGB, then converted to Rec.709 linear
luminance. Per-pixel error is squared luminance difference. The `max(sRGB RGB) >
8/255` coverage mask partitions pixels into shared foreground, reference-only,
candidate-only, and shared background. Per-asset pixel counts and error energy
are pooled over all 24 views before computing region shares. Assets are averaged
within source-family groups; intervals are 20,000 group-bootstrap samples with
seed 20261129.

## Results

Equal-source-group error shares, with 95% percentile intervals:

| Geometry | Operator | Shared foreground | Reference only | Candidate only | Shared background |
|---|---|---:|---:|---:|---:|
| ManyMesh | Full-resolution 4x MSAA | 86.799% [84.784, 88.863] | 7.700% [6.332, 9.160] | 5.056% [3.843, 6.317] | 0.445% [0.339, 0.565] |
| ManyMesh | Half-resolution 4x MSAA + FSR1 | 99.336% [98.807, 99.663] | 0.001% [0.000, 0.003] | 0.657% [0.334, 1.178] | 0.005% [0.002, 0.011] |
| QEM | Full-resolution 4x MSAA | 94.999% [93.908, 95.942] | 2.126% [1.546, 2.804] | 2.046% [1.595, 2.595] | 0.829% [0.605, 1.072] |
| QEM | Half-resolution 4x MSAA + FSR1 | 99.429% [98.889, 99.748] | 0.001% [0.000, 0.003] | 0.564% [0.250, 1.097] | 0.005% [0.002, 0.012] |
| meshoptimizer | Full-resolution 4x MSAA | 95.213% [94.141, 96.100] | 2.239% [1.593, 3.085] | 1.631% [1.294, 1.983] | 0.917% [0.691, 1.157] |
| meshoptimizer | Half-resolution 4x MSAA + FSR1 | 99.439% [98.895, 99.757] | 0.001% [0.000, 0.003] | 0.555% [0.241, 1.091] | 0.005% [0.002, 0.011] |

The four regions partition all pixels and their squared-error shares sum to one
for every asset/arm. Under FSR1, shared-background error is about 0.005% for
all three geometries, while shared-foreground error is above 99.3%. The small
candidate-only share agrees with the previous XOR attribution; the
reference-only share is near zero at this threshold. This rules against a
shared-background filter halo as the main explanation for this measured error.

## Interpretation and limits

For this renderer, threshold, flat-material capture, and cohort, almost all
remaining luminance error lies on pixels that both images classify as object
coverage. This narrows the next technical question to separating surface
position/depth mismatch from normal/shading mismatch inside common coverage. The
region labels do not identify that cause: `shared_foreground` is not proof of
interior geometry error, and `shared_background` is not a causal FSR measure.
The analysis is not FLIP, LPIPS, temporal quality, human preference, GPU cost,
or mobile evidence. It does not test or validate a geometry optimizer.

No contour-only or background-halo correction should be advanced from this
screen. A future A+B candidate needs an objective justified by the residual
inside common coverage, then must beat same-face fitted controls on held-out
assets. The 30-model confirmation pool remains untouched.

## Artifacts

- Frozen definitions: [protocol](FILAMENT_FSR1_ERROR_REGION_ATTRIBUTION_IRIS_XE_PROTOCOL_20261129.md)
- Reproduction script: [analysis](analyze_fsr1_error_region_attribution_iris_xe_20261129.py)
- Per-asset and per-view measurements: [JSON receipt](filament_fsr1_error_region_attribution_iris_xe_20261129.json)
- Bound source score and audit: [score](filament_fsr1_iris_xe_20261129.json), [audit](filament_fsr1_iris_xe_20261129_AUDIT.json)

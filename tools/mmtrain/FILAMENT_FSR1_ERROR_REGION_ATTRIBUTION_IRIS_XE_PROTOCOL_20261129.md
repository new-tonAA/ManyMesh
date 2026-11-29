# FSR1 error-region attribution on Iris Xe

Status: **follow-up definitions frozen before region scoring.** This is a
post-hoc diagnostic on the same reused 21-model development capture. It does
not test an optimizer, a new renderer, or independent generalization.

## Decision question

After removing binary silhouette XOR pixels, is the remaining FSR1 image error
mostly in pixels covered by both the full-source reference and simplified
candidate, or in pixels classified as background in both? The first pattern
would place the residual inside shared object coverage; the second would point
to a possible filtering/background halo. These labels are image-space regions,
not causal attribution to geometry or the upscaler.

## Frozen inputs and pairing

Reuse all 3,528 images, 21 assets, 16 source-family groups, two distances, and
three exact-face geometry arms from the completed [Iris Xe FSR1 replication](FILAMENT_FSR1_IRIS_XE_REPLICATION_RESULT_20261129.md).
Compare every candidate image with its same-camera full-source 640x360, 4x-MSAA
reference. Include full-resolution 4x MSAA and 320x180 4x MSAA plus FSR1 EASU+
RCAS. Require the current score receipt, bound independent audit, unique image
paths, and every referenced PNG hash to validate before scoring.

## Frozen region definitions

Decode PNG sRGB values to linear RGB, then compute Rec.709 linear luminance.
Per-pixel error is squared luminance difference. Define reference and candidate
coverage independently as `max(sRGB RGB) > 8/255`, using the threshold from the
original protocol. Partition every image pixel into exactly one of:

- `shared_foreground`: reference and candidate are both covered.
- `reference_only`: reference is covered and candidate is not.
- `candidate_only`: candidate is covered and reference is not.
- `shared_background`: neither is covered.

`reference_only + candidate_only` is exactly the existing XOR region. For each
asset, geometry, and operator, pool pixel counts and squared-error energy over
all 24 view-distance pairs before deriving region pixel fractions, region error
shares, and mean squared error per region pixel. Average asset summaries within
each source-family group. Report equal-group means and 95% percentile bootstrap
intervals over the 16 groups (20,000 resamples, seed 20261129). Also report the
paired FSR1-minus-MSAA change for each geometry and region. Camera views and
pixels are not independent bootstrap units.

The descriptive decision is which region has the largest equal-group mean
error share under FSR1 and whether its interval is separated from the runner-up.
Do not change the mask threshold, combine regions after viewing results, or
describe shared-foreground error as proven geometry error or shared-background
error as proven upscaler error.

## Artifacts and reproduction

- Source score receipt:
  `tools/mmtrain/filament_fsr1_iris_xe_20261129.json`
- Independent source audit:
  `tools/mmtrain/filament_fsr1_iris_xe_20261129_AUDIT.json`
- Raw images: `out/filament-fsr1-iris-xe-20261129/`
- Analysis script:
  `tools/mmtrain/analyze_fsr1_error_region_attribution_iris_xe_20261129.py`

Run with the pinned workstation environment:

```sh
/root/manymesh-metrics/bin/python \
  /mnt/e/ManyMesh/tools/mmtrain/analyze_fsr1_error_region_attribution_iris_xe_20261129.py \
  --raw-root /mnt/e/ManyMesh/out/filament-fsr1-iris-xe-20261129 \
  --receipt /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_iris_xe_20261129.json \
  --audit /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_iris_xe_20261129_AUDIT.json \
  --out /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_error_region_attribution_iris_xe_20261129.json
```

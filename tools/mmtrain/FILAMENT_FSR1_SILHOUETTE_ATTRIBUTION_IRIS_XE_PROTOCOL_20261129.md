# FSR1 silhouette error attribution on Iris Xe

Status: **analysis protocol frozen before attribution scoring.** This is a
post-hoc diagnostic on the already-scored 21-model development cohort; it is
not a new method test or independent confirmation.

## Decision question

Does binary silhouette XOR still contain most of the linear-luminance image
error after half-resolution 4x MSAA plus Filament FSR1, compared with the same
geometry rendered at full-resolution 4x MSAA? If the FSR1 XOR share is not
consistently dominant, silhouette concentration will not motivate a
reconstruction-conditioned contour allocation method.

## Frozen data and pairing

- Reuse every asset, source-family group, camera, and image from the completed
  [Iris Xe FSR1 replication](FILAMENT_FSR1_IRIS_XE_REPLICATION_RESULT_20261129.md).
- Require the exact score receipt, independent hash audit, and all referenced
  PNG SHA-256 values to validate before analysis.
- For each asset, compare ManyMesh, QEM, and meshoptimizer at both full-resolution
  4x MSAA and half-resolution 4x MSAA plus FSR1 against the paired full-source
  full-resolution 4x-MSAA reference at the same view and distance.
- Preserve the original 21 assets and 16 source-family groups. Average image
  quantities within each asset first; report equal-source-group means and
  paired 95% percentile bootstrap intervals over the 16 groups (20,000
  resamples, seed 20261129).

## Frozen diagnostic definitions

Decode PNG sRGB values to linear RGB, then compute Rec.709 linear luminance.
The error image is squared luminance difference against the paired reference.
Define coverage by `max(sRGB RGB) > 8/255`; XOR is the symmetric difference
between candidate and reference coverage. Per asset and arm, pool the 24
view-distance pairs and report:

1. XOR pixel fraction over all pixels.
2. Fraction of total squared luminance error falling inside XOR pixels.
3. Total squared luminance error and its inside-XOR / outside-XOR components.

The primary paired contrast is the FSR1-minus-full-resolution-MSAA change in
XOR error share for each geometry arm. These are diagnostic, image-space
quantities; they are not FLIP, a perceptual judgment, a causal proof, or a
geometry optimization result. Do not change the 8/255 threshold or summarize
camera views as independent samples.

## Inputs and provenance

- Raw capture: `out/filament-fsr1-iris-xe-20261129/`
- Score receipt: `tools/mmtrain/filament_fsr1_iris_xe_20261129.json`
- Independent hash/PSNR audit:
  `tools/mmtrain/filament_fsr1_iris_xe_20261129_AUDIT.json`
- Analysis implementation:
  `tools/mmtrain/analyze_fsr1_silhouette_attribution_iris_xe_20261129.py`

The run must stop without scoring if the receipt/audit status, asset/group
counts, frame counts, or any referenced image hash is inconsistent. The report
must retain every asset and geometry arm, including failures and missing data.

## Reproduction

```sh
/root/manymesh-metrics/bin/python \
  /mnt/e/ManyMesh/tools/mmtrain/analyze_fsr1_silhouette_attribution_iris_xe_20261129.py \
  --raw-root /mnt/e/ManyMesh/out/filament-fsr1-iris-xe-20261129 \
  --receipt /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_iris_xe_20261129.json \
  --audit /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_iris_xe_20261129_AUDIT.json \
  --out /mnt/e/ManyMesh/tools/mmtrain/filament_fsr1_silhouette_attribution_iris_xe_20261129.json
```

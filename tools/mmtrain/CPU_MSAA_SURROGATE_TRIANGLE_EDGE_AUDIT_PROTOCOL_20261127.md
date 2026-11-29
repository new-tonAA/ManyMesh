# CPU/MSAA internal triangle-edge parity audit

Status: post-hoc descriptive forensic analysis. The prior common-interior mask
excluded only the outer silhouette, so it could still include pixels near
internal flat-shading triangle boundaries. This audit tests whether those
edges explain the residual mismatch.

For each fixed CPU capture and saved D3D12 capture, begin with their common
foreground (`grayscale > 0.01` in both images) eroded once by a 5x5 square.
Compute 3x3 Sobel x/y gradients on both grayscale images. For each of the
predeclared thresholds 0.01, 0.02, and 0.04, mark a pixel as an internal edge
when either renderer has gradient magnitude above the threshold; dilate the
union edge mask by a 5x5 square and exclude it from the common interior. Report
the retained pixel fraction, paired correlation, RMSE, and mean signed
difference at every threshold.

The thresholds and edge mask are exploratory, not perceptual or inferential
metrics. No threshold may be selected as a pass criterion after seeing results.
This analysis does not validate gradients, image quality, or generalization.

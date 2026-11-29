# Per-sample CPU / D3D12 raster diagnostic

Status: post-hoc implementation diagnostic on one reused Thingi10K train
asset, the 2,286-face fitted control, and six previously used views. The
purpose is to identify which pixels and shading contributions differ after
the 4x sample positions were inferred; this does not validate a quality or
gradient claim.

The CPU arm captures each of the four fixed sensor offsets separately at 1
spp. The D3D12 arm renders the same mesh and cameras four times, with one
sample bit enabled in the 4x-MSAA pipeline on each pass. Resolve divides a
single enabled sample by four; multiply the red channel by four to recover the
sample's contribution. Render the source at 1280x1280 and box-average to 640,
matching the existing source-reference construction. The candidate stays at
640x640. Preserve the measured sample positions, hashes, per-sample images,
and the prior all-samples D3D12 captures.

For each sample bit, model, and view, report Pearson correlation, RMSE,
nonzero-mask IoU, each image mean, and the fraction of pixels where only one
renderer is nonzero. Also average the four per-sample images and compare that
average with the saved full-mask D3D12 capture. These descriptive metrics
localize the mismatch; do not choose a threshold after inspecting results or
reuse these development views as confirmation. All earlier gradient results
remain ineligible until a new parity protocol passes on fresh data.

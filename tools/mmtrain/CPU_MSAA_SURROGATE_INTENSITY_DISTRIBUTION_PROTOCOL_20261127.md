# CPU/MSAA intensity-distribution diagnostic

Status: post-hoc diagnostic with no gate. This separates a possible intensity
model mismatch from a possible image-space registration mismatch after the
fixed-emitter CPU capture still failed parity.

For each frozen source/candidate view pair, restrict both images to the same
common interior used in `CPU_MSAA_SURROGATE_REGION_AUDIT_PROTOCOL_20261127.md`:
grayscale > 0.01 in both images, eroded once with a 5x5 square. Compare the
emitter-fixed CPU and saved D3D12 pixel-value distributions using means,
standard deviations, quantiles (0.1, 0.25, 0.5, 0.75, 0.9), and 1D Wasserstein
distance. Also retain the paired spatial correlation and RMSE.

This is descriptive only. A similar histogram with poor paired correlation
would point toward spatial registration or triangle-boundary alignment; a
different histogram would indicate intensity/shading differences. Neither
outcome validates differentiable gradients or image quality.

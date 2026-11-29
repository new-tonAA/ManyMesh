# CPU/MSAA regional parity audit protocol

Status: post-hoc descriptive forensic analysis. It was designed after the
overall parity failures and has no pass/fail gate. It cannot validate the old
gradient comparison or support an image-quality claim.

## Question

After correcting the CPU ambient area-emitter sampling weight, does the
remaining pixel error concentrate in antialiased coverage boundaries, or does
it remain inside pixels shared by the CPU and D3D12 silhouettes?

## Frozen computation

Use the existing source and 2,286-face candidate captures from the original
CPU scene, the emitter-fixed CPU scene, and the unchanged D3D12 4x-MSAA scene.
For each of the six frozen views and both geometries, classify foreground as
grayscale > 0.01. The common interior is the 5x5 binary erosion of the
intersection of CPU and GPU foreground masks. The edge/boundary set is the
foreground union excluding that common interior. Report full-frame and
common-interior Pearson correlation, RMSE, and mean signed difference; also
report mask intersection-over-union, XOR fraction, common-interior pixel
count, and edge/boundary fraction. Compare both old and emitter-fixed CPU
captures against the same saved D3D12 capture.

These masks and summary statistics are exploratory: threshold and erosion
radius define a diagnostic partition, not a perceptual metric. Do not treat
pixels or views as independent samples, and do not infer geometry quality or
gradient quality. The original frozen parity test remains failed until a new
pre-registered renderer-parity protocol passes on fresh captures.

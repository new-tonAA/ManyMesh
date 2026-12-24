# RSSC real-torus two-patch protocol (2026-12-24)

Status: **frozen before the first real-mesh RSSC image screen.** This is a
development representation test on the exposed torus capture, not a held-out
confirmation or production claim.

## Frozen inputs and construction

- Source capture: `out/filter-real-candidates/torus.json`, source SHA-256
  `091a30aba8a3d09db01de91bfc537b7d73a42550d6b350c3f976d9e723644c31`;
  `1,152` triangles, `576` vertices. Map vertices to the regular `48 x 12`
  torus grid by major/minor angle, as verified by the capture inspection.
- Split cells along major index: patch A covers cells `u=0..23`, patch B
  covers `u=24..47`; shared seams are the loops at `u=0` and `u=24`.
- Patch A interior band uses rings `u=1..23` (cells `1..22`); patch B uses
  rings `u=25..47` (cells `25..46`), `528` source faces per band. Inner rings
  `u=1,23` (A) and `u=25,47` (B) are locked by the local QEM boundary guard.
- Each seam loop is a periodic cubic interpolating spline through its 12
  source vertices. Seam levels use `12`, `24`, and `48` periodic samples;
  level `12` samples the source loop positions, while levels `24` and `48`
  evaluate the same spline at finer parameters.
- At each seam level `n`, reconstruct the two boundary strips per patch from
  the shared spline and exact total target of `768` faces. The interior-band
  target per patch is `336`, `312`, or `264` faces for `n=12,24,48`; strip
  faces per patch are `2*(12+n)`. Local `ProgressiveQEM` runs on each band
  with its two boundary rings locked.
- Assemble the two simplified bands and four strips with shared seam vertices.
  Apply a deterministic face-orientation pass to a consistent oriented torus,
  and flip the global sign only to match the source signed-volume sign.

## Measurements and decision gate

- Raster: 24 fixed Fibonacci directions, 32x32 flat-headlight image, source
  reference from the captured source mesh; silhouette XOR; 20,000-sample
  bidirectional surface distance and normal agreement.
- Baselines: unmodified `ProgressiveQEM` at `768` faces on the same captured
  torus, and the `n=12` RSSC arm as the source-resolution seam control.
- Reject the mesh-level RSSC quality direction if any arm misses `768` faces,
  fails closed-torus topology/orientation, or if neither `n=24` nor `n=48`
  improves PSNR by at least `0.5 dB` or MSE by at least `10%` over the `n=12`
  source-level seam arm without XOR or surface regression. Also report the
  gap to global QEM; a topology-only result is not a quality pass.

Only a pass justifies a third asset or a hierarchy implementation. No
production C++, hardware, held-out, or SIGGRAPH claim follows.

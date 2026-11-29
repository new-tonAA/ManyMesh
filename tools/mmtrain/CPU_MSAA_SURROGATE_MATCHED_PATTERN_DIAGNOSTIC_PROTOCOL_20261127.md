# Matched D3D12 MSAA pattern parity diagnostic

Status: post-hoc renderer diagnostic; not a confirmatory experiment. The first
CPU-to-Iris-Xe parity attempts used different sample patterns. A coverage probe
has now estimated the local D3D12 4x-MSAA locations. This diagnostic changes
only CPU camera sampling: four deterministic 1-spp renders use those measured
positions, with the diagnosed zero-weight ambient emitter, same geometry,
views, lights, film sizes, and existing saved D3D12 captures.
Each one-sample camera render sets Mitsuba `direct_projective` `sppp=1` and
`sppc=1`; zero primal samples would omit the directional-light contribution.

For each 640x640 candidate pixel, average the four fixed sample renders. For
the source, render at 1280x1280 using the same fractional sample positions and
average each 2x2 block to match the D3D12 reference construction. Set Mitsuba's
principal-point offsets from the measured subpixel coordinates divided by the
film dimensions; their sign and scale were calibrated on synthetic hard edges.

Compare source and candidate images for the existing six views using the
unchanged original gate: every one of 12 pairs must have Pearson correlation
at least 0.99 and normalized RMSE at most 0.02. A failure keeps CPU gradients
ineligible. A pass would validate this local rendering implementation only;
it would not validate gradients, quality gains, generalization, performance,
or a contribution. The measured sample pattern and the six development views
were selected/inspected after earlier parity results, so neither this diagnostic
nor any resulting gradient statistic is confirmatory. Old gradient directions
must not be reused.

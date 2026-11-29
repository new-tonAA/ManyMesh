# Shader-matched CPU primary-ray diagnostic

Status: post-hoc renderer isolation experiment. The GPU shader computes one
flat face value, `0.20 + 0.75 * max(dot(normal, L), 0)`, in its vertex stage and
does not query a light or shadow visibility. The earlier CPU scene used
Mitsuba's diffuse BSDF and a directional emitter, which represents a different
shading model. This diagnostic removes that difference without changing the
geometry, camera, sample positions, or original D3D12 captures.

For every triangle, compute the same constant face radiance as the GPU shader
and store it as a per-face-equivalent vertex color on duplicated triangle
corners. Render it as an area emitter. Give it non-zero sampling weight so
Mitsuba can construct the emitter distribution; `max_depth=1` records emission
at the primary camera hit without a shadowed bounce. Use the measured Iris Xe
sample offsets, four deterministic 1-spp passes, the original
source at 1280x1280 followed by a 2x2 linear box resolve, and the candidate at
640x640.

Compare the same 12 image pairs with the unchanged renderer-parity gate:
Pearson correlation >= 0.99 and normalized RMSE <= 0.02 for every pair. A pass
would identify Mitsuba's illumination model as the previous confound and
validate only this local primary-ray image path. It would not validate
gradients, quality, generalization, runtime, mobile performance, or novelty.

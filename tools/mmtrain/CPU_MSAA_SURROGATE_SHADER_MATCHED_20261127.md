# Shader-matched CPU capture attempt

Status: **renderer-parity diagnostic passed after a capture-format fix**. This
was a post-hoc renderer-isolation attempt on Thingi10K 84736 and the existing
2,286-face candidate. It is not an image-quality or optimization result.

The D3D12 flat-face shader uses `0.20 + 0.75 * max(dot(n, L), 0)`, whereas
the earlier CPU capture used a diffuse BSDF and directional illumination.
This attempt precomputed that exact face value and attached it as a vertex
attribute on duplicated triangle corners, then tried to return it from a
Mitsuba area emitter on the primary camera ray. The input per-face values were
in `[0.20, 0.9038]`. The first capture was black because its PLY fields were
named `vertex_color_r/g/b`; Mitsuba loaded these as
`vertex_vertex_color_color`, not `vertex_color`. A synthetic test confirmed
that standard PLY `red/green/blue` fields produce the expected 0.56 at the
center pixel for both constant and mesh-attribute emission, and expose the
attribute as `shape.vertex_color`. The capture writer was corrected to use
those standard fields, and the real-asset capture was rerun.

The corrected capture passes all 12 pre-set comparisons against the saved
D3D12 sample captures: minimum Pearson correlation `0.999904` and maximum
NRMSE `0.002864` (limits: `>=0.99` and `<=0.02`). The initial black attempt
was invalid and is superseded; the runner now refuses to write a
`capture_complete` receipt for empty or non-finite images.

This shows that the corrected Mitsuba primary-ray path reproduces this D3D12
flat-face image operator on the same source/candidate geometry, six reused
views, and measured local sample positions. It does not validate derivatives,
optimization gradients, held-out views, geometry quality, generalization,
runtime, mobile performance, or novelty. All prior gradient values remain
ineligible because they were generated with the mismatched renderer. See the
[protocol](CPU_MSAA_SURROGATE_SHADER_MATCHED_DIAGNOSTIC_PROTOCOL_20261127.md),
[synthetic smoke receipt](MITSUBA_PRIMARY_EMISSION_SMOKE_20261127.json),
[capture receipt](CPU_MSAA_SURROGATE_PARITY_CPU_SHADER_MATCHED_20261127.json),
[score receipt](CPU_MSAA_SURROGATE_SHADER_MATCHED_SCORE_20261127.json), and
[capture runner](capture_cpu_msaa_surrogate_shader_matched.py).

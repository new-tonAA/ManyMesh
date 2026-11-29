# CPU / Iris Xe MSAA matched-pattern diagnostic

Status: **parity gate failed**. This was a post-hoc renderer diagnostic on
Thingi10K asset 84736, its 2,286-face fitted control, and the same six
development views used by earlier CPU-to-D3D12 checks. It is not a quality or
gradient result.

## Measured sample pattern

The previous WGSL `@builtin(position)` attempt returned the pixel center for
all samples and did not measure sample locations. A replacement D3D12 coverage
probe enabled one 4x-MSAA sample at a time and binary-searched vertical and
horizontal triangle edges. The inferred offsets in pixel coordinates were:

| D3D sample bit | X | Y |
|---:|---:|---:|
| 0 | 0.3771 | 0.1271 |
| 1 | 0.8771 | 0.3771 |
| 2 | 0.1271 | 0.6271 |
| 3 | 0.6271 | 0.8771 |

This is consistent with the usual rotated 4x pattern. The coordinates are
coverage-transition estimates, not a driver-reported sample-position API. The
per-axis transition intervals and capture hashes are in the
[sample-position receipt](CPU_MSAA_SURROGATE_SAMPLE_POSITIONS_20261127.json).
The sign and scale of Mitsuba principal-point offsets were calibrated with
synthetic vertical and horizontal hard edges in the
[calibration receipt](MITSUBA_PRINCIPAL_POINT_OFFSET_CALIBRATION_20261127.json).

## CPU parity result

Four deterministic 1-spp CPU renders using those offsets were averaged for
each output pixel. Source images were rendered at 1280x1280 and reduced by 2x2
box averaging, matching the saved D3D12 reference construction. The ambient
area emitter was visible but had `sampling_weight=0`; `direct_projective` used
one primal and one camera sample per pass. The original gate was unchanged:
all 12 source/candidate and view pairs had to reach Pearson correlation 0.99
and normalized RMSE 0.02.

The result **failed**: minimum correlation was `0.7973`, and maximum NRMSE was
`0.20497`. On source view 0, the CPU mean was `0.06976` versus `0.18491` on
D3D12. The prior 2x2 stratified CPU diagnostic had a minimum correlation of
`0.97586` and maximum NRMSE of `0.03762`, also failing the gate. See the
[matched-pattern protocol](CPU_MSAA_SURROGATE_MATCHED_PATTERN_DIAGNOSTIC_PROTOCOL_20261127.md),
[CPU capture receipt](CPU_MSAA_SURROGATE_PARITY_CPU_PATTERN_20261127.json),
[paired score](CPU_MSAA_SURROGATE_PARITY_PATTERN_SCORE_20261127.json), and
[raw capture archive](CPU_MSAA_SURROGATE_PARITY_CPU_PATTERN_20261127.npz).

This does not validate the CPU renderer as a surrogate for hardware MSAA, and
no gradients were rerun. The mismatch is large enough that the directional
optimization route remains ineligible. Further work needs to isolate why
single-sample Mitsuba views disagree with the matched D3D12 sample positions;
the old gradient directions and these six views cannot be used as confirmation
data. A later shader-matched primary-emission capture resolved the image-path
parity issue after correcting the PLY color attribute names. That follow-up
passes its 12-pair parity threshold, but it does not validate the old
gradients; see the [shader-matched report](CPU_MSAA_SURROGATE_SHADER_MATCHED_20261127.md).
No image-quality, generalization, performance, mobile, or novelty claim follows
from these diagnostics.

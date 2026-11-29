# CPU-to-MSAA surrogate-fidelity diagnostic

Status: **the current CPU 4-spp surrogate is not cleared to optimize the
hardware 4x-MSAA objective**. The paired directional statistic missed its
frozen thresholds, and a separate renderer-image audit found substantial
pixelwise differences. Because the image audit was added after the directional
numbers had been observed, treat the whole result as a development diagnostic,
not confirmatory evidence that CPU differentiable rendering is generally
unsuitable.

## Question and frozen comparison

On one reused Thingi10K training asset, do the local CPU projective-renderer
loss derivatives predict the sign and ordering of actual Intel Iris Xe D3D12
4x-MSAA loss differences? Use the original source as reference, an exact
2,286-face fitted meshoptimizer control, six fixed views, and 32 seeded random
vertex directions. Geometry-only bisection selected the largest symmetric
step per direction that preserved the 0.20 signed face-normal floor, with no
replacement directions and no image inspection during step selection.

The original uniform step (`0.001`) was infeasible: all 32 directions violated
the normal floor. The adaptive scan found maximum feasible steps from
`0.0001988498` to `0.0005001959` (median `0.0003658539`); all 32 exceeded the
frozen `0.0001` minimum. The exact direction array, step scan, and failed
uniform-step receipt are retained in the [geometry scan](CPU_MSAA_SURROGATE_GEOMETRY_SCAN_20261127.json),
[uniform-step receipt](CPU_MSAA_SURROGATE_UNIFORM_STEP_PREFLIGHT_20261127.json),
and [direction archive](CPU_MSAA_SURROGATE_DIRECTIONS_20261127.npy).

## Directional result

| Measure | Result | Frozen threshold | Outcome |
|---|---:|---:|---|
| Spearman rank correlation | 0.1283 | >= 0.50 | fail |
| 95% bootstrap interval over directions | [-0.2740, 0.4904] | lower bound > 0 | fail |
| Derivative-sign agreement | 62.5% | >= 70% | fail |

The CPU arm used Mitsuba 3.9.0 / Dr.Jit 1.4.0 `llvm_ad_rgb`, four samples per
pixel, and 640x640 candidate renders. The hardware arm completed 384 candidate
renders (32 directions x 2 signs x 6 views) on the Intel Iris Xe Graphics
integrated GPU through D3D12 4x MSAA; the 32 directions all passed the
geometry-only normal check. The CPU gradient job took 4.01 s and the D3D12
finite-difference job took 2.68 s. These are diagnostic runtimes, not frame
times or a performance comparison.

## Renderer-parity audit and interpretation

After seeing the directional statistics, I added a separate pixel-parity
audit to check that the two implementations rendered the same geometry and
linear grayscale equation as intended. This audit is explicitly post hoc and
cannot serve as a preregistered gate. It compared six source images and six
candidate images. All 12 pairs missed its thresholds (Pearson >= 0.99 and
normalized RMSE <= 0.02): correlations ranged from 0.8685 to 0.9676, and
normalized RMSE ranged from 0.02837 to 0.14669. The CPU and GPU image means were
close, but their pixelwise images were not. The CPU spp and hardware MSAA
sample patterns are different; the first audit did not identify a cause.

### Post-hoc scene-model diagnosis

A post-hoc synthetic plane check localized one concrete confound in the CPU
scene. The GPU's constant `0.20` ambient shader term had been represented by an
area emitter attached to the mesh. At 4 spp, this made a front-facing planar
surface with a known expected value of `0.56` vary from `0.20` to `0.92`
(`stddev=0.1795`); at 64 spp it still had `stddev=0.0454`. Removing the area
emitter made the directional-only plane deterministic at `0.36`. Keeping its
visible emission while setting Mitsuba's emitter `sampling_weight` to zero
restored the expected `0.56` with `stddev < 6e-8` at both sample counts. The
smoke receipt and code are in the [emitter diagnostic](CPU_MSAA_SURROGATE_EMITTER_DIAGNOSTIC_PROTOCOL_20261127.md),
[runner](probe_cpu_msaa_surrogate_emitter_diagnostic.py), and
[synthetic measurements](CPU_MSAA_SURROGATE_EMITTER_SMOKE_20261127.json).

I then recaptured the CPU source and candidate images with that emitter fix and
compared them against the untouched saved D3D12 capture. This was post-hoc and
reused the previous views; it is diagnostic only. Correlation improved, but
all twelve pairs still miss the original frozen parity thresholds: Pearson
correlation ranges from `0.9222` to `0.9807`, and normalized RMSE ranges from
`0.02326` to `0.10677`. See the [fixed-scene CPU receipt](CPU_MSAA_SURROGATE_PARITY_CPU_EMITTER_FIX_20261127.json),
[score](CPU_MSAA_SURROGATE_PARITY_EMITTER_FIX_SCORE_20261127.json), and
[capture archive](CPU_MSAA_SURROGATE_PARITY_CPU_EMITTER_FIX_20261127.npz).
This confirms that the area emitter was a real confound, but not the only
source of mismatch. The original directional-gradient result remains
ineligible: its CPU gradients used the old scene, and no directional test was
rerun with the corrected scene. A new gradient study needs its own frozen
protocol and fresh perturbations.

As a further post-hoc diagnostic, a D3D12 per-sample coverage sweep inferred
the local 4x sample coordinates, and a calibrated Mitsuba camera offset used
those positions in four fixed 1-spp passes. This still failed the unchanged
12-pair parity gate: minimum correlation `0.7973`, maximum NRMSE `0.20497`.
No gradients were rerun. The full [matched-pattern report](CPU_MSAA_SURROGATE_MATCHED_PATTERN_DIAGNOSTIC_20261127.md)
contains the sample-position and calibration receipts, CPU capture, and score.

Therefore the low directional correlation is a warning about this specific
CPU 4-spp surrogate, not a clean rejection of differentiable fitting. The
implementation has not passed a same-renderer parity check, and the current
CPU route should not advance to a multi-asset optimizer study or support a
final-MSAA claim. Reopening it requires a new, frozen matched-renderer protocol
and should not reuse the observed gradient directions as confirmation data.

A follow-up encoded the D3D12 flat-face value as Mitsuba area-emitter radiance.
Its first attempt was black because the PLY color-property names created the
wrong Mitsuba attribute. After correcting them, all 12 same-asset CPU–D3D12
image pairs passed the unchanged parity thresholds (minimum correlation
0.999904, maximum NRMSE 0.002864). This validates the primary-ray image path,
not gradients. The old directional-gradient values remain ineligible and need
a new frozen same-renderer finite-difference check before an optimizer study.
See the [shader-matched diagnostic](CPU_MSAA_SURROGATE_SHADER_MATCHED_20261127.md).
An exploratory one-triangle `direct_projective` smoke matched directional
derivative signs in 3/3 seeds but showed variable magnitudes. A subsequent,
separately frozen full-mesh study used a corrected shader-matched CPU scene and
fresh directions; it passed its derivative-fidelity gate for optimizer-study
eligibility only. The original directional-gradient values above remain
ineligible. See the [synthetic smoke report](MITSUBA_SHADER_MATCHED_GRADIENT_SMOKE_20261127.md)
and [new full-mesh gradient report](CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_20261127.md).
## Reproduction artifacts

The frozen protocols are the [adaptive directional protocol](CPU_MSAA_SURROGATE_FIDELITY_ADAPTIVE_PROTOCOL_20261127.md)
and the [renderer-parity audit protocol](CPU_MSAA_SURROGATE_RENDERER_PARITY_PROTOCOL_20261127.md).
The separate [post-hoc emitter diagnostic](CPU_MSAA_SURROGATE_EMITTER_DIAGNOSTIC_PROTOCOL_20261127.md)
does not change the status of the original gradient run.
The runner and scorers are
[`probe_cpu_msaa_surrogate_fidelity.py`](probe_cpu_msaa_surrogate_fidelity.py),
[`score_cpu_msaa_surrogate_fidelity.py`](score_cpu_msaa_surrogate_fidelity.py),
[`capture_cpu_msaa_surrogate_parity.py`](capture_cpu_msaa_surrogate_parity.py),
[`score_cpu_msaa_surrogate_parity.py`](score_cpu_msaa_surrogate_parity.py),
and [`interpret_cpu_msaa_surrogate.py`](interpret_cpu_msaa_surrogate.py).
Per-direction CPU and D3D12 values, eligibility steps, paired score, parity
captures, and parity metrics are in the [geometry scan](CPU_MSAA_SURROGATE_GEOMETRY_SCAN_20261127.json),
[CPU receipt](CPU_MSAA_SURROGATE_CPU_GRADIENT_20261127.json),
[D3D12 receipt](CPU_MSAA_SURROGATE_D3D12_GRADIENT_20261127.json),
[directional score](CPU_MSAA_SURROGATE_GRADIENT_SCORE_20261127.json),
[CPU parity capture receipt](CPU_MSAA_SURROGATE_PARITY_CPU_20261127.json),
[D3D12 parity capture receipt](CPU_MSAA_SURROGATE_PARITY_D3D12_20261127.json),
and [parity score](CPU_MSAA_SURROGATE_PARITY_SCORE_20261127.json). Captured
linear images are retained in the paired [CPU archive](CPU_MSAA_SURROGATE_PARITY_CPU_20261127.npz)
and [D3D12 archive](CPU_MSAA_SURROGATE_PARITY_D3D12_20261127.npz); the exact
direction matrix is also [archived](CPU_MSAA_SURROGATE_DIRECTIONS_20261127.npy).
The [interpretation audit](CPU_MSAA_SURROGATE_INTERPRETATION_20261127.json)
records why the directional statistic is not a valid surrogate conclusion.

Pinned source OBJ SHA-256:
`b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c`.
Pinned geometry archive SHA-256:
`3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe`.
The shared runner SHA-256 was
`6536088f6956e2115165b863d3ba708ccd34295e5f37444707c84f5c18405c2a`;
the adaptive protocol SHA-256 was
`b51b61f388f0104b9c8ae6a33f3829155f4d5dc39f7f24f6cdabff66b55cb480`.
The hardware adapter reported `Intel(R) Iris(R) Xe Graphics`, D3D12, and
vendor field `31.0.101.4502`, using wgpu 0.33.0. Full inputs and per-run
hashes are stored in the receipts.

This result is one development asset and six correlated views. It reports no
held-out generalization, improved image quality, frame-time advantage, mobile
performance, user preference, or SIGGRAPH contribution.

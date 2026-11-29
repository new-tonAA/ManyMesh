# Shader-matched fixed-topology optimizer pilot

Status: **the frozen feasibility gate failed; close this configuration**.
The optimizer reduced its four-view training loss and passed the recorded
geometry checks, but the local Iris Xe D3D12 4x-MSAA held-out mean MSE
regressed by 0.531%. One of the two held-out views regressed by 6.188%.

## Frozen test and result

The starting mesh was the 2,286-face fitted meshoptimizer control from
Thingi10K 84736; the 10,580-face original OBJ was the reference. Four fixed
camera rows (0, 4, 8, 12) were used for full-batch CPU optimization. Rows 16
and 20 were held out. The CPU objective used the corrected exact flat-face
shader and four measured sample offsets per view. The optimized mesh retained
all faces, locked open-boundary vertices, stayed within the 0.0005 displacement
limit, and kept a minimum signed-normal ratio of 0.5620 (floor 0.20). All eight
steepest-descent updates were accepted.

| D3D12 4x-MSAA subset | Initial meshoptimizer MSE | Fitted MSE | Change |
|---|---:|---:|---:|
| Training, four views | 4.36485e-5 | 3.70638e-5 | -15.086% |
| Held out, two views | 1.73361e-5 | 1.74282e-5 | +0.531% |

The training result does not transfer consistently to the two held-out views:
view 16 improved by 2.571% MSE (+0.113 dB), while view 20 worsened by 6.188%
(-0.261 dB). Silhouette XOR decreased on both, but the predeclared image-MSE
gate required at least 1% mean held-out improvement and no per-view regression
over 1%; it failed both requirements. CPU training MSE fell 2.623%, which does
not override the hardware held-out result.

| View | Split | Initial MSE | Fitted MSE | PSNR change | Silhouette XOR, initial → fitted |
|---:|---|---:|---:|---:|---:|
| 0 | Train | 6.09177e-5 | 4.47409e-5 | +1.340 dB | 0.06787% → 0.05786% |
| 4 | Train | 6.52472e-5 | 5.77078e-5 | +0.533 dB | 0.05518% → 0.05029% |
| 8 | Train | 3.06610e-5 | 3.09932e-5 | -0.047 dB | 0.03833% → 0.03564% |
| 12 | Train | 1.77681e-5 | 1.48133e-5 | +0.790 dB | 0.03442% → 0.03369% |
| 16 | Held out | 2.23914e-5 | 2.18158e-5 | +0.113 dB | 0.02515% → 0.02393% |
| 20 | Held out | 1.22807e-5 | 1.30407e-5 | -0.261 dB | 0.01978% → 0.01855% |

The first D3D12 score attempt divided an already normalized float reference by
255. That attempt was invalid and is preserved under
[`out/msaa-shader-matched-optimizer-20261127/invalid-scale-diagnostic/`](../../out/msaa-shader-matched-optimizer-20261127/invalid-scale-diagnostic/).
The reported result above comes from the corrected scale-aware scorer, which
records the reference encoding and its own runner hash. The invalid score is
not used for any conclusion. A later independent geometry audit caught a tiny
float32 serialization overrun of the displacement cap in the first corrected
artifact; that attempt is preserved under
`out/msaa-shader-matched-optimizer-20261127/invalid-serialization-margin/`.
The final rerun reserves a storage-rounding margin: the serialized mesh moves
no vertex more than 0.000499905, retains a minimum signed-normal ratio of
0.5620, and produces the reported unchanged D3D12 scores.

## Interpretation and limits

Close this exact full-batch fixed-topology configuration. The result is
consistent with view overfitting: the training mean improves substantially,
but one held-out view regresses. Only two correlated held-out views from one
reused asset were available, so this is a development rejection, not a
generalization estimate. The starting geometry is meshoptimizer; this pilot
does not compare against equal-face QEM or test ManyMesh cluster-boundary
constraints. The flat grayscale shader and MSE/XOR metrics do not establish
full-color perceptual quality; FLIP, SSIM, LPIPS, mobile timing, and human
preference were not measured.

## Reproduction artifacts

The frozen settings and pass/fail rule are in the
[protocol](CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_PROTOCOL_20261127.md).
The runner is
[`fit_cpu_msaa_surrogate_shader_matched_optimizer.py`](fit_cpu_msaa_surrogate_shader_matched_optimizer.py).
The raw receipts and mesh are checked in beside this report:
[CPU fit](CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_CPU_20261127.json),
[D3D12 per-view scores](CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_D3D12_20261127.json),
[captured images](CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_D3D12_IMAGES_20261127.npz),
[paired gate score](CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_SCORE_20261127.json),
and [candidate positions](CPU_MSAA_SURROGATE_SHADER_MATCHED_OPTIMIZER_MESH_20261127.npz).
The original execution directory is `out/msaa-shader-matched-optimizer-20261127/`;
its first, invalid reference-scale attempt remains preserved under
`invalid-scale-diagnostic/` for audit.
The D3D12 adapter was the local Intel Iris Xe integrated GPU, backend D3D12,
through wgpu 0.33.0. The CPU optimizer used Mitsuba 3.9.0, Dr.Jit 1.4.0, and
NumPy 2.3.4 in the D-drive WSL environment.

No independently licensed confirmation set was scored. The next method study
must address the measured weakness with a new predeclared mechanism and must
optimize a ManyMesh cut with its shared cluster boundaries locked; changing
this failed configuration's learning rate or view split after seeing these
scores would not reopen it.

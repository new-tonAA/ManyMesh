# Shader-matched shared-DAG fitting screen

Status: **the frozen single-asset gate failed; close this configuration**.
The CPU differentiable fit improved its small training objective and all four
geometry arms passed topology and displacement checks, but shared DAG geometry
lost to independently fitted exact-face controls in all three held-out budgets
on the local Iris Xe. No SIGGRAPH contribution or multi-asset confirmation is
supported by this result.

## Frozen test

The source was the original 10,580-face Thingi10K 84736 mesh. Three legal
ManyMesh cuts at 2,286, 5,290, and 7,934 faces were initialized from raw
geometry. A single shared MMLG-position array was fitted across all three cuts.
The matched controls were independently fitted raw meshoptimizer meshes at
2,286 and 5,290 faces and the existing QEM mesh at 7,934 faces. All fits used
the same exact flat-face emission, four measured sample offsets, 96x96 CPU
training film, 16 training views, 8-step maximum, displacement cap, and normal
floor. The optimizer stopped when its line search could not find another
training-loss decrease.

Before fitting, all 144 pairs (six raw geometries by 24 views) passed the
frozen CPU-to-D3D12 primal-image gate: minimum Pearson correlation 0.994274
and maximum linear grayscale RMSE 0.013839, against thresholds 0.99 and
0.02. Fitted geometry was then rendered on the local Intel Iris Xe D3D12 4x
MSAA path. The decision used only eight held-out views, grouped into four
whole viewing directions; no held-out image entered optimization.

## Held-out image quality

Values are pooled sRGB PSNR and mean per-view SSIM, LDR-FLIP (67 ppd), and
silhouette coverage XOR. `DAG fit − control fit` is the paired comparison in
the preregistered gate. Positive FLIP deltas are worse.

| Faces | Control | Raw DAG PSNR / FLIP | Raw control PSNR / FLIP | Fitted DAG PSNR / SSIM / FLIP | Fitted control PSNR / SSIM / FLIP | Fit delta PSNR / SSIM / FLIP | Gate |
|---:|---|---:|---:|---:|---:|---:|---|
| 2,286 | meshoptimizer | 36.502 / 0.003932 | 44.282 / 0.001879 | 36.677 / 0.99368 / 0.004068 | 40.831 / 0.99754 / 0.002873 | −4.155 dB / −0.00386 / +0.001195 | Fail |
| 5,290 | meshoptimizer | 39.783 / 0.002671 | 45.768 / 0.001219 | 40.082 / 0.99580 / 0.002968 | 45.392 / 0.99904 / 0.001490 | −5.309 dB / −0.00324 / +0.001478 | Fail |
| 7,934 | QEM | 43.953 / 0.001446 | 45.983 / 0.001040 | 43.725 / 0.99828 / 0.001887 | 45.851 / 0.99912 / 0.001289 | −2.127 dB / −0.00084 / +0.000598 | Fail |

None of the three budgets passed; the preregistered rule required at least two.
Every held-out direction group regressed in PSNR, by 1.19 to 6.16 dB depending
on budget. The independently fitted controls also regressed from their raw
geometry (0.13 to 3.45 dB), so the image-fit procedure did not transfer cleanly
to the held-out full-resolution renderer either. The DAG fits' silhouette XOR
was also slightly higher than the matched fitted controls. PSNR, SSIM, and
FLIP all failed the gate.

## Geometry and resource checks

All fitted arms preserved exact face counts and locked boundaries, stayed
within the 0.012 normalized-space displacement limit, and kept signed-normal
ratios at or above 0.20. The shared DAG fit accepted 3 updates; the 2,286-face
meshoptimizer control accepted 3, the 5,290-face control 5, and the QEM control
3. Total CPU fit time was 59.38 s with 350.8 MB reported peak RSS. Standard
float32-position plus uint32-index geometry sizes were identical between DAG
and control at each budget: 41,148 bytes (2,286), 95,220 bytes (5,290), and
142,812 bytes (7,934). These are geometry-buffer estimates, not `.mmb` file
sizes or compressed payloads.

Bidirectional sampled surface distance and absolute normal agreement against
the original source were also recorded (20,000 samples per direction):

| Faces | Fitted DAG Chamfer L1 | Fitted control Chamfer L1 | DAG / control 95th-percentile distance | DAG / control normal agreement |
|---:|---:|---:|---:|---:|
| 2,286 | 0.007674 | 0.007550 | 0.014797 / 0.014623 | 0.94116 / 0.94277 |
| 5,290 | 0.007629 | 0.007513 | 0.014691 / 0.014562 | 0.94171 / 0.94301 |
| 7,934 | 0.007541 | 0.007528 | 0.014704 / 0.014704 | 0.94332 / 0.94032 |

These sampled geometric metrics do not replace the full-resolution image
comparison. The D3D12 adapter was Intel Iris Xe, driver field `31.0.101.4502`,
through wgpu 0.33.0. CPU fitting used Mitsuba 3.9.0, Dr.Jit 1.4.0, NumPy
2.3.4, SciPy 1.15.3, and scikit-image 0.25.2 in the D-drive WSL2 environment.
The capture durations are setup/measurement runs, not a frame-time benchmark.

## Decision and limits

Close this corrected shared-position fitting configuration. Do not extend this
single-asset result to the frozen 30-model confirmation set. The evidence
supports only that this particular 96x96 training objective and shared legal
cuts did not beat equally fitted controls on eight new views of one reused
asset. Four held-out direction groups are not independent assets, so no
asset-level confidence interval or generalization claim is available. There
was no phone, temporal sequence, human preference study, or runtime-cost
comparison. The result says nothing about whether a different hierarchy
construction or objective could work.

The comparison also remains incremental relative to appearance-driven mesh
simplification and differentiable mesh optimization. No novelty claim is made.

## Reproduction artifacts

- Frozen inputs, split, thresholds, and objective: [protocol](CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_PROTOCOL_20261127.md)
- Capture, parity, fitting, and scoring runners: [parity/capture](validate_cpu_msaa_surrogate_shader_matched_dag.py), [CPU fit](fit_cpu_msaa_surrogate_shader_matched_dag.py), [scorer](score_cpu_msaa_surrogate_shader_matched_dag.py)
- Per-view image metrics and surface diagnostics: [result JSON](CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_RESULT_20261127.json)
- Raw receipts and captures are in the local ignored directory `out/msaa-shader-matched-dag-v2-20261127/`: `d3d12.json/.npz`, `cpu.json/.npz`, `parity.json`, `fit.json/.npz`, `final-d3d12.json/.npz`, and `score-final.json`.
- Protocol SHA-256: `a6a617a5d6e7718e2189b0004be6057ae58fd0027f499e2fa4a1b1be568eb41c`.
- Final score receipt SHA-256: `51fc26b2b1fdc2cefc10ec33ab2ded7a281e37aff897f6657231eea9ae0b7002`.
- The earliest version of the parity screen has a separate terminal-print failure after it wrote a valid score; the final parity run and final quality scorer exited successfully. The preserved intermediate scorer receipts are not used for the result above.

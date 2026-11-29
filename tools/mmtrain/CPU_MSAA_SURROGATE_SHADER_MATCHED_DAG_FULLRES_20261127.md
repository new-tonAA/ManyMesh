# Full-resolution shader-matched shared-DAG fit diagnostic

Status: **0/3 face budgets passed; close this tested configuration.** Moving
the training objective from 96×96 to the final 640×640 scale did not recover
held-out quality. The independently fitted exact-face controls remained better.
This does not show that every image-driven geometry method fails.

## Frozen comparison

The question was whether the previous shared-DAG fit's held-out regression was
caused by training at 96×96 and evaluating at 640×640. This diagnostic used a
fresh azimuth phase and held out whole viewing directions. It changed the fit
resolution and source target scale only; geometry, sample pattern, optimizer,
constraints, budgets, parity/quality gates, and control methods stayed fixed.
No held-out view entered fitting.

The source was the original 10,580-face Thingi10K 84736 mesh. At exact budgets
of 2,286 and 5,290 faces, the shared legal DAG position field was compared to
independently fitted meshoptimizer controls; at 7,934 faces, the control was
QEM. Training used 16 views at 640×640 and four measured sample offsets. Each
target was the matching 640×640 image obtained by 2×2 box resolving the
original source's 1280×1280 D3D12 4× MSAA capture. The CPU optimizer used at
most eight steps, maximum step 0.002, displacement limit 0.012, locked shared
boundaries, and signed-normal floor 0.20.

Before fitting, all 144 CPU-to-Iris-Xe raw-geometry pairs passed: minimum
Pearson correlation 0.992811 and maximum linear grayscale RMSE 0.013665,
against frozen limits 0.99 and 0.02. Every final fitted geometry also passed
the structural checks. The shared DAG accepted four updates. Its CPU fit took
864.79 seconds and reported 2.00 GB peak RSS. The controls accepted 7, 7, and
4 updates respectively. Training losses fell in every arm.

## Held-out quality

Final evaluation ran on the local Intel Iris Xe Graphics through D3D12 4× MSAA.
The original 10,580-face source is the reference. The eight reserved views are
four held-out direction groups at two screen scales. The table reports the
fitted DAG minus its equally fitted exact-face control; positive FLIP is worse.

| Faces | Control | DAG PSNR | Control PSNR | Δ PSNR | Δ SSIM | Δ LDR-FLIP | Gate |
|---:|---|---:|---:|---:|---:|---:|---|
| 2,286 | meshoptimizer | 38.662 dB | 45.260 dB | −6.598 dB | −0.006297 | +0.002397 | Fail |
| 5,290 | meshoptimizer | 40.897 dB | 45.932 dB | −5.035 dB | −0.004408 | +0.001784 | Fail |
| 7,934 | QEM | 44.226 dB | 45.927 dB | −1.701 dB | −0.000821 | +0.000471 | Fail |

The frozen gate required at least two budgets to reach +0.10 dB PSNR, improve
mean LDR-FLIP by at least 0.0001, keep SSIM loss within 0.001, and avoid a
held-out direction-group PSNR loss greater than 0.10 dB. No budget passed, and
every budget regressed in FLIP. PSNR also regressed in all four held-out
direction groups at each budget except one small +0.078 dB group at 7,934
faces. Silhouette XOR changes were small and mixed; they do not reverse the
image-metric result.

All fits kept exact face counts, locked boundaries, displacement below 0.012,
and signed-normal ratios at or above 0.20. The fit archive and per-view score
also include sampled surface distance and normal consistency against the
original source, plus standard float32-position/uint32-index byte counts.

## Decision and limits

Close this full-resolution shared-DAG fit configuration. The result makes the
96×96 training scale an insufficient explanation for the previous failure:
the same shared-DAG formulation still loses when trained at the final image
scale. The controls' better held-out scores do not identify the cause; no
causal attribution is made. Do not send this configuration to the confirmation
pool or claim a SIGGRAPH contribution from it.

This is one reused development asset and four correlated held-out direction
groups, not asset-held-out evidence. There is no mobile-device test,
equal-frame-time comparison, user study, or novelty result. The 864.79-second
CPU fit time is offline preparation cost, not rendering performance.

## Artifacts and reproduction

- [Frozen protocol](CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_PROTOCOL_20261127.md)
- [Fresh view manifest](CPU_MSAA_SURROGATE_DAG_FULLRES_VIEW_MANIFEST_20261127.json)
- [Capture/parity runner](validate_cpu_msaa_surrogate_shader_matched_dag_fullres.py),
  [CPU fit runner](fit_cpu_msaa_surrogate_shader_matched_dag_fullres.py), and
  [quality scorer](score_cpu_msaa_surrogate_shader_matched_dag_fullres.py)
- [Full per-view and surface-metric result](CPU_MSAA_SURROGATE_SHADER_MATCHED_DAG_FULLRES_RESULT_20261127.json)
- Local ignored raw captures and receipts:
  `out/msaa-shader-matched-dag-fullres-20261127/`

Pinned hashes:

- Protocol: `cc918fc3ae12c844ddcc3618c7f2a2c8c11285a57908be5a394f6a84fa370308`
- Manifest: `9a06ac5335ea8825aeef173a9adecfa6deed2e379a569f3e191ac51b0cfa1fa8`
- Capture runner: `bf88a8508062990617cc9225291301a100623b5beb5bb93c30ab9eeaf6a1dee6`
- Fit runner: `cb53d39767be6b55213ebc7f3e3f222a20fb3b8603a7cdf39b31058f2a85e122`
- Scorer: `37026b7b7334d555188b9549929a5b482b10a62469b4ff7066480257be2e22a1`
- Fit receipt/archive: `1a0a14d02a7515e1a76abf4948e421878bed466833cc6d5083eb4d5c887477a1` /
  `e780bbec17d11810340cd102d2a60689365efb5b2bb64cb145479e8ece13c248`
- Final D3D12 receipt/archive: `2abb0784d38b04ce2630bd2e88538618ccc1eebe3b62607e9a992f5d26d6c8ce` /
  `785dc0bf344538e93b9dcb7faaf61652941519c1b2010d59c072e0dc79ba7efb`
- Score JSON: `1c1905ee4c2d732c23236cbc6d23a03c9dd11d7f2275e434118fca809caeca62`

The D3D12 capture used wgpu 0.33.0 on the local Iris Xe, driver `31.0.101.4502`.
CPU fitting/scoring used the D-drive WSL environment: Mitsuba 3.9.0, Dr.Jit
1.4.0, NumPy 2.3.4, SciPy 1.15.3, scikit-image 0.25.2, and flip-evaluator 1.7.
Windows Python's optional scikit-image SSIM import failed to load a SciPy DLL
before the final capture. Since that capture does not compute SSIM, the
versioned capture runner isolates the unused import; all metrics are computed
by the pinned WSL scorer. No Windows security setting was changed.

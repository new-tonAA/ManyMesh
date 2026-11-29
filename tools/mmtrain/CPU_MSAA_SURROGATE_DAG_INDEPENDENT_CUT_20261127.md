# Independent-cut image-fit upper-bound diagnostic

Status: **0/3 image-quality budgets passed; close this position-fit family on
the tested DAG.** Independent fitting improved the raw DAG cuts, but remained
well behind equally fitted meshoptimizer/QEM controls. It also broke exact
position identity for MMLG vertices shared by multiple cuts. This is a
diagnostic, not a legal shared-DAG candidate or a novelty claim.

## Frozen comparison

The question was whether cross-level parameter sharing explains the shared-DAG
fit's quality gap. Each legal cut received its own position vector; its frozen
cluster-boundary mask stayed locked. Controls used the same optimizer and
training views. The 640×640 fit objective used the original 10,580-face source
rendered on Iris Xe/D3D12 at 1280×1280 with 4× MSAA, then 2×2 box-resolved to
640×640. Evaluation used fresh whole-direction held-out views at 640×640 4×
MSAA. The source and legal geometry archive hashes are in the protocol.

Before fitting, all 144 raw CPU-to-D3D12 parity pairs passed: minimum Pearson
correlation 0.993594 and maximum linear grayscale RMSE 0.013724, within the
frozen limits 0.99 / 0.02. Every fitted cut and control passed its face-count,
boundary, displacement (≤0.012), and signed-normal (≥0.20) constraints. Fits
ran for at most eight full-batch steps with maximum preconditioned step 0.002.

## Held-out quality

The table reports each independently fitted DAG cut, its equally fitted
exact-face control, and the paired difference. Positive FLIP is worse.

| Faces | Control | DAG PSNR | Control PSNR | Δ PSNR | Δ SSIM | Δ LDR-FLIP | DAG fit vs raw DAG PSNR | Gate |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 2,286 | meshoptimizer | 37.635 dB | 44.638 dB | −7.003 dB | −0.004775 | +0.002623 | +1.748 dB | Fail |
| 5,290 | meshoptimizer | 40.894 dB | 45.611 dB | −4.717 dB | −0.003091 | +0.001606 | +2.124 dB | Fail |
| 7,934 | QEM | 44.229 dB | 45.987 dB | −1.759 dB | −0.000737 | +0.000550 | +0.435 dB | Fail |

All four held-out direction groups regressed in PSNR at every budget. The
frozen gate required, at two or more budgets, at least +0.10 dB PSNR, at least
0.0001 lower mean LDR-FLIP, no more than 0.001 mean SSIM loss, and no direction
group below −0.10 dB. No budget passed. PSNR improvements over the raw DAG do
not offset the losses against the stronger same-face controls.

## Cross-level consistency and cost

The three cuts contain 2,637 MMLG vertex IDs used by multiple cuts. Across
4,903 pairwise cross-cut position comparisons, the independent fits diverged
by up to 0.006222 normalized units (RMS 0.000527); the frozen identity
tolerance was 0.000001. Thus the independent fits do not form one position-
consistent DAG. Their per-cut boundary masks passed, but this does not certify
mixed-cut crack freedom or transition stability.

CPU fitting took 944.76 seconds and reported 0.913 GB peak RSS. The compressed
fit archive is 156,509 bytes. D3D12 output capture took 4.28 seconds for this
measurement run; it is not a frame-time benchmark. The per-view JSON also
contains LDR-FLIP, SSIM, silhouette XOR, sampled surface distance and normals,
topology checks, and standard geometry-buffer byte estimates.

## Decision and limits

Independent interior placement reduces the raw DAG's error on this asset, but
does not explain away the same-face quality gap. The result is consistent with
the cut geometry or its placement being a substantial limitation; this
experiment does not isolate a causal factor because it also relaxes
cross-level position identity. Close this upper-bound diagnostic and do not
advance the per-cut fits to production or the confirmation pool.

This is one reused development asset and four correlated held-out direction
groups. There is no asset-level confidence interval, mobile-device result,
equal-frame-time comparison, user study, or novelty finding. Prior art already
covers image-driven mesh/LOD refinement and progressive cluster boundaries;
see the [frozen protocol](CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_PROTOCOL_20261127.md).

## Artifacts and hashes

- [Protocol](CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_PROTOCOL_20261127.md)
- [View manifest](CPU_MSAA_SURROGATE_DAG_INDEPENDENT_VIEW_MANIFEST_20261127.json)
- [Capture/parity runner](validate_cpu_msaa_surrogate_dag_independent.py),
  [fit runner](fit_cpu_msaa_surrogate_dag_independent.py), and
  [scorer](score_cpu_msaa_surrogate_dag_independent.py)
- [Per-view quality and hierarchy-consistency result](CPU_MSAA_SURROGATE_DAG_INDEPENDENT_CUT_RESULT_20261127.json)
- Local raw captures and receipts: `out/msaa-dag-independent-cuts-20261127/`

Pinned SHA-256:

- Protocol: `4328ce2d3c4920ed8c07810ba1fe9318bae12a8f1a6fda7a78ebb88d4c4723db`
- Manifest: `ef6d8cec4ed73372c5f105680fe3a251a29c25c6c10e0fd6bbdd3fb49b3636dd`
- Capture/parity runner: `2ab407d58363955f32c3f25859a7991ed8c01a021c96fc83eac633955c2aca6c`
- Fit runner: `62889272bba2be26beb67db596d9968f63647f5efb04bc85250036ea2d93ffd9`
- Scorer: `5efd37e05f426892a395ed0bc95550a61883b119d10080e5d00506dec684eb46`
- Fit receipt/archive: `2158681224ba6e80ebee30a3f5989551e1d2777b2da1f8c50962dbf539f711c2` /
  `59efb37631a7282a43d3e96d6a3af9ae600c3407871ed55293ab1f539df6e482`
- Final D3D12 receipt/archive: `a89b655a89977ccb23efeb99eb87e0301d2dbad4d281f95569753cc4aa28f614` /
  `0b7ed79613711481f285566383349bddd95ca56b526bf1525d9d8aef4aacb3ab`
- Scored result: `cfb51af4e6ef10c6bcd17e625042edbdffdab69159c116ceb1556322cc28a07e`

Evaluation ran on Intel Iris Xe Graphics, driver `31.0.101.4502`, D3D12 via
wgpu 0.33.0. CPU fitting/scoring used D-drive WSL2 with Mitsuba 3.9.0, Dr.Jit
1.4.0, NumPy 2.3.4, SciPy 1.15.3, scikit-image 0.25.2, and flip-evaluator
1.7.

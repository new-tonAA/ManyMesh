# Shader-matched CPU gradient fidelity

Status: **32-direction development gate passed**. This is the first full-mesh
gradient check using the corrected exact-shader Mitsuba path. It uses one
reused Thingi10K training asset and six correlated views; it is not an
asset-generalization, geometry-quality, or SIGGRAPH-contribution result.

## Frozen experiment

The protocol was frozen before rendering the 32 fresh direction scores. The
candidate is the pinned 2,286-face fitted meshoptimizer control against the
10,580-face source reference. Directions use seed `20261129`; the 40-step
geometry-only scan found all 32 feasible at the signed-normal floor 0.20:
epsilon ranged from `0.00024119` to `0.00058555` (median `0.00036118`). No
direction was replaced.

Before derivatives, Mitsuba `direct_projective` passed its six-view primal
comparison against Iris Xe D3D12 captures: minimum Pearson correlation
`0.996081` and maximum RMSE `0.012337`, inside the frozen limits of `0.99` and
`0.02`. The CPU image uses standard PLY `red/green/blue` vertex attributes and
the exact face value `0.20 + 0.75 * max(dot(n, L), 0)`.

## Directional result

| Measure | Result | Frozen threshold |
|---|---:|---:|
| Eligible directions | 32 / 32 | 32 / 32 |
| Spearman rho | 0.890029 | >= 0.50 |
| 95% bootstrap interval | [0.736884, 0.953664] | lower > 0 |
| Derivative sign agreement | 27 / 32 (84.375%) | >= 70% |

The gate passes and authorizes a separately frozen development optimizer
study. It only shows that, for these perturbations and views, CPU autodiff
directions rank and sign-align with centered differences from the local Intel
Iris Xe D3D12 4x-MSAA renderer. It does not show that optimizing the geometry
improves image quality, beats QEM or meshoptimizer, generalizes to other assets,
or meets mobile runtime constraints.

## Reproduction and receipts

The runner is
[`probe_cpu_msaa_surrogate_shader_matched_gradients.py`](probe_cpu_msaa_surrogate_shader_matched_gradients.py);
the protocol is
[`CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_PROTOCOL_20261127.md`](CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_PROTOCOL_20261127.md).
Run `--backend geometry` first, then `--backend cpu` in the D-drive WSL Mitsuba
environment. Run `--backend d3d12` in Windows Python so wgpu can select the
Iris Xe adapter, then score the CPU and D3D12 receipts with
[`score_cpu_msaa_surrogate_fidelity.py`](score_cpu_msaa_surrogate_fidelity.py).
The D3D12 run used wgpu 0.33.0 and reported the Intel Iris Xe integrated GPU.

The raw [step scan](CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_STEP_SCAN_20261127.json),
[CPU gradients and primal-parity rows](CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_CPU_20261127.json),
[D3D12 finite differences](CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_D3D12_20261127.json),
[direction array](CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_DIRECTIONS_20261127.npy),
and [paired score](CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_SCORE_20261127.json)
record the inputs, hashes, adapter, per-view values, and decision.

The next unresolved gate is an image-quality optimizer study with a frozen
view split, topology and cluster-boundary constraints, and matched-face QEM
and meshoptimizer controls. Mobile performance and human preference remain
unmeasured.

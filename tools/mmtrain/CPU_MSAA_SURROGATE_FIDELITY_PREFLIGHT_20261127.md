# CPU-to-MSAA surrogate-fidelity preflight

Status: **no directional image scores yet**. The existing CPU fitter and
post-hoc hardware recheck were not comparable as-is. A matched-shading runner
has since been implemented under a separate adaptive protocol, but the first
uniform perturbation set failed its geometry gate before any MSAA loss was
scored. This file records the mismatch and that failed prerequisite; it is not
an optimization result or a method claim.

## Verified inputs and environment

- Source: Thingi10K asset 84736, 10,580 faces, CC BY; SHA-256
  `b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c`.
- Existing shared-position fit archive:
  `out/cluster-dag-multicut-fit-20261127/result.geometry.npz`; SHA-256
  `3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe`.
- Existing D3D12 capture archive:
  `out/cluster-dag-multicut-final-msaa-20261127/result.raw.captures.npz`.
- D-drive WSL distribution: `ManyMesh-Ubuntu-D`; CPU package versions are
  Mitsuba 3.9.0, Dr.Jit 1.4.0, NumPy 2.3.4, SciPy 1.15.3, and
  flip-evaluator 1.7. The local Windows capture environment has wgpu 0.33.0.

## Operator mismatch found before scoring

The existing CPU differentiable scene in
`tools/mmtrain/fit_projective_rgb_cpu.py` uses a diffuse RGB material with
reflectance 0.62, a directional emitter in direction `(0.35, -0.8, -0.45)`,
a constant 0.025 background, and 96x96 renders at 4 samples per pixel during
fitting. Its loss is full-frame linear RGB MSE.

The existing D3D12 recheck in
`tools/mmtrain/bench_cluster_dag_multicut_final_msaa.py` uses a flat per-face
grayscale shader `0.20 + 0.75 * max(dot(n, (0.36, 0.80, 0.48)), 0)`, a black
clear, 640x640 candidate renders at 4x MSAA, and a 1280x1280 4x-MSAA source
reference box-averaged to 640x640. The camera basis and nominal screen scale
are matched, but the shading equation, background, candidate/reference sample
construction, and spatial resolution differ.

Therefore a correlation between gradients from these existing runs would
confound the differentiable approximation with several changes to the
objective. No directional gradients, finite differences, or new quality
scores were computed in this preflight. The prior post-hoc D3D12 result remains
valid only for its stated candidate-versus-control comparison; it does not
validate the CPU gradient as a surrogate for the hardware MSAA objective.

## Geometry feasibility outcome

The checked-in runner implements the D3D12 linear grayscale equation in a
Mitsuba CPU scene, with flat face normals, matching camera transforms, 640x640
candidate renders, a 1280x1280 source reference box-resolved to 640x640, and
linear grayscale MSE. It records no metric until its geometry and renderer
preconditions pass.

The first frozen protocol used 32 global random directions at epsilon 0.001.
All 32 violated the 0.20 signed face-normal floor; no candidate finite
differences or image-quality scores were produced. A subsequent geometry-only
bisection, before rendering or inspecting quality, found per-direction maximum
steps from 0.00019885 to 0.00050020 (median 0.00036585), all above 0.0001.
That feasibility result motivates a separate frozen local-step protocol; it
does not reopen or change the first protocol. See the
[uniform-step protocol](CPU_MSAA_SURROGATE_FIDELITY_PROTOCOL_20261127.md) and
[adaptive protocol](CPU_MSAA_SURROGATE_FIDELITY_ADAPTIVE_PROTOCOL_20261127.md).

Any later gradient correlation is a one-asset feasibility check only. It is
not evidence of generalization, mobile performance, a quality gain, or a
SIGGRAPH contribution.

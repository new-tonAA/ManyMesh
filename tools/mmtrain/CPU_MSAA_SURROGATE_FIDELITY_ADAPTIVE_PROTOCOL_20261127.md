# CPU-to-MSAA surrogate-fidelity protocol: feasible local directions

Status: **frozen before any directional image scores**. This is a separate
geometry-feasibility amendment to the first frozen protocol. The first
protocol's uniform `epsilon=0.001` perturbations were structurally infeasible:
all 32 random directions failed the 0.20 signed face-normal floor. No candidate
finite differences or image-quality values were computed for that attempt.

## Decision question and gate

For the same fixed 2,286-face mesh, do CPU projective-renderer derivatives
predict the sign and ranking of centered D3D12 4x-MSAA finite differences when
both use the same frozen per-direction feasible step?

Advance only if all 32 directions pass geometry eligibility, Spearman rank
correlation is at least 0.50, derivative-sign agreement is at least 70%, and
the 2,000-resample 95% bootstrap lower bound for rank correlation is above
zero. Otherwise close this CPU-surrogate configuration. A pass authorizes only
a separately frozen optimization experiment; it is not a quality contribution.

## Frozen geometry-only feasibility rule

Keep the exact source, candidate control, six views, 32 Rademacher direction
vectors, RNG seed, and renderer objective from the
[first protocol](CPU_MSAA_SURROGATE_FIDELITY_PROTOCOL_20261127.md). Do not
replace or alter directions. For each direction independently, use 40
bisection steps to find the largest `epsilon <= 0.001` such that both
`x + epsilon*d` and `x - epsilon*d` have signed face-normal ratio at least
0.20 against the original faces. This calculation may inspect geometry
constraints only; it must not render images or inspect quality. Require every
direction's resulting epsilon to be at least `1e-4`. Store the complete scan
and its hash, then use those exact epsilons for CPU gradient projections and
D3D12 central differences. Any direction below the minimum fails the gate;
do not replace it or tune the step after rendering.

A preliminary, untracked geometry-only calculation on the frozen directions
found feasible maximum steps between about `1.99e-4` and `5.01e-4`, with all
32 above `1e-4`. It used no renderer or image score. The checked-in runner must
recompute and hash the scan before either backend runs.

## Matched objective and inputs

Use the source hash, geometry archive, 2,286-face fitted meshoptimizer control,
view indices, camera transforms, shading equation, linear MSE, CPU spp, D3D12
MSAA mode, and source-reference construction specified in the first protocol.
The geometry archive SHA-256 is
`3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe`; source
asset 84736 SHA-256 is
`b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c`.

Run the `geometry` backend first and inspect only its geometry eligibility
receipt. If it passes, run `cpu` and `d3d12`, then score with
`score_cpu_msaa_surrogate_fidelity.py`. If either render backend fails or any
hash, camera, topology, adapter, or shader check differs, record the failure
and do not substitute a result. Direction bootstrap describes only this one
asset's perturbation set, not asset-level uncertainty. Mobile performance,
quality improvement, temporal quality, human preference, and SIGGRAPH novelty
remain unmeasured.

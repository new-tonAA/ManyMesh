# Shader-matched Mitsuba gradient smoke

Status: **exploratory synthetic diagnostic; not a gradient-fidelity gate**.
The purpose was to check whether `direct_projective` propagates a derivative
through triangle positions and a face-normal-derived vertex-emission attribute
after the primary-ray image path passed parity.

The fixture is one triangle at 64x64. Its PLY stores flat RGB values under
standard `red/green/blue` fields; the emission is recomputed from
`0.20 + 0.75 * max(dot(n, L), 0)` for each perturbed geometry. One fixed
deformation direction and three seeds were used. Autodiff and centered
finite-difference derivatives had the same sign for all three seeds:

| Seed | Autodiff | Centered finite difference |
|---:|---:|---:|
| 2711 | -0.006126 | -0.004785 |
| 2712 | -0.003706 | -0.005981 |
| 2713 | -0.004528 | -0.010767 |

Sign agreement is encouraging as a plumbing smoke, but the magnitudes vary and
this single direction is too small to establish derivative accuracy. The
sequence was exploratory, has no pre-registered statistical gate, and uses no
D3D12 comparison. It does not clear the previous full-mesh gradient result or
authorize an optimizer study.

A later full-mesh experiment has now passed the frozen 32-direction CPU-to-Iris
Xe D3D12 derivative-fidelity gate. This synthetic three-seed smoke remains
exploratory and is not itself that evidence. The full-mesh result authorizes
only a separately frozen development optimizer study; see the
[full-mesh gradient report](CPU_MSAA_SURROGATE_SHADER_MATCHED_GRADIENT_20261127.md),
[raw receipt](MITSUBA_SHADER_MATCHED_GRADIENT_SMOKE_20261127.json), and
[runner](probe_mitsuba_shader_matched_gradient_smoke.py).
# Full-mesh shader-matched gradient feasibility smoke

Status: post-hoc implementation smoke, not a quality or method test. Use the
already licensed development asset Thingi10K 84736, the pinned source and
2,286-face fitted meshoptimizer control, and camera row 0 from the existing
diagnostic. Generate one fresh Rademacher vertex direction with RNG seed
20261128 and normalize its maximum vertex length to one. Before rendering,
bisect the largest symmetric step no greater than `0.001` for which both
perturbed meshes preserve a signed face-normal ratio of at least `0.20`. The
step must be at least `1e-5` or the smoke is rejected before rendering.

On CPU, represent the D3D12 shader value
`0.20 + 0.75 * max(dot(face_normal, L), 0)` as per-face-equivalent PLY
`vertex_color` attributes on duplicated triangle corners. In the differentiable
path, derive both duplicated vertex positions and face colors from the original
shared vertex parameter using Dr.Jit gathers. Render source and candidate with
the same Mitsuba `direct_projective` path, one frozen view, and four measured
D3D12 sample offsets. Compare the autodiff loss derivative along the fresh
direction with a centered finite difference at the preflighted step, using the
same seed and renderer for each term.

The smoke passes only if the geometry step is eligible, both derivatives are
finite and nonzero, and their signs agree. This one-asset, one-view diagnostic
only checks that the differentiable mesh/attribute plumbing survives beyond a
single triangle. It does not establish derivative magnitude accuracy, Iris Xe
gradient fidelity, quality, generalization, or a contribution. A pass permits
preparing a new, frozen 32-direction CPU-vs-D3D12 experiment; it does not
authorize an optimizer study.

# CPU-to-MSAA directional-gradient fidelity protocol

Status: frozen feasibility diagnostic; no scoring before this protocol and
runner are reviewed. It tests whether the local CPU differentiable renderer
provides useful local directions for the real Iris Xe D3D12 4x-MSAA image
loss. It is not an optimizer or a method result.

## Decision question and gate

For one fixed 2,286-face mesh, do directional derivatives of the CPU
projective-renderer linear grayscale MSE predict the sign and ranking of
centered finite differences measured with D3D12 4x MSAA, using the same source,
camera, geometry, lighting equation, pixel resolution, and loss?

Advance this CPU route only if the 32 frozen directions have Spearman rank
correlation at least 0.50, derivative-sign agreement at least 70%, and the
2,000-resample 95% bootstrap lower bound for rank correlation is above zero.
Otherwise close the CPU-surrogate route under this renderer/objective. A pass
authorizes only a separately frozen optimizer study on development data; it
does not establish a quality gain or generalization.

## Frozen inputs

- Asset 84736, source OBJ SHA-256
  `b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c`.
- Geometry archive SHA-256
  `3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe`.
- Use the exact 2,286-face fitted meshoptimizer control in that archive and
  the original 10,580-face source as the image reference. Do not refit or
  select a mesh after observing the probe.
- Use prior receipt view indices `0, 4, 8, 12, 16, 20`: three azimuths at
  each of the two frozen screen scales. These are reused development views.
- Generate 32 independent Rademacher vertex directions with NumPy RNG seed
  `20261127`. Normalize each so its maximum per-vertex displacement is one.
  Apply symmetric offsets of epsilon `0.001` in the archive's normalized
  object-space units. Reuse the exact float32 direction array in both backends.
- Keep triangle indices fixed. Reject any direction whose positive or
  negative offset violates the prior topology audit or the 0.20 signed
  face-normal ratio floor. Record exclusions and do not replace directions;
  any excluded direction fails the frozen gate rather than reducing the sample.

## Matched renderer objective

- Resolve the original source at 1280x1280, then average each 2x2 block in
  linear light to make the 640x640 reference. Render candidates at 640x640.
- Use the same camera bases and square field of view as the prior MSAA
  recheck, including its 3.2 object distance, focal value 2.88, and near/far
  range 0.05/25.0.
- Use flat face normals, black background, and linear grayscale
  `0.20 + 0.75 * max(dot(n, (0.36, 0.80, 0.48)), 0)` on both renderers.
  Mitsuba represents the constant term as area emission and the directional
  term as diffuse illumination; confirm the CPU baseline renders before
  computing derivatives. CPU candidate/reference use 4 spp. Hardware
  candidates and the high-resolution source reference use 4x MSAA.
- The scalar loss is mean squared linear grayscale error over all 640x640
  pixels, averaged equally over the six views. Do not apply sRGB, FLIP,
  thresholding, or a post-upscale metric in this diagnostic.
- CPU values are the autograd loss gradient dotted with each frozen
  direction. Hardware values are `(L(x + epsilon*d) -
  L(x - epsilon*d)) / (2*epsilon)` using the actual D3D12 4x-MSAA resolve.
  Record per-view terms as well as the six-view aggregate.

## Reproduction and limits

Run the CPU and D3D12 backends of `probe_cpu_msaa_surrogate_fidelity.py`
against the frozen source and archive, then combine their receipts with
`score_cpu_msaa_surrogate_fidelity.py`. The runner must verify all input
hashes, adapter identity, face count, direction hash, camera manifest,
shading constants, and normal-floor eligibility before scoring.

This uses one reused training asset and six correlated views. Direction-level
bootstrap intervals describe only the sampled local perturbation directions;
they are not asset-level uncertainty. It measures no quality improvement,
frame time, power, mobile behavior, temporal behavior, user preference, or
SIGGRAPH novelty. No production API or file format changes are in scope.

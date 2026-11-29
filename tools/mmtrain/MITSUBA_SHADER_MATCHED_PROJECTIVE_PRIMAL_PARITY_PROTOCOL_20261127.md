# Direct-projective primal image parity smoke

Status: post-hoc implementation diagnostic. At one reused view (camera row 0)
of Thingi10K 84736, compare the 2,286-face frozen fitted mesh rendered by the
Mitsuba `direct_projective` integrator against the saved Iris Xe D3D12 4x-MSAA
per-sample images averaged over their four sample bits. Use the exact flat-face
shader radiance, measured D3D12 sample offsets, 640x640 resolution, and same
camera. Pass only if Pearson correlation is at least 0.99 and absolute RMSE
over normalized linear grayscale values in [0,1] is at most 0.02.

This check determines whether the differentiable integrator's primal image is
eligible for the planned derivative comparison. It does not validate any
derivative, geometry result, generalization, or performance claim.

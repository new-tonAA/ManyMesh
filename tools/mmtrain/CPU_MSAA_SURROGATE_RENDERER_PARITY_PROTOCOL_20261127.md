# CPU/MSAA renderer-parity validation protocol

Status: frozen before rendering validation captures. This is a software
implementation check for the directional-gradient experiment; it is not a
quality comparison.

## Question and pass rule

Do the CPU and D3D12 implementations produce sufficiently similar linear
grayscale images for identical source and candidate geometry under the six
frozen cameras? For each of six views and each of the two geometries (original
source and fitted 2,286-face control), compare the 640x640 CPU spp image with
the D3D12 4x-MSAA image.

Pass only if all twelve pairs have Pearson correlation at least 0.99 and
normalized RMSE at most 0.02 (pixel values are linear grayscale in [0,1]). If
any pair fails, the CPU/MSAA gradient-correlation result is implementation-
confounded and must not be interpreted. Do not tune lighting, camera, or
thresholds after viewing these metrics; a correction requires a new protocol
revision and fresh receipts.

## Frozen rendering

Use the exact source mesh, 2,286-face fitted meshoptimizer control, six camera
bases, flat face normals, camera transforms, black clear, linear grayscale
shading, source downsample, and 640x640 candidate setup from
`CPU_MSAA_SURROGATE_FIDELITY_ADAPTIVE_PROTOCOL_20261127.md`. CPU renders use
Mitsuba `llvm_ad_rgb` at 4 spp; hardware renders use the local Intel Iris Xe
D3D12 backend at 4x MSAA. This validation checks implementation parity across
different sample patterns; it is not expected to produce bit-identical pixels.

The scripts `capture_cpu_msaa_surrogate_parity.py` and
`score_cpu_msaa_surrogate_parity.py` record the renderer, versions, adapter,
input hashes, capture hashes, and all per-view metrics. Use the frozen pass
rule above without changing it after seeing results. A pass only validates the
local shading/camera implementation; it says nothing about gradient fidelity,
quality gains, generalization, mobile performance, or novelty.

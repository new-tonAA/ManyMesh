# FSR1 QEM dithered-gradient diagnostic

Date: 2026-11-29. Status: frozen diagnostic protocol. This tests whether
sub-LSB input dithering improves the directional fidelity of the differentiable
CPU FSR1 estimator on the only failed arm of the corrected five-arm gate. It is
not an optimizer, image-quality comparison, held-out evaluation, or novelty
claim.

## Hypothesis and comparison

The corrected attribute-preserving gate passed four arms but failed the
6,546-face Poly Haven QEM control (rho 0.295, bootstrap lower bound -0.109,
sign agreement 50%). A separate output sensitivity audit found that the actual
plus/minus FSR images often differ in only a small fraction of 8-bit channel
values; it could not attribute the gate failure to quantization.

For each of the QEM arm's same 32 serialized-valid direction pairs and the
same training views 0-7, compare the existing CPU FSR1 midpoint gradient with
the mean of eight midpoint gradients evaluated after antithetic, independent
uniform dithers in [-0.5/255, +0.5/255] per input channel. The actual derivative
for both estimators remains the finite difference of the captured Filament
FSR1 outputs. Keep the input secant, geometry, target images, view aggregation,
and bootstrap unit identical. Do not open views 8-11.

## Frozen decision rule

The dithered estimator passes this diagnostic only if all conditions hold:

1. Spearman rho is at least 0.50, its 2,000-resample direction-bootstrap 95%
   lower bound is above zero, and sign agreement is at least 70%, matching the
   original gate.
2. A paired direction bootstrap for `rho_dithered - rho_midpoint` has a 95%
   lower bound above zero, and dithered sign agreement exceeds the original
   50% result.
3. Mean computation time for the eight-gradient estimator is at most 10 times
   the one-gradient midpoint estimator on the same host.

A pass only authorizes a newly frozen all-five-arm gate on fresh direction
pairs. A failure closes this dithered estimator configuration. Neither result
authorizes candidate quality scoring or use of the reserved confirmation pool.

## Inputs and execution

- Geometry: `filament_fsr1_attribute_preserving_preflight_20261128_V2.json`,
  SHA-256 `4ea2e52aaa2606210d5874d72c8fdde55d7c03b203efb219bc76a309d291cbda`.
- Base/camera captures:
  `filament_fsr1_attribute_preserving_base_capture_20261129.json`, SHA-256
  `c957cf45f57d73b9b867459c5dc87c26356e51441fab2269aa7eb04fa74fdfab`.
- Actual direction captures:
  `filament_fsr1_attribute_preserving_direction_gate_20261129.json`, SHA-256
  `0f6a0232e6c15c980f2d95b7b3bb4afa28b3f9f1df9452cf1e171bda8dc05d6a`.
- Renderer output, midpoint estimator, and the original derivative receipt are
  hash-checked by the script. Only the QEM arm and training views 0-7 are read.
- Torch uses CPU execution with two threads. No CUDA or GPU timing is involved.
- The implementation computes the same directional derivative with forward
  mode JVP instead of materializing the full gradient. On a 12x16 input smoke
  check, JVP versus full-gradient dot-product differed by `1.49e-8`; this is a
  compute-only change to the estimator. Spearman ranks and bootstrap use a
  NumPy implementation with average ranks for ties to avoid the workstation's
  unsupported SciPy/NumPy version pairing.

Run:

```powershell
python tools/mmtrain/audit_fsr1_qem_dithered_gradient.py
```

The JSON receipt is
`tools/mmtrain/filament_fsr1_qem_dithered_gradient_diagnostic_20261129.json`.

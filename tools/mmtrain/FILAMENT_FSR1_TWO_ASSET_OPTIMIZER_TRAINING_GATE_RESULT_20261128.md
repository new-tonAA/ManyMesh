# Two-asset FSR1 optimizer training gate

Historical status: **Poly Haven optimizer losses invalidated by candidate OBJ
attribute loss.** This training experiment's Poly Haven candidates omitted
base normals, UVs, and material references. Its reported loss values are not
valid geometry evidence. A later corrected attribute-preserving directional
gate passed four arms but failed the Poly Haven QEM control, and stopped before
optimizer updates; see the [corrected gate result](FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_RESULT_20261129.md).
The older Thingi10K training captures are unaffected by the missing-attribute
defect, but they do not rescue the all-arm comparative gate. This was not a
quality comparison or independent confirmation.

The corrected derivative rerun used fresh source and base captures from the
pinned renderer. Its base parity passed for all five arms. The previous
meshoptimizer/QEM replay discrepancy therefore remains a property of the old
capture set and is not reused in the corrected derivative result. See the
[fresh base protocol](FILAMENT_FSR1_ATTRIBUTE_PRESERVING_BASE_CAPTURE_PROTOCOL_20261129.md)
and [receipt](filament_fsr1_attribute_preserving_base_capture_20261129.json).

## Frozen experiment

The frozen protocol tested one secant-sketch geometry update per arm with exact
faces, locked vertices, a per-update displacement cap of 0.002 source radii,
and a four-scale line search. Selection used only CPU FSR1 MSE on views 0 to 7.
The renderer was Filament with Vulkan llvmpipe, capturing 320x180 4x-MSAA
inputs; CPU FSR1 output was compared at 640x360 against the full-source render.
The protocol required all five arms to have one legal, strictly decreasing step
before any fresh-camera quality protocol could be considered.

| Asset and arm | Baseline training MSE | Best eligible candidate MSE | Change | Accepted |
| --- | ---: | ---: | ---: | --- |
| Thingi10K 84736 ManyMesh, 5,290 faces | 0.004749075 | 0.004731174 | -0.377% | yes, scale 0.25 |
| Thingi10K 84736 meshoptimizer, 5,290 faces | 0.004532635 | 0.004491247 | -0.913% | yes, scale 0.125 |
| crystalline_iceplant ManyMesh, 6,546 faces | 0.000210412 | 0.000699350 | +232.372% | no |
| crystalline_iceplant meshoptimizer, 6,546 faces | 0.000209487 | 0.000702285 | +235.240% | no |
| crystalline_iceplant QEM, 6,546 faces | 0.000210308 | 0.000702485 | +234.026% | no |

The three Poly Haven arms had no accepted step among the geometry-eligible
trials, but every candidate was rendered without the base's normals, UV
records, or material reference. Their reported regressions are confounded and
must not be interpreted as geometry effects. The runner correctly stopped
before PSNR, SSIM, FLIP, silhouette, or held-out scoring; views 8 to 11 were
not read for candidate metrics.

## Verification and limits

An independent recomputation from the retained 320x180 captures and training-
view full-source targets reproduced every recorded MSE within 5.4e-10. That
checks arithmetic only; it does not repair the renderer-input mismatch. Base
CPU FSR1/Filament parity had passed for the original meshes, but candidate
attribute parity was never checked. The Poly Haven optimizer result is
unresolved until the appearance-preserving rerun.

Both assets are reused development assets, and some camera views have appeared
in earlier development. Rendering was software Vulkan on llvmpipe. No hardware
GPU time, mobile performance, final image-quality gain, user preference, or
generalization result was measured. Do not describe this as a failed quality
test: quality scoring was deliberately not reached.

## Reproduction artifacts

- [Frozen protocol](FILAMENT_FSR1_TWO_ASSET_OPTIMIZER_FEASIBILITY_20261128_PROTOCOL.md)
- [Geometry preflight result](FILAMENT_FSR1_TWO_ASSET_OPTIMIZER_FEASIBILITY_20261128_PREFLIGHT_RESULT.md)
- [Base parity receipt](filament_fsr1_two_asset_optimizer_feasibility_20261128_BASE_PARITY.json)
- [Derivative gate receipt](filament_fsr1_two_asset_optimizer_feasibility_20261128_DERIVATIVE_GATE.json)
- [Training gate receipt](filament_fsr1_two_asset_optimizer_feasibility_20261128_TRAINING_GATE_V2.json)
- [Training gate runner](run_fsr1_two_asset_training_optimizer_gate.py)

The protocol SHA-256 is `7508032e40760fc68670e78d02bd71b430edcf1552292744fa137218367fc765`;
the runner SHA-256 is
`3b793609a1ac012d2b8783b14e1828334d15d1d4d65d967b799c9af104edbb02`. The
pinned `mm_bench` binary SHA-256 is
`955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31`.

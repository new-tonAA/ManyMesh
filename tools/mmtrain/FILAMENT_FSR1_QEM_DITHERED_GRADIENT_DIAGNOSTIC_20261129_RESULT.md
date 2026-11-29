# FSR1 QEM dithered-gradient diagnostic result

Status: **failed; close this estimator configuration.** Dithering did not
restore reliable directional gradients on the failed Poly Haven QEM arm.
No optimizer update or geometry-quality score was produced.

## Frozen comparison

The diagnostic reused the 32 serialized-valid directions from the corrected
6,546-face `crystalline_iceplant` QEM arm and the same training views 0-7. It
compared the original midpoint gradient with the mean of eight gradients from
antithetic, independent uniform input dithers in `[-0.5/255, +0.5/255]`. Actual
derivatives remained finite differences of captured Filament FSR1 outputs.
The CPU FSR1 transcription used forward-mode JVPs for the dithered directional
derivatives. Its small-input equivalence check against a full-gradient dot
product differed by `1.49e-8`. The full-size pilot measured 28.34 s for eight
JVPs and 3.38 s for one midpoint gradient.

The only scored views were the eight training views. The four remaining camera
ring frames were integrity-hash checked but not image-decoded or scored. All
capture, camera, renderer, script, and receipt hashes are recorded in the
[machine receipt](filament_fsr1_qem_dithered_gradient_diagnostic_20261129.json).

## Outcome

| Measure | Midpoint baseline | Dithered estimator | Frozen threshold |
|---|---:|---:|---:|
| Spearman rho vs. actual direction derivative | 0.2947 | 0.3405 | at least 0.50 |
| Direction-bootstrap 95% lower bound | n/a | -0.0325 | above 0 |
| Direction sign agreement | 50.0% | 50.0% | at least 70%, and above baseline |
| Paired bootstrap lower bound for rho change | n/a | -0.0537 | above 0 |
| Eight-gradient / one-gradient cost ratio | n/a | 6.58x | at most 10x |

The measured rho increased by 0.0458, but its bootstrap interval did not
support a positive change. The sign agreement did not improve. Only the
computation-cost condition passed, so the conjunction fails and the estimator
is closed. Do not construct an optimizer update, score PSNR/SSIM/FLIP, open the
reserved confirmation pool, or claim a geometry benefit from this result.

## Audit and limits

The runner exited successfully after all 32 directions, verified the frozen
geometry/base/gate receipt hashes, checked every captured frame and camera
manifest hash, and replayed each midpoint baseline prediction against the
existing gate receipt. A separate NumPy audit rechecked all direction/view
aggregates, Spearman values, both 2,000-resample bootstrap lower bounds, sign
rates, and the cost ratio; all values matched the machine receipt. Its summary
is in [the audit receipt](filament_fsr1_qem_dithered_gradient_diagnostic_AUDIT_20261129.json),
and the reproducible checker is
[`verify_fsr1_qem_dithered_gradient_diagnostic.py`](verify_fsr1_qem_dithered_gradient_diagnostic.py).

This uses one reused asset and development training views. It has no held-out
asset result, no image-quality measurement, no hardware-GPU timing, no mobile
measurement, and no novelty evidence. The failed configuration does not
authorize the more expensive fresh five-arm dither gate.

## Reproduction

```powershell
python tools/mmtrain/audit_fsr1_qem_dithered_gradient.py
python tools/mmtrain/verify_fsr1_qem_dithered_gradient_diagnostic.py
```

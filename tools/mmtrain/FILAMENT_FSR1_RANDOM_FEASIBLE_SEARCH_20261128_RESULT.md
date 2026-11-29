# Filament FSR1 random feasible-direction screen - result

## Decision

**Close this direct-search configuration.** The fixed training selection passed
its six-arm loss gate, and the 5,290- and 7,934-face comparisons met both
improvement margins. The 2,286-face comparison failed non-regression: MMLG lost
0.469 dB PSNR and 0.002571 SSIM against exact-face meshoptimizer, and its FLIP
was 0.000221 worse. The frozen rule requires all three budgets to remain within
0.001 SSIM and at least two budgets to improve. The gate therefore fails.

| Arm | Faces | PSNR (dB) | SSIM | LDR-FLIP (lower is better) | Silhouette XOR |
|---|---:|---:|---:|---:|---:|
| MMLG 0.25 | 2,286 | 25.7815 | 0.966227 | 0.027736 | 0.008707 |
| meshoptimizer | 2,286 | 26.2501 | 0.968798 | 0.027515 | 0.006914 |
| MMLG 0.50 | 5,290 | 26.2079 | 0.966262 | 0.027978 | 0.009095 |
| meshoptimizer | 5,290 | 26.0652 | 0.966574 | 0.028465 | 0.008504 |
| MMLG 0.75 | 7,934 | 26.1970 | 0.966461 | 0.028663 | 0.009378 |
| QEM | 7,934 | 25.9424 | 0.962672 | 0.030233 | 0.011676 |

| Budget | Delta PSNR (dB) | Delta SSIM | Delta LDR-FLIP | Result |
|---:|---:|---:|---:|---|
| 2,286 | -0.4685 | -0.002571 | +0.000221 | fail: SSIM/FLIP regress |
| 5,290 | +0.1427 | -0.000312 | -0.000487 | improvement pass |
| 7,934 | +0.2546 | +0.003789 | -0.001569 | improvement pass |

The low-budget failure was not isolated to one camera: the 2,286-face MMLG cut
lost SSIM on all four held-out views and lost PSNR on three of four. Per-view
values are preserved in the machine-readable receipt.

## Training selection and geometry

The serialized-geometry audit passed all 192 selected signed candidates (32 per
arm), with 16 direction pairs per arm. All six selected candidates strictly
reduced actual captured Filament FSR1 training MSE. The shared MMLG choice was
direction 16, minus. Controls selected direction 10 minus at 2,286 faces,
direction 29 plus at 5,290 faces, and direction 19 plus at 7,934 faces.

## Evaluation and limits

The held-out set contains four views of one reused asset. Captures use Vulkan
llvmpipe software rendering. The result is a development screen only; it does
not establish generalization, a novel method, hardware-GPU performance, or
mobile performance. A process that initially lacked FLIP opened the first
held-out pair and computed intermediate PSNR/SSIM values in memory, but failed
before returning or persisting them. That pair was recomputed in this
continuation; the duplicate attempt is recorded in the receipt. It did not
inform candidate choice.

NVIDIA FLIP 1.7 ran in `/root/ManyMesh-build/mm-metrics-venv`, an isolated WSL
venv on the D-drive virtual disk, from the cached Linux wheel with SHA-256
`4bac6ea1da35e43eac45046430f7490b91d72cf21520617f60433024980c32b0`. The venv
uses system NumPy and Pillow. PSNR, SSIM, and XOR were finalized with the
existing `Clearer` Conda environment (Python 3.10.20, NumPy 1.23.5, SciPy
1.10.1, scikit-image 0.25.2), avoiding the base interpreter's SciPy/NumPy
compatibility warning. Recalculation changed SSIM deltas only at floating-point
roundoff scale and left the decision unchanged. No system Python package,
global proxy, Windows security setting, or application control setting changed.
The official NVIDIA package page lists the matching Windows CPython 3.12 wheel
as well: [flip-evaluator 1.7 on PyPI](https://pypi.org/project/flip-evaluator/).

## Reproduction

- [Frozen v3 training protocol](FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_PROTOCOL_V3.md)
- [Held-out continuation protocol](FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_HELDOUT_CONTINUATION_PROTOCOL.md)
- [Training and geometry runner](run_fsr1_random_feasible_search.py)
- [FLIP scorer](score_fsr1_random_feasible_search_flip.py)
- [Metric finalizer](finalize_fsr1_random_feasible_search.py)
- [Machine-readable result and per-view metrics](../../out/fsr1-random-feasible-search-20261128-v3/result.json)
- [FLIP-only receipt](../../out/fsr1-random-feasible-search-20261128-v3/heldout_flip_continuation.json)
- [Serialized-geometry audit](FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_RESULT.md)

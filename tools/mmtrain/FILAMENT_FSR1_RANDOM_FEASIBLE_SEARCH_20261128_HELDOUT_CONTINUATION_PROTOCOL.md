# FSR1 random feasible-search held-out continuation

This continuation resumes the six candidates already selected and recorded by
the [v3 training screen](FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_RESULT.md).
It does not alter the optimizer, candidate choice, training data, face budgets,
or pass thresholds. Before this continuation, the first held-out pair was
opened once; its in-memory PSNR/SSIM values were lost when the Windows process
failed to import FLIP. Those values were not returned, saved, or used for a
decision. The same pair will be recomputed with the other held-out rows, and
the duplicate attempt will be disclosed.

## Locked candidates

- MMLG cuts at 2,286, 5,290, and 7,934 faces: shared direction 16, minus.
- Meshoptimizer at 2,286 faces: direction 10, minus.
- Meshoptimizer at 5,290 faces: direction 29, plus.
- QEM at 7,934 faces: direction 19, plus.

The machine-readable v3 receipt pins their training losses, candidate frame
hashes, renderer hash, and source receipts. This continuation verifies every
selected held-out candidate frame against the original capture receipt before
scoring. It hashes and records each original-source reference frame before
metric evaluation.

## Scoring

Evaluate views 8-11 for all six arms against the original-source reference.
Use NVIDIA `flip_evaluator` 1.7 with LDR, RGB inputs, `applyMagma=False`,
`computeMeanError=True`, and 67 pixels/degree. Compute pooled-MSE PSNR, mean
per-view SSIM, LDR-FLIP, and silhouette-mask XOR. No renders are produced.

Compare MMLG against exact-face meshoptimizer at 2,286 and 5,290 faces and
against the QEM fallback at 7,934 faces. Advance only if at least two budgets
improve PSNR by at least 0.10 dB and lower mean LDR-FLIP by at least 0.0003;
all three budgets must stay within 0.50 dB PSNR and 0.001 SSIM non-regression.
A pass authorizes only a fresh-asset development protocol. These reused
single-asset views do not establish generalization, novelty, or performance.

## Execution

The FLIP evaluator runs from the isolated WSL environment
`/root/ManyMesh-build/mm-metrics-venv`, installed from the locally cached
NVIDIA 1.7 wheel. The venv uses system site packages for NumPy and Pillow; no
global Python packages or network access are required. The Windows scoring
process uses the existing workspace NumPy/scikit-image environment for the
remaining metrics. Neither process renders or changes the source tree beyond
the recorded protocol, scripts, and result artifacts.

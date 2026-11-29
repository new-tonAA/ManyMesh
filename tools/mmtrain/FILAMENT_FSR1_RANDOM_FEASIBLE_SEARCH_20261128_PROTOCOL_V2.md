# Filament FSR1 feasible-direction direct-search screen — protocol v2

This version preserves every selection and scoring rule in
[protocol v1](FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_PROTOCOL.md).
The first runner invocation stopped at the first candidate geometry audit
because it compared a pre-serialization normal-ratio receipt at `1e-9`
tolerance against a recomputation from serialized OBJ coordinates. The observed
difference was `4.47e-8` while the recomputed ratio was `0.9945`, far above the
required `0.20` floor. That invocation read no candidate losses and no held-out
images; it only hash-checked the first candidate's training frames. Its partial
receipt is preserved under
`out/fsr1-random-feasible-search-20261128/result.json`.

## Amendment

- Keep the actual geometry gate strict: recomputed minimum oriented-normal
  ratio must be at least `0.20`, with exact frozen faces and locked vertices.
- Compare the recomputed normal ratio with the pre-serialization receipt using
  absolute tolerance `1e-6`, accommodating nine-significant-digit OBJ
  serialization. The recomputed value, not the tolerance check, controls the
  geometry gate.
- Write the v2 run to
  `out/fsr1-random-feasible-search-20261128-v2/`; do not overwrite the v1
  partial receipt.

All other rules are unchanged: use the same 32 geometry-prequalified random
directions and both signs, choose one shared direction/sign for all MMLG cuts
by equal-weight training MSE, independently choose each exact-face control by
training MSE, require strict training descent in all six arms before opening
held-out views 8–11, and apply the same PSNR/SSIM/LDR-FLIP gate. Candidate
selection is a retrospective development analysis over existing captures, not
an independent confirmation or a novelty claim. The reserved confirmation
pool remains unscored.

The v2 runner is
[`run_fsr1_random_feasible_search.py`](run_fsr1_random_feasible_search.py);
it records this protocol's hash in its result receipt.

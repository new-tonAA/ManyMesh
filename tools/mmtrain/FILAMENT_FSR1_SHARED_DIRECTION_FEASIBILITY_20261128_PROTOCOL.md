# FSR1 shared-direction training-feasibility diagnostic

Status: **post hoc diagnostic protocol; training-loss fields only.** This
analysis reuses the frozen candidate pool from the completed random feasible
direction screen. It asks whether a single serialized-valid MMLG direction and
sign strictly lowers actual FSR1 training MSE at all three hierarchy cuts.
The diagnostic does not read held-out images or quality metrics and does not
reopen the closed quality configuration.

## Frozen analysis

- Input: `out/fsr1-random-feasible-search-20261128-v3/result.json`.
- Read only `baseline_actual_fsr_training_mse`, the three `mmlg_*` arms'
  `training_losses`, and the recorded `shared_mmlg_choice`.
- Require the three arms to have the same ordered direction/sign candidates,
  exactly 32 candidates each, and the expected 16 serialized-valid direction
  indices with both signs.
- For each candidate pair, compute each cut's relative training-loss change
  `(candidate_mse - baseline_mse) / baseline_mse`.
- A joint-feasibility pass requires strict loss reduction at all three cuts.
  Rank candidates lexicographically by worst per-cut relative change, then by
  mean relative change, then by direction and sign for deterministic ties.
- Record whether the original frozen mean-loss choice is also the minimax
  feasible choice. Do not compare candidate images or inspect held-out metrics.

## Interpretation limits

This is an analysis of already used training views and an already scored
development asset. It can diagnose feasibility within this finite pool; it
cannot establish a new method, asset generalization, or a quality improvement.
The completed held-out gate remains failed. Any new candidate-quality claim
requires a newly frozen asset-level development study and untouched evaluation
assets. The reserved Poly Haven confirmation pool remains unscored.

## Reproduction

Run `python tools/mmtrain/analyze_fsr1_shared_direction_feasibility.py` from
the repository root. The script writes a machine-readable receipt under the
existing ignored `out/fsr1-random-feasible-search-20261128-v3/` directory and
refuses to overwrite a prior receipt.

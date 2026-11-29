# Filament FSR1 feasible-direction direct-search screen - protocol v3

This screen preserves the direct-search selection and quality rules in
[protocol v1](FILAMENT_FSR1_RANDOM_FEASIBLE_SEARCH_20261128_PROTOCOL.md), with
geometry eligibility corrected by the
[serialized-geometry audit](FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_RESULT.md).
The v1 and v2 runner attempts stopped before candidate-loss scoring; their
partial receipts are preserved in their respective `out/` directories. No
held-out image was read in either attempt.

## Frozen serialized-valid candidate set

The geometry-only audit found 32, 32, and 23 valid direction pairs for the
three MMLG cuts, and 26, 16, and 18 valid pairs for the three controls. Use the
first 16 indices of the shared MMLG valid intersection for every MMLG cut.
For each control, use its first 16 valid indices. This gives every
arm exactly 16 pairs (32 signed candidates):

- Shared MMLG direction indices: `0, 1, 2, 3, 5, 6, 8, 9, 11, 12, 13, 14,
  15, 16, 17, 18`. These indices are eligible on all three cuts.
- meshoptimizer, 2,286 faces: `0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14,
  15, 16, 17`.
- meshoptimizer, 5,290 faces: `2, 3, 5, 7, 8, 11, 12, 13, 14, 16, 17, 19,
  20, 27, 28, 29`.
- QEM, 7,934 faces: `0, 2, 4, 10, 11, 12, 13, 14, 16, 19, 21, 22, 25, 26,
  27, 28`.

Eligibility uses the recomputed normal ratio from serialized OBJ coordinates,
which must be `>= 0.20`, exact frozen face lists and locked positions, and
maximum displacement `<= 0.001001`. The pre-serialization ratio in the old
derivative receipt is diagnostic only; the serialized geometry check is
authoritative. The runner verifies the pinned audit receipt and then audits
all 192 candidate geometries before opening any rendered image.

## Training selection and budget

After the geometry audit passes, score actual captured Filament FSR1 outputs
against the original-source 4x-MSAA reference on training views 0-7. Recompute
baseline losses from the matching actual Filament FSR1 baseline outputs. Do
not use CPU surrogate baseline losses.

Choose one shared direction/sign for all three MMLG cuts by minimizing the
equal-weight mean training MSE over cuts and views. Choose each exact-face
control independently by its training MSE. Require strict training-loss
reduction for all three MMLG cuts and all three controls before opening any
held-out image. If any arm fails, stop without reading held-out views 8-11.

Each MMLG cut uses 16 feasible direction pairs, for 48 cut-direction pairs
total. The three independently searched controls also use 48 pairs total. Both
signs are captured for each pair. The direct-search algorithm is established
random feasible-direction search, not a novelty claim.

## Held-out comparison

Only after the six-arm training gate passes, score selected candidates on views
8-11 once against the pinned original-source reference. Report every view and
pooled PSNR, SSIM, LDR-FLIP at 67 pixels/degree, and silhouette XOR. Compare the
shared MMLG candidate with its exact-face meshoptimizer control at 2,286 and
5,290 faces, and the pinned QEM fallback at 7,934 faces. Advance only if at
least two cuts improve PSNR by `>= 0.10 dB` and mean LDR-FLIP by `>= 0.0003`,
with all cuts non-regressing beyond `0.50 dB` PSNR or `0.001` SSIM. A pass
authorizes only a separately frozen fresh-asset development study. It does not
establish novelty, generalization, user preference, full production cost,
hardware-GPU, or mobile performance. Do not score the reserved confirmation
pool.

## Reproduction and provenance

The [runner](run_fsr1_random_feasible_search.py) verifies the pinned source
receipts, audits all 192 serialized geometries before scoring any render, and
then verifies the captured-frame hashes. It does not render or open held-out
images before the six-arm gate. Output is written under
`out/fsr1-random-feasible-search-20261128-v3/`; prior partial attempts are
preserved.

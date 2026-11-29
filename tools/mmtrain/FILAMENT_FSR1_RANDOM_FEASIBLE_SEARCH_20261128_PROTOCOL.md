# Filament FSR1 feasible-direction direct-search screen

Status: **selection rule frozen before candidate-loss scoring**. This is a
retrospective development screen using already captured perturbation images. It
is not an independent confirmation, a novel optimizer claim, or a mobile result.

## Question

Can a one-shot search over legal random perturbations produce an equal-budget
shared-DAG candidate that improves held-out FSR1 image quality over the best
same-face independently searched meshoptimizer/QEM candidate?

The optimizer is a known direct-search baseline: evaluate the `+` and `−`
candidate for each of 32 geometry-prequalified directions, then select the
candidate with lowest training-view FSR1 MSE. No new directions, line-search
multipliers, loss terms, or view exclusions are allowed.

## Frozen candidate selection

- Source: Thingi10K train asset 84736, with the original 10,580-face mesh as
  the full-source reference. Reuse the three shared MMLG cuts at 2,286, 5,290,
  and 7,934 faces and their exact-face controls from the frozen multi-cut
  protocol. The 7,934-face meshoptimizer topology failure remains excluded;
  QEM is its pinned fallback.
- Candidate pool: the 32 direction vectors and their geometry-prequalified
  positive/negative perturbations already pinned in the derivative receipt.
  Each signed candidate must match its pinned OBJ hash, retain the frozen face
  list and locked coordinates, and pass the oriented-normal floor.
- MMLG selection: use one shared direction index and sign for all three cuts.
  Minimize the equal-weight mean of actual Filament FSR1 training MSE over the
  three cuts and views 0–7.
- Control selection: independently minimize actual Filament FSR1 training MSE
  over the same 32 direction indices and signs for each exact-face control,
  using views 0–7 only.
- Budget: 32 direction pairs for each MMLG cut (96 cut-direction pairs total)
  versus 32 pairs for each of the three controls (also 96 total). Each pair
  contains both signed candidates. The shared MMLG direction/sign is identical
  across cuts; controls are fit independently.
- All search losses are computed from the already captured 640x360 Filament
  FSR1 outputs against the pinned full-source 4x-MSAA references. Baseline
  losses are recomputed from the matching captured Filament FSR1 baseline
  outputs, not copied from the prior CPU-surrogate loss. The result is a
  retrospective training-set development analysis; the held-out images have
  not been read during candidate selection.

## Gate and held-out score

Before opening any held-out image, require strict training-MSE reduction for
all three shared MMLG cuts and all three exact-face controls. If any arm fails,
stop and record that no held-out metric was read.

If the training gate passes, score each selected candidate exactly once on
views 8–11 against the original-source 4x-MSAA reference. Report each view and
the pooled PSNR, SSIM, LDR-FLIP at 67 pixels/degree, and silhouette-XOR
fraction. Compare MMLG to the selected exact-face control at each matching face
budget. Advance only if at least two cuts improve PSNR by at least 0.10 dB and
mean LDR-FLIP by at least 0.0003, and the remaining cut is non-regressing
within 0.50 dB PSNR and 0.001 SSIM. Otherwise close this direct-search screen.

A pass would authorize only a fresh, frozen development study on independently
selected assets and camera regions. It would not establish method novelty,
cross-asset generalization, user preference, full production cost, hardware GPU
performance, or mobile performance. The prior candidate captures were produced
on Vulkan llvmpipe software rendering. Do not score the reserved 30-model
confirmation pool from this screen.

## Reproduction

The runner
[`run_fsr1_random_feasible_search.py`](run_fsr1_random_feasible_search.py)
validates the frozen receipt hashes, candidate OBJ hashes, geometry checks,
camera manifests, and captured frame hashes. It writes a machine-readable
receipt under `out/fsr1-random-feasible-search-20261128/` and refuses to
overwrite prior results. It does not run an image viewer.

# Filament FSR1 geometry-feasible step diagnostic

Status: **frozen before candidate capture**. This is a training-only optimizer
feasibility diagnostic, not a quality comparison or contribution claim.

## Decision question

Did the frozen multi-cut secant proposal fail its exact-face controls because
the four allowed step multipliers stopped too early, or because its direction
does not lower the FSR1 training objective under the geometry constraints?

The proposal direction and preconditioner remain byte-for-byte those of the
[closed one-step study](FILAMENT_FSR1_MULTICUT_SECANT_OPTIMIZER_20261128_PROTOCOL.md).
For each arm, find the largest scalar in `[0, 1]` that preserves the existing
`0.20` oriented-normal-ratio floor on the serialized geometry. Evaluate this
geometry-only maximum and the fixed fractions `1/2` and `1/4` of it. The MMLG
arm uses one shared global position field across all three cuts; each exact-face
control is updated independently. No gradient, direction, face budget,
regularizer, loss, or method parameter may be changed.

## Frozen inputs and evaluation

- Reuse Thingi10K train asset 84736 and the exact geometry, cuts, boundaries,
  direction pool, derivatives, original full-source reference, camera ring,
  and software renderer pinned by the closed study.
- The derivative receipt must remain bound to its original protocol,
  preflight, and renderer-runner hashes. The diagnostic runner and this
  protocol are recorded by hash in the output receipt.
- The objective is the same mean CPU FSR1 MSE over training views 0–7 for the
  MMLG pooled cuts and each matching exact-face control. Read only those eight
  target images and candidate input frames for loss calculation. Do not score,
  inspect, or summarize views 8–11.
- For each candidate, serialize positions using the existing nine-significant-
  digit OBJ writer, then check exact face indices, locked coordinates,
  source boundary, duplicate faces, the `0.012` total displacement cap, and
  minimum oriented-normal ratio `>= 0.20` after serialization.
- Determine the maximum legal scalar by 50 bisection iterations on geometry
  only, after scanning 1,024 evenly spaced scalars from zero to one to find the
  first infeasible interval. This avoids assuming the normal-ratio constraint
  stays monotone over the entire step. Run this before rendering any candidate.
  Reject a candidate if the largest serialized legal scalar is zero.
- Capture each eligible scale with the same Vulkan software-renderer input
  path and frozen cameras. Keep raw frames and per-view training losses. No
  held-out references or metrics are read.

## Interpretation rule

An arm has a **training-feasible descent** only if at least one of its three
fixed geometry-safe scales passes every structural check and has strictly
lower training MSE than its frozen baseline receipt. If any MMLG cut or any
control has no training-feasible descent, this diagnostic does not authorize
held-out scoring or a fresh-asset study. If all six arms have one, the result
only shows that the previous four-point scale schedule was too coarse for this
asset; it authorizes a separately frozen fresh-asset development experiment,
not a contribution claim.

The reused asset and views make this a feasibility check only. Training loss
is not held-out quality. No PSNR, SSIM, FLIP, silhouette, surface-distance,
hardware-GPU, phone, or user-preference result will be produced. No confirmation
asset will be scored.

## Reproduction

The companion runner is
[`diagnose_fsr1_feasible_step.py`](diagnose_fsr1_feasible_step.py). It writes
its machine-readable result under
`out/fsr1-feasible-step-diagnostic-20261128/` and refuses to overwrite prior
outputs. Run it in the authorized WSL-enabled development context:

```powershell
python tools/mmtrain/diagnose_fsr1_feasible_step.py
```

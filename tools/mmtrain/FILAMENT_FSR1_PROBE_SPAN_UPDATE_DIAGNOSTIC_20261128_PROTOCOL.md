# FSR1 probe-span update diagnostic

Status: **post-hoc development diagnostic, frozen before its candidate captures.**
The update was selected after inspecting the failed two-asset optimizer gate,
and it reuses that gate's derivative probes and training views. Results can only
diagnose the update construction; they are not independent or confirmatory
evidence and cannot authorize held-out quality scoring.

## Decision question

Does keeping the optimizer update inside the already measured direction span
remove the training-descent failure seen when the secant sketch is multiplied
by a graph Laplacian after estimation? The earlier proposal used graph-smoothed
directions `d_i`, formed `q = mean(predicted_derivative_i * d_i)`, then applied
`-A q`, where `A = I + 4L`. The post-hoc audit found 49% to 80% of that update's
norm outside the span of the 32 tested directions. This diagnostic tests
`-q` directly, which remains in that measured span. It does not test a new
research contribution.

## Frozen procedure

- Use the same five exact-face arms, source references, base captures, camera
  manifests, CPU FSR1 objective, renderer binary, and training views 0 to 7 as
  the completed two-asset optimizer feasibility study.
- Reuse only the 32 predicted training derivatives and serialized-valid
  directions in the hash-pinned derivative receipt. No held-out derivative or
  image is read.
- For each arm, form `q = mean(predicted_derivative_i * d_i)`, set `step = -q`,
  and scale once so its maximum vertex displacement is 0.002 source radii.
  Try the existing multipliers `1, 1/2, 1/4, 1/8` in order; accept the first
  strict CPU FSR1 training-MSE decrease.
- Serialize and re-read every candidate. Preserve face indices and locked
  positions exactly, per-step and cumulative displacement caps, and the
  oriented face-normal ratio floor of 0.20. Do not capture an ineligible mesh.
- Require all five arms to find a legal strict training decrease to pass this
  diagnostic gate. On failure, stop with no held-out quality scoring.

The diagnostic intentionally uses the same training views and probe receipt
that informed its design. Even a pass only motivates a newly frozen,
independent-probe development gate. Quality metrics remain unavailable until a
new optimizer passes that gate and a separate fresh-camera protocol is frozen.
The two assets remain development assets; no mobile or hardware-GPU claim is
in scope.

## Artifacts

The runner is
[`diagnose_fsr1_probe_span_update.py`](diagnose_fsr1_probe_span_update.py).
Its machine receipt is
[`filament_fsr1_probe_span_update_diagnostic_20261128.json`](filament_fsr1_probe_span_update_diagnostic_20261128.json),
and candidate captures are retained under the ignored local
`out/fsr1-probe-span-update-diagnostic-20261128/` directory.

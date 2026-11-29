# Contour-priority QEM: current implementation preflight

Date: 2026-11-28. This is a small development-only reproduction of the frozen
64-view contour-frequency priority (`lambda = 1`) against plain progressive
QEM. It is not a held-out test or a method acceptance result.

## Protocol

For each source mesh, vertex importance is the fraction of 64 Fibonacci-sphere
directions for which the vertex touches an apparent contour edge. The contour
arm multiplies the QEM queue cost by `1 + max(endpoint importance)`; the
surviving endpoint inherits the larger importance. Both arms use the same
placement candidates, legality checks, locked source boundary and exact face
budget. Each mesh is scored in 12 fixed directions at orthographic scales 1.0
and 0.55, using a 192 x 192 CPU flat-shaded renderer, four coverage samples
per pixel and a fixed light. PSNR and SSIM are higher-is-better; FLIP and
silhouette XOR are lower-is-better.

The convenience sample contains the three Poly Haven reference OBJ files
available in the local matched-face development directory. It was selected
for reproducibility, not randomly sampled. No untouched confirmation assets
were opened. Complete source, implementation and per-view hashes and scores
are in the [machine-readable receipt](CONTOUR_PRIORITY_QEM_POLYHAVEN_PREFLIGHT_20261128.json).

## Result

| Asset | Faces, source -> target | Mean PSNR delta at 0.55 / 1.0 (dB) | Mean FLIP delta at 0.55 / 1.0 | Mean silhouette XOR delta at 0.55 / 1.0 |
|---|---:|---:|---:|---:|
| crystalline_iceplant | 13,094 -> 6,546 | +0.146 / +0.219 | +0.0000017 / +0.0000019 | -0.0000023 / -0.0000068 |
| food_apple_01 | 7,012 -> 3,506 | -0.160 / -0.113 | +0.0000699 / +0.0003163 | +0.0000045 / +0.0000090 |
| rock_09 | 12,416 -> 6,208 | +0.023 / +0.153 | -0.0000074 / -0.0000721 | -0.0000023 / -0.0000181 |
| Equal asset mean | — | +0.003 / +0.086 | +0.000028 / +0.000082 | 0.0000000 / -0.0000053 |

Both arms hit the exact target on all three assets. The topology audit passed
and directed source boundary edges were preserved (2,298 for the ice plant;
the other two inputs were closed). The absolute FLIP deltas are small, but the
mean direction is worse at both scales and the apple regresses across the
reported image metrics. This does not establish a reliable quality gain or
pass the development gate. It does not justify moving to the confirmation
pool or claiming novelty.

## Implementation note

The current `ProgressiveQEM` had been simplified since the earlier seven-asset
screen and no longer invoked the `placement_costs` and `accept(entry)` hooks
that the contour subclass expected. The initial local smoke run therefore
produced identical geometry in both arms and was discarded. This preflight
adds default-neutral `edge_priority` and `accept(keep, remove)` hooks and uses
them in the current queue and collapse paths. The old seven-asset receipt was
produced against an earlier base revision whose hooks were active
(`de219491f8fb366bfcadb860795a3cc9058eca09`); it remains a separate historical
result, not pooled with this reimplementation.

## Limits and next step

This uses CPU flat-shaded images, not hardware rasterization, MSAA/SMAA,
temporal reconstruction or a phone. It samples only three convenient
development assets and has no meshoptimizer comparison in this run. A broader
screen should be scheduled only under a frozen asset list and matched strong
baselines; current evidence does not support spending the confirmation set on
this heuristic.

The two local scripts compile with `py_compile`; the Python regression suite
passes all **116 tests**; and `git diff --check` passes. No C++ or renderer
changes were made for this experiment.

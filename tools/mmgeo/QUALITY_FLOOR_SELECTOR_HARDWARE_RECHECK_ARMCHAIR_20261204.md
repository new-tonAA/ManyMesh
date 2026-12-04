# Quality-floor selector hardware recheck: Chinese armchair

> **Superseded measurement.** The original receipt compared a zero-normal
> source/control against a lit render and therefore overstated the control by
> 11.34 dB. Do not use the numbers below as a valid quality comparison. The
> corrected normal-parity comparison is recorded in
> [NODE_QUALITY_FRONTIER_PREFLIGHT_20261204.md](NODE_QUALITY_FRONTIER_PREFLIGHT_20261204.md)
> and its pinned receipt.

Date: 2026-12-04

## Historical decision (invalid quality protocol)

The executable selector can materialize a legal cut, but this historical run
used a zero-normal source/control and is not evidence about the image-quality
frontier. Its proxy configuration is closed; it is not a SIGGRAPH method or a
reason to add another branch.

## Frozen inputs and procedure

- Graph: `out/selector-chinese-armchair-20261205/lod_graph.json`, with its
  stored single-parent hierarchy and legal boundaries unchanged.
- Selection: `select_quality_cost_cut.py` using projected accumulated error and
  triangle cost. It evaluated 49 scalar thresholds and chose 1,333 triangles.
- The selected node IDs were exported by
  [`export_selected_cut_ply.py`](export_selected_cut_ply.py); no `.mmb` or
  renderer code was changed.
- Hardware: three fixed views, 256x256 grayscale MSAA4, 3 batches of 16
  timestamped frames, Intel Iris Xe/D3D12. The first candidate is the source
  reference; this is a development calibration, not held-out evidence.

## Hardware result

| candidate | faces | p50 GPU ms | mean PSNR | mean SSIM | mean LDR-FLIP | mean silhouette XOR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| selector cut | 1,333 | 0.133776 | 40.9106 dB | 0.992921 | 0.002342 | 0.002563 |
| meshoptimizer | 1,337 | **0.126302** | **52.2462 dB** | **0.999149** | **0.000878** | **0.000483** |

These values are retained only to make the old receipt auditable. Because the
source and control normals were zero, they must not be compared with the lit
normal-parity renders used by the current gate.

## Limits and next gate

This screen used one reused development asset, three views, a projected-error
proxy, and an offscreen mesh pass. Its normal mismatch also invalidates the
reported image-quality deltas. It does not supply measured per-node image
receipts, complete-frame timing, a phone result, or held-out generalization.
The next valid version must feed measured per-view quality and complete-cost
receipts into the same legal-cut solver on untouched development assets. If
that measured selector cannot produce a cheaper cut at the declared quality
floor, the sole active performance line closes as a negative-result study.

Receipts: `quality_cost_cut_recheck.json`,
`quality_cost_cut_recheck.ply.json`, and
`quality_cost_cut_recheck_hardware.json` under
`out/selector-chinese-armchair-20261205/`.

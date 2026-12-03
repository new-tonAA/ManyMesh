# Multi-view quality-floor selector — 2026-12-04

## Decision question

Can the active cost-aware cut line prevent a view-specific quality failure
instead of hiding it in an average? The new mechanism keeps the official
single-parent hierarchy and all legal boundaries fixed. A node is admissible
only when its measured quality loss is below a declared floor in **every**
calibration view; among legal cuts that satisfy those floors, the dynamic
program minimizes the injected complete-cost receipt.

This is a selection mechanism, not a quality or performance result. It is
distinct from the previous scalar projected-error threshold and triangle-cost
proxy, which are closed by the [hardware control](HARDWARE_QUALITY_COST_CURVE_20261204.md).
It is a conservative control mechanism, not a novelty claim by itself; any
paper claim would have to come from a new legal hierarchy/cost construction
that wins against stock meshoptimizer.

## Interface

`tools/mmgeo/select_quality_cost_cut.py` accepts the following quality receipt:

```json
{
  "views": {
    "front": {"0": 0.2, "1": 0.4},
    "grazing": {"0": 0.8, "1": 0.3}
  },
  "floors": {"front": 1.0, "grazing": 1.0}
}
```

The optional `--quality-floor-json` overrides embedded floors. The cost JSON
still supplies one measured cost per node, so a future receipt can use vertex
bandwidth, tile/binning work, bytes, or complete GPU frame time without
changing the solver. The output records both stored and selected per-view
maxima and the selected legal cut.

## Verification

```sh
python tools/mmgeo/test_select_quality_cost_cut.py
python -m py_compile tools/mmgeo/select_quality_cost_cut.py
python tools/mmgeo/select_quality_cost_cut.py \
  out/target-budget-oracle-20261116/pirate-g8/lod_graph.json \
  --output out/quality-cost-selector-recheck.json
```

The smoke test passed 2/2 cases. It checks that a parent whose mean would look
acceptable but whose grazing-view loss exceeds the floor is rejected, and that
the legacy scalar mode still reproduces the stored 2,756-triangle cut on the
pirate graph. The scalar recheck evaluated 92 thresholds and matched the saved
selection.

## Evidence status

No measured multi-view quality or hardware-cost receipt has been supplied yet,
so this does **not** pass the SIGGRAPH gate. The next real screen must freeze
views, LDR-FLIP/silhouette/SSIM/topology margins, and complete GPU-cost
measurements on untouched assets. If no legal cut is cheaper than stock while
meeting every view floor, this single active performance line closes.

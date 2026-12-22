# Frozen static selector on independent Lucy stages, 2026-12-22

**Decision.** The frozen static exchange selection rule (12 fixed icosahedral
rendered directions, relative normal penalty 0.01, no tuning on this asset) was
run on the independent Stanford Lucy model (`third_party/models/lucy/lucy.obj`,
16,723 vertices, 33,446 faces, closed, boundary 0) using a 17-snapshot grid
(step 1,044 faces; 5 degenerate pillows removed across snapshots) and a
five-stage path (grid indices 1, 3, 5, 8, 10, 12; merged operation counts
693-1,093). Across 40 budget-view cells it gives 27 strict SSE wins, 23 at
<=95% SSE, SSIM 22, FLIP 33, XOR 34, surface distance 32, surface normal 24 and
14 all-check cells. At the two highest-budget stages the rule transfers:
targets 31,358 faces (93.8% of source) and 29,270 faces (87.5%) pass all six
checks (both sampled and continuous surface requirements) on 7/8 and 6/8 views
with 8/8 and 7/8 strict SSE wins. At lower targets (26,660, 24,050 and 21,962
faces) transfer degrades to 1, 0 and 0 all-check views. This is partial
transfer of the frozen rule to a new, larger independent asset, strongest in
the upper-budget regime consistent with Monkey.

## Per-stage results (8 diagonal views each)

| Stage (grid) | Fine -> coarse faces | Target faces | Ops | Strict SSE | <=95% SSE | SSIM | FLIP | XOR | Distance | Normal | All checks |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1-3 | 32,402 -> 30,314 | 31,358 | 693 | 8 | 8 | 7 | 8 | 8 | 8 | 8 | **7** |
| 3-5 | 30,314 -> 28,226 | 29,270 | 748 | 7 | 5 | 7 | 7 | 8 | 8 | 8 | **6** |
| 5-8 | 28,226 -> 25,094 | 26,660 | 1,093 | 4 | 3 | 2 | 7 | 6 | 8 | 8 | 1 |
| 8-10 | 25,094 -> 23,006 | 24,050 | 840 | 5 | 4 | 3 | 7 | 8 | 8 | 0 | 0 |
| 10-12 | 23,006 -> 20,916 | 21,962 | 771 | 3 | 3 | 3 | 4 | 4 | 0 | 0 | 0 |
| **Total (40 cells)** | | | | **27** | **23** | **22** | **33** | **34** | **32** | **24** | **14** |

All selected meshes reached the exact target face count and passed the source
boundary audit. Distance and normal require both sampled and continuous surface
statistics to hold, so the pass counts on stages 1-3 and 3-5 hold under both
metric definitions.

## Construction notes

- All 17 meshoptimizer v1.3 `LockBorder` snapshots reached their target counts
  after repairing 5 two-face reversed-orientation pillows (as on Monkey and the
  repository assets).
- The raw component decomposition contained neutral and increasing parts;
  applying the Monkey-protocol merge rule (pair each non-reducing part with a
  distinct positive reducer by shared vertices, centroid distance and id, sides
  at most 128 faces) produced strictly positive-savings merged groups for every
  chosen stage.
- The stock comparator was a fresh meshoptimizer snapshot at the exact target
  face count; no pillow extra was needed on these five targets.

## Scope and limits

Single independent geometry-only asset (the Stanford Lucy mesh), 48x48
four-sample CPU rasterization, eight oblique views, both sampled and continuous
surface statistics required, deterministic three-point quadrature. The static
rule's weights were frozen on Monkey and not retuned here. No uncertainty
interval, hardware timing, texture/material channel, complete-frame cost, or
novelty claim. Runtime was 612.1 s in pure Python because caches cover about
40,000 faces per direction. Receipt: `out/endpoint-lucy-20261222.json`
(create-only). Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_lucy_selection.py
```

# Normal-penalty weight scan on welded PolyHaven assets, 2026-12-22

**Decision.** Scanning the relative normal-penalty weight `lambda_N` in
{0.01, 0.03, 0.1, 0.3} for the frozen static exchange selector on the three
welded PolyHaven assets (croissant, sweet_potato, carved_wooden_elephant;
120 budget-view cells) shows that heavier normal regularization does not
increase joint gate passes. All-check totals are 14, 14, 7 and 9; surface
distance passes are 56, 56, 40 and 40; normal passes are 72, 72, 64 and 64;
strict SSE wins are 86, 87, 87 and 92. The frozen weight 0.01 is already at or
near the best joint-pass count, so the surface-check failures on these assets
are not simple under-regularization. Close this weight-scan hypothesis.

## Aggregate results (120 cells)

| lambda_N | Strict SSE | <=95% SSE | SSIM | FLIP | XOR | Distance | Normal | All checks |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.01 | 86 | 72 | 75 | 84 | 90 | 56 | 72 | **14** |
| 0.03 | 87 | 74 | 75 | 83 | 90 | 56 | 72 | **14** |
| 0.1 | 87 | 68 | 76 | 79 | 92 | 40 | 64 | 7 |
| 0.3 | 92 | 73 | 74 | 85 | 92 | 40 | 64 | 9 |

Per-asset all-check counts (croissant, sweet_potato, carved_wooden_elephant):
lambda 0.01: 6, 8, 0; 0.03: 6, 8, 0; 0.1: 1, 6, 0; 0.3: 3, 6, 0.

## Scope and limits

Position-welded geometry-only assets, Monkey-pattern stages, 48x48
four-sample CPU rasterizer, eight oblique views, both sampled and continuous
surface statistics required, deterministic three-point quadrature. The weight
values were scanned on this exposed pool; no held-out, hardware, complete-cost
or novelty claim. Receipts (create-only):

- `out/endpoint-welded-weights-croissant-20261222.json` (50.4 s);
- `out/endpoint-welded-weights-sweet_potato-20261222.json` (51.1 s);
- `out/endpoint-welded-weights-carved_wooden_elephant-20261222.json` (57.0 s).

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/scan_endpoint_welded_penalty_weights.py croissant
python -I tools/mmtrain/scan_endpoint_welded_penalty_weights.py sweet_potato
python -I tools/mmtrain/scan_endpoint_welded_penalty_weights.py carved_wooden_elephant
```

# Raster resolution sensitivity on welded assets, 2026-12-22

**Decision.** Re-running the frozen static selector protocol gate at 96x96
(four samples per pixel, same shading, same 12 selection directions and eight
diagonal scoring views) on croissant and sweet_potato (10 eligible budgets)
raises strict view wins and improves some SSE margins but leaves the
budget-gate pass counts essentially unchanged. Croissant: wins 36/40 at 96
versus 32/40 at 48 (per stage 5/7/8/8/8 versus 5/7/7/6/7), sampled gate 1/5
versus 1/5, continuous gate 1/5 versus 2/5. sweet_potato: wins 32/40 versus
28/40 (6/5/6/7/8 versus 1/6/6/7/8), sampled gate 1/5 versus 1/5, continuous
2/5 versus 2/5; the extreme +51.7% pooled regression at 0-2 disappears
(-13.8% at 96). The passing stages shift (croissant 2-4 sampled only at 96;
sweet_potato 11-15 both gates at 96 versus 4-8 both at 48). Low 48x48
four-sample resolution is not the dominant cause of the welded-asset transfer
failures; the binding constraints remain XOR, wins, and sampled or continuous
surface checks.

## Per-stage comparison (48x48 -> 96x96)

| Asset, stage | Target | Wins (48 -> 96) | Pooled SSE % (48 -> 96) | Gate at 96 (S / C) |
|---|---:|---|---|---|
| croissant 0-2 | 1,928 | 5 -> 5 | +13.3 -> -17.5 | fail / fail (wins 5; sampled and continuous distance fail) |
| croissant 2-4 | 1,804 | 7 -> 7 | -15.3 -> -15.4 | **pass** / fail (continuous distance fails at 96) |
| croissant 4-8 | 1,618 | 7 -> 8 | -13.6 -> -10.6 | fail / fail (XOR fails; sampled distance/normal fail at 96) |
| croissant 8-11 | 1,402 | 6 -> 8 | -7.6 -> -11.5 | fail / **pass** (sampled normal fails) |
| croissant 11-15 | 1,184 | 7 -> 8 | -5.3 -> -9.0 | fail / fail (XOR fails) |
| sweet_potato 0-2 | 1,980 | 1 -> 6 | +51.7 -> -13.8 | fail / fail (image check and both surface checks fail) |
| sweet_potato 2-4 | 1,856 | 6 -> 5 | -14.9 -> -12.0 | fail / fail (wins 5; 48 failed on FLIP) |
| sweet_potato 4-8 | 1,670 | 6 -> 6 | -12.5 -> -10.8 | fail / fail (XOR fails; 48 passed both) |
| sweet_potato 8-11 | 1,454 | 7 -> 7 | -10.2 -> -9.4 | fail / **pass** (sampled distance fails) |
| sweet_potato 11-15 | 1,236 | 8 -> 8 | -17.2 -> -13.6 | **pass** / **pass** (48 failed XOR) |

Totals at 96: croissant sampled 1/5, continuous 1/5; sweet_potato sampled 1/5,
continuous 2/5. Totals at 48: croissant 1/5 and 2/5; sweet_potato 1/5 and
2/5. No asset reaches 4/5 under either resolution.

## Scope and limits

Two position-welded geometry-only PolyHaven assets; frozen selector (ico12 +
N 0.01); Monkey-pattern stages; sector-normalized exchange eligibility; same
four subpixel samples per pixel, same headlight shading formula and surface
statistics; 96x96 is four times the pixel count of the frozen 48x48
benchmark. The 96 run reuses the patched module-level sampling and raster
functions of `score_endpoint_refinement`; no held-out, hardware, complete-cost
or novelty claim. Receipts (create-only):

- `out/endpoint-welded-resolution-croissant-r96-20261222.json` (148.2 s);
- `out/endpoint-welded-resolution-sweet_potato-r96-20261222.json` (148.5 s);
- 48x48 baselines: `out/endpoint-welded-protocol-croissant_sweet_potato_carved_wooden_elephant-20261222.json`.

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_welded_resolution.py croissant 96
python -I tools/mmtrain/probe_endpoint_welded_resolution.py sweet_potato 96
```

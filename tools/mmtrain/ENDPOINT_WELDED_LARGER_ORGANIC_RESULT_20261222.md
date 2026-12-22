# Larger welded organic assets under the protocol gate, 2026-12-22

**Decision.** Two larger closed welded PolyHaven assets, yellow_onion (5,444
faces) and long_life_food (4,712 faces), fail to add transfer evidence under
the frozen static selector and sector-normalized eligibility. yellow_onion has
two eligible stages whose selections are worse than stock on pooled SSE (+42.0%
and +15.0%, 4/8 and 3/8 wins), with sampled distance and normal failing; its
other three stages fail the sector check (peaks 45-76). long_life_food has zero
eligible stages: snapshots 10-14 fail audit after pillow repair with repeated
directed edges, snapshots 15-16 with vertex-link failures, and the remaining
stages fail the sector check or the 128-face bound. With these two assets the
welded cohort covers 21 scored assets (plus ceramic_vase_01 with no eligible
stage): 76 of 95 eligible budgets, 608 view cells, 368 strict SSE wins (61%),
and budget-gate passes of 8 sampled, 17 continuous and 6 both; no asset reaches
4/5.

## Results

| Asset | Source faces | Eligible stages | Notes |
|---|---:|---:|---|
| yellow_onion | 5,444 | 2 / 5 | 0-2 target 5,274: pooled +42.0%, 4/8 wins; 2-4 target 4,934: +15.0%, 3/8; 4-8, 8-11, 11-15 sector-fail (1 each) |
| long_life_food | 4,712 | 0 / 5 | snapshots 10-14 repeated directed edge, 15-16 vertex link; 0-2/2-4/4-8 sector-fail 2/1/2 and peak 131/174/157; 8-11 and 11-15 missing snapshots |

Updated cohort totals: the earlier 19-asset totals (74 eligible budgets, 592
cells, 361 strict SSE wins, 8 sampled / 17 continuous / 6 both gate passes) plus
yellow_onion (2 eligible, 16 cells, 7 strict wins, 0 passes) and long_life_food
(0) give 76 eligible budgets, 608 view cells, 368 strict SSE wins (61%), 8
sampled, 17 continuous and 6 both budget-gate passes; per-asset maximum remains
two sampled-gate passes (chinese_screen_panels).

## Scope and limits

Position-welded geometry-only PolyHaven CC0 assets; frozen static selector
(ico12 + N 0.01); Monkey-pattern stage path; 48x48 four-sample CPU rasterizer;
eight oblique views; sampled and continuous surface statistics recorded
separately; snapshot and chosen-mesh audit failures recorded rather than
skipped silently. No held-out, hardware, complete-cost or novelty claim.
Receipt (create-only):
`out/endpoint-welded-protocol-v3-yellow_onion_long_life_food-20261222.json`
(22.8 s). Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_welded_protocol_gate_v3.py yellow_onion long_life_food
```

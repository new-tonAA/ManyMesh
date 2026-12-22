# Expanded welded PolyHaven cohort under the split-metric protocol gate, 2026-12-22

**Decision.** Expanding the position-welded PolyHaven screen to 19 audited
assets (16 new: WoodenTable_01/02, combination_wrench, cross_pein_hammer,
crowbar_01, flathead_screwdriver, bronze_ray_statue, brass_vase_04,
chinese_screen_panels, fancy_picture_frame_01, wooden_cutting_board,
brass_vase_03, chinese_armchair, Drill_01, handsaw_wood, russian_food_cans_01;
plus croissant, sweet_potato and carved_wooden_elephant; ceramic_vase_01 from
the earlier probe remains with no eligible stage) under the frozen static
exchange selector shows that the exchange decomposition itself is often
ineligible and no asset passes the protocol transfer gate. Across 95 stage
slots, 65 budgets are exchange-eligible (30 ineligible, 32%); across 520 view
cells 317 are strict SSE wins (61%); the budget-level protocol gate passes
6 of 65 eligible budgets under the binding sampled-surface statistic, 15 of 65
under the continuous diagnostic and 5 of 65 under both. The maximum per asset
is one passing budget (sampled); none reaches the required four of five.

## Per-asset summary

| Asset | Source faces | Eligible stages | Cells | Strict SSE wins | Sampled gate | Continuous gate | Both |
|---|---:|---:|---:|---:|---:|---:|---:|
| croissant | 1,990 | 5 | 40 | 32 | 1 | 2 | 1 |
| sweet_potato | 2,042 | 5 | 40 | 28 | 1 | 2 | 1 |
| carved_wooden_elephant | 2,752 | 5 | 40 | 26 | 0 | 2 | 0 |
| WoodenTable_01 | 952 | 3 | 24 | 20 | 0 | 1 | 0 |
| WoodenTable_02 | 1,514 | 2 | 16 | 13 | 0 | 1 | 0 |
| combination_wrench | 1,986 | 3 | 24 | 16 | 0 | 1 | 0 |
| cross_pein_hammer | 2,124 | 4 | 32 | 23 | 1 | 1 | 1 |
| crowbar_01 | 2,300 | 5 | 40 | 28 | 1 | 2 | 1 |
| flathead_screwdriver | 2,300 | 3 | 24 | 9 | 0 | 0 | 0 |
| bronze_ray_statue | 1,844 | 4 | 32 | 18 | 0 | 0 | 0 |
| brass_vase_04 | 2,760 | 2 | 16 | 12 | 1 | 1 | 1 |
| chinese_screen_panels | 784 | 4 | 32 | 16 | 1 | 0 | 0 |
| fancy_picture_frame_01 | 938 | 4 | 32 | 1 | 0 | 0 | 0 |
| wooden_cutting_board | 3,520 | 4 | 32 | 17 | 0 | 0 | 0 |
| brass_vase_03 | 2,616 | 2 | 16 | 14 | 0 | 1 | 0 |
| chinese_armchair | 2,675 | 0 | 0 | 0 | 0 | 0 | 0 |
| Drill_01 | 2,926 | 4 | 32 | 15 | 0 | 1 | 0 |
| handsaw_wood | 2,548 | 3 | 24 | 13 | 0 | 0 | 0 |
| russian_food_cans_01 | 1,348 | 3 | 24 | 16 | 0 | 0 | 0 |
| **Total** | | **65 / 95** | **520** | **317** | **6** | **15** | **5** |

`ceramic_vase_01` (10,296 faces) remains ineligible at every stage (peaks
208-421, failed disks 1-5) and was not included in the totals.

## Observations

- **Exchange eligibility is a major limit.** Thirty of 95 stage slots cannot
  be decomposed under the frozen constraints: parts exceed 128 faces on a side
  or patches are not disks with matching rims. `chinese_armchair` has no
  eligible stage; several assets have only 2-4 of 5.
- **The sampled versus continuous surface definitions disagree on budget
  outcomes** (sampled gate 6/65, continuous 15/65, both 5/65). One stage
  (`flathead_screwdriver` 0-2) has zero stock SSE at 48x48 four-sample
  resolution, so the pooled-SSE gate cannot be met there by any mesh that is
  not pixel-identical; `fancy_picture_frame_01` has several stages with
  identical mean render (wins 0).
- **Image advantage is frequent but not sufficient.** Strict SSE wins occur in
  61% of cells, yet budget-level passes are rare and almost always blocked by
  at least one of wins below six, pooled SSE above the 5% margin, SSIM/FLIP/XOR
  or a surface check.
- The frozen static exchange-knapsack candidate remains not cleared; the
  earlier Monkey 5/5 sampled-gate pass remains fixture-specific among exposed
  assets.

## Scope and limits

Position-welded geometry-only PolyHaven CC0 assets; frozen selector (ico12 +
N 0.01); Monkey-pattern stage path; 48x48 four-sample CPU rasterizer; eight
oblique views; sampled cone 20,000-sample and continuous three-point surface
statistics both recorded; zero-stock stages are unpassable by construction at
this resolution. No uncertainty interval, hardware timing, complete-frame
cost, independent licensed confirmation asset, or novelty claim. Receipts
(create-only):

- `out/endpoint-welded-protocol-croissant_sweet_potato_carved_wooden_elephant-20261222.json`
  (153.4 s);
- `out/endpoint-welded-protocol-WoodenTable_01_WoodenTable_02_combination_wrench_cross_pein_hammer_crowbar_01_flathead_screwdriver-20261222.json`
  (140.9 s);
- `out/endpoint-welded-protocol-bronze_ray_statue_brass_vase_04_chinese_screen_panels_fancy_picture_frame_01_wooden_cutting_board-20261222.json`
  (178.0 s);
- `out/endpoint-welded-protocol-brass_vase_03_chinese_armchair_Drill_01_handsaw_wood_russian_food_cans_01-20261222.json`
  (138.6 s).

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_welded_protocol_gate.py croissant sweet_potato carved_wooden_elephant
python -I tools/mmtrain/probe_endpoint_welded_protocol_gate.py WoodenTable_01 WoodenTable_02 combination_wrench cross_pein_hammer crowbar_01 flathead_screwdriver
python -I tools/mmtrain/probe_endpoint_welded_protocol_gate.py bronze_ray_statue brass_vase_04 chinese_screen_panels fancy_picture_frame_01 wooden_cutting_board
python -I tools/mmtrain/probe_endpoint_welded_protocol_gate.py brass_vase_03 chinese_armchair Drill_01 handsaw_wood russian_food_cans_01
```

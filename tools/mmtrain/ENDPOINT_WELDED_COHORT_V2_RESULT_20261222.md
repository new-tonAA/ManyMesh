# Sector-normalized exchange eligibility on the welded PolyHaven cohort, 2026-12-22

**Decision.** Classifying every stage slot of the 16 newly screened welded
PolyHaven assets (80 slots) shows that 51 are valid under both the strict disk
test and the endpoint protocol's sector-normalized rim equality
(`probe_endpoint_fans.valid_group`), 10 are invalid only under the strict disk
test and valid under the sector check (rescued), 15 fail the sector check and
4 exceed the 128-face side bound. The welded pipeline had used the stricter
`pe.analyze` disk test, so 10 valid stage slots were excluded. Re-running the
protocol split-metric gate with sector-normalized eligibility across the nine
assets that had rescued slots (chinese_armchair also in the list) yields 34
eligible budgets (including 9 rescued stages; every selected mesh passes the
strict topology/boundary audit; zero chosen-mesh audit failures) and raises
the combined 19-asset cohort to 74 eligible budgets (of 95 stage slots), 592
view cells, 361 strict SSE wins (61%), and budget-gate passes 8 sampled (was
6), 17 continuous (was 15) and 6 both (was 5). The maximum per asset is two
sampled-gate budgets (chinese_screen_panels 4-8, rescued, and 8-11; no asset
reaches 4/5). The candidate remains not cleared.

## Sector-eligibility classification, 16 newly screened assets (80 slots)

| Category | Slots |
|---|---:|
| valid under strict disk and sector check | 51 |
| valid under sector check only (rescued) | 10 |
| fail sector check | 15 |
| side bound >128 | 4 |

After also generating the target stock snapshot, two clean slots of
chinese_armchair have no valid exact-count stock (0-2, 4-8), leaving 59
eligible budgets among the 16 new assets (15 for the three earlier assets:
croissant, sweet_potato, carved_wooden_elephant), 74 of 95 total.

## Rescued stages scored with the v2 script (9 assets)

- WoodenTable_01 11-15: pooled -40.3%, 8/8 wins, fails a surface/image check.
- WoodenTable_02 0-2: +0.1%, 2/8; 4-8: -23.3%, 7/8, **sampled gate pass**.
- combination_wrench 2-4: +10.3%, 0/8.
- cross_pein_hammer 4-8: -17.9%, 6/8, image check fail.
- flathead_screwdriver 11-15: -27.3%, 8/8, **continuous gate pass**.
- brass_vase_04 4-8: -10.3%, 5/8.
- chinese_screen_panels 4-8: -97.7%, 8/8, **sampled and continuous gate pass**.
- fancy_picture_frame_01 11-15: 0.0%, 0/8 (identical stock render).
- chinese_armchair: still 0 eligible budgets (3 sector-fail, 2 no-stock).

## Combined 19-asset cohort totals (v2 for 9 rescued-stage assets, v1 for the other 10)

| Asset | Eligible | Cells | Strict SSE wins | Sampled gate | Continuous gate | Both |
|---|---:|---:|---:|---:|---:|---:|
| croissant | 5 | 40 | 32 | 1 | 2 | 1 |
| sweet_potato | 5 | 40 | 28 | 1 | 2 | 1 |
| crowbar_01 | 5 | 40 | 28 | 1 | 2 | 1 |
| chinese_screen_panels | 5 | 40 | 24 | 2 | 1 | 1 |
| carved_wooden_elephant | 5 | 40 | 26 | 0 | 2 | 0 |
| WoodenTable_02 | 4 | 32 | 22 | 1 | 1 | 0 |
| cross_pein_hammer | 5 | 40 | 29 | 1 | 1 | 1 |
| brass_vase_04 | 3 | 24 | 17 | 1 | 1 | 1 |
| WoodenTable_01 | 4 | 32 | 28 | 0 | 1 | 0 |
| combination_wrench | 4 | 32 | 16 | 0 | 1 | 0 |
| flathead_screwdriver | 4 | 32 | 17 | 0 | 1 | 0 |
| brass_vase_03 | 2 | 16 | 14 | 0 | 1 | 0 |
| Drill_01 | 4 | 32 | 15 | 0 | 1 | 0 |
| bronze_ray_statue | 4 | 32 | 18 | 0 | 0 | 0 |
| fancy_picture_frame_01 | 5 | 40 | 1 | 0 | 0 | 0 |
| wooden_cutting_board | 4 | 32 | 17 | 0 | 0 | 0 |
| chinese_armchair | 0 | 0 | 0 | 0 | 0 | 0 |
| handsaw_wood | 3 | 24 | 13 | 0 | 0 | 0 |
| russian_food_cans_01 | 3 | 24 | 16 | 0 | 0 | 0 |
| **Total** | **74** | **592** | **361** | **8** | **17** | **6** |

`ceramic_vase_01` remains ineligible at every stage and is not in the totals.
`flathead_screwdriver` 0-2 is an eligible zero-stock stage (stock SSE 0 at
48x48, unpassable by construction).

## Scope and limits

Position-welded geometry-only PolyHaven CC0 assets; frozen static selector
(ico12 + N 0.01); Monkey-pattern stage path; 48x48 four-sample CPU rasterizer;
eight oblique views; sampled and continuous surface statistics recorded
separately; no uncertainty interval, hardware timing, complete-frame cost,
independent licensed confirmation, or novelty claim. Receipts (create-only):

- `out/endpoint-welded-protocol-v2-WoodenTable_01_WoodenTable_02_combination_wrench_cross_pein_hammer_flathead_screwdriver_brass_vase_04_chinese_screen_panels_fancy_picture_frame_01_chinese_armchair-20261222.json`
  (296.9 s);
- the four v1 receipts named in
  [ENDPOINT_WELDED_COHORT_PROTOCOL_RESULT_20261222.md](ENDPOINT_WELDED_COHORT_PROTOCOL_RESULT_20261222.md)
  for the ten assets without rescued stages.

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_welded_protocol_gate_v2.py WoodenTable_01 WoodenTable_02 combination_wrench cross_pein_hammer flathead_screwdriver brass_vase_04 chinese_screen_panels fancy_picture_frame_01 chinese_armchair
```

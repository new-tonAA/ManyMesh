# Larger welded PolyHaven assets and positive-only exchange groups, 2026-12-22

**Decision.** Extending the welded-asset screen to PolyHaven models above
8,000 faces found eight additional audit-eligible assets (ceramic_vase_02/03 at
about 11k faces, ceramic_vase_04 9k (not structurally scored), hand_plane_no4
8.2k, chinese_cabinet 15.7k, WoodenChair_01 20k, strawberry_chocolate_cake
27k, namaqualand_boulder_04 59k). Structural 17-level-grid eligibility and the
frozen static selector under a new positive-only group rule (when a stage has
non-positive-saving parts, use only the positive raw sector-valid parts if the
target saving is reachable; otherwise safely merge and require rim validity of
every merged group) gives: chinese_cabinet 2-4 passes both gates; ceramic_vase_02
2-4 passes the continuous gate only; WoodenChair_01 has two eligible stages that
pass the image checks (pooled -46.0% and -22.0%) but fail the normal check;
namaqualand_boulder_04 (59,066 faces, four eligible stages, 1,457-2,423 groups
per stage) passes no budget gate: pooled SSE changes are +1.3%, +0.7%, +0.1%
and -3.6% with 3-6 of 8 view wins, although its 4-8 stage passes every image
and both surface checks; ceramic_vase_03, strawberry_chocolate_cake and
hand_plane_no4 have no eligible Monkey-path stages under the frozen rules. The
even-savings parity lemma is verified on all 9,162 exchange groups across all
136 snapshot pairs of croissant (zero exceptions).

## Structural eligibility of larger welded assets (17-level grid, Monkey path)

| Asset | Faces | Step | Candidate stages (sector-valid, peak<=128) | Other stages |
|---|---:|---:|---|---|
| ceramic_vase_02 | 11,128 | 346 | 2-4 (peak 117, all positive) | 0-2 peak 193; 4-8 sector-fail 2/peak 500; 8-11 peak 193; 11-15 sector-fail 2/peak 300 |
| ceramic_vase_03 | 11,136 | 348 | none | all five sectors fail (peaks 143-473) |
| hand_plane_no4 | 8,220 | 256 | 8-11 (peak 124, zero-saving part) | 0-2 peak 351; 2-4 peak 267; 4-8 sector-fail 1; 11-15 sector-fail 3 |
| chinese_cabinet | 15,668 | 488 | 0-2 (peak 24), 2-4 (peak 25) | 4-8/8-11/11-15 sector-fail 8/5/22 |
| WoodenChair_01 | 19,992 | 624 | 2-4 (peak 46, zero-saving part), 8-11 (peak 53, min saving -2) | 0-2 peak 323/sector-fail 3; 4-8 sector-fail 8; 11-15 peak 172/sector-fail 2 |
| strawberry_chocolate_cake | 27,054 | 844 | none | snapshots 7-16 fail audit after pillow repair (only 6 valid); 0-2/2-4 sector-fail |
| namaqualand_boulder_04 | 59,066 | 1,844 | 2-4 (peak 29), 4-8 (49), 8-11 (39), 11-15 (51); positive parts reach target saving on all four; zero sector-invalid parts among positives | 0-2 sector-fail 1 |

Naive merging of non-positive boulder parts with reducers created 9-17
sector-invalid merged groups per stage; restricting to positive raw parts
avoids this entirely (all four stages keep exact-savings reachability).

## Scored larger assets (frozen ico12 + N 0.01, v4 positive-only rule)

| Asset, stage | Target | Ops | Pooled SSE | Wins | Image | Sampled D/N | Continuous D/N | Sampled gate | Continuous gate |
|---|---:|---:|---:|---:|---|---|---|---|---|
| chinese_cabinet 0-2 | 15,180 | 331 | -47.7% | 7/8 | pass | fail / fail | pass / fail | fail | fail |
| chinese_cabinet 2-4 | 14,204 | 352 | -5.3% | 6/8 | pass | pass / pass | pass / pass | **pass** | **pass** |
| WoodenChair_01 2-4 | 18,120 | 408 | -46.0% | 5/8 | pass | pass / fail | pass / fail | fail | fail |
| WoodenChair_01 8-11 | 14,064 | 562 | -22.0% | 6/8 | pass | pass / fail | fail / pass | fail | fail |
| ceramic_vase_02 2-4 | 10,090 | 126 | -24.5% | 7/8 | pass | fail / fail | pass / pass | fail | **pass** |
| boulder 2-4 | 53,534 | 1,457 | +1.3% | 3/8 | fail (SSIM, FLIP) | pass / fail | fail / pass | fail | fail |
| boulder 4-8 | 48,002 | 2,423 | +0.7% | 4/8 | pass | pass / pass | pass / pass | fail | fail |
| boulder 8-11 | 41,546 | 2,064 | +0.1% | 4/8 | pass | fail / pass | pass / pass | fail | fail |
| boulder 11-15 | 35,086 | 2,342 | -3.6% | 6/8 | fail (FLIP) | pass / fail | pass / pass | fail | fail |

All nine scored stage outputs passed the strict topology/boundary audit. No
asset reaches four of five budgets (chinese_cabinet passes one of two eligible
stages, ceramic_vase_02 one continuous of one eligible, WoodenChair_01 none of
two, boulder none of four).

## Even-savings parity lemma

For any exchange group with removed patch `a`, added patch `b` and common rim
of length `r`, `3|a| - r = 2 e_a` and `3|b| - r = 2 e_b` give
`|a| = r (mod 2)` and `|b| = r (mod 2)`, hence `|a| - |b|` is even. Verified
exhaustively on croissant: 136 snapshot pairs, 9,162 exchange groups, zero odd
savings and zero parity mismatches (largest removed side 1,108 faces).

## Scope and limits

Position-welded geometry-only PolyHaven assets; frozen selector; Monkey-pattern
stages; sector-normalized eligibility; v4 positive-only rule for stages with
non-positive parts; 48x48 four-sample CPU rasterizer; eight scoring views;
sampled and continuous surface statistics recorded separately. Each larger
asset has at most two eligible Monkey-path stages, so the four-of-five budget
gate cannot be met on these assets by construction. No held-out, hardware,
complete-cost or novelty claim. Receipts (create-only):

- `out/endpoint-welded-protocol-v4-chinese_cabinet-20261222.json` (82.8 s);
- `out/endpoint-welded-protocol-v4-WoodenChair_01-20261222.json` (194.2 s);
- `out/endpoint-welded-protocol-v4-ceramic_vase_02-20261222.json` (25.2 s);
- `out/endpoint-welded-protocol-v4-namaqualand_boulder_04-20261222.json`
  (345.4 s).

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/probe_endpoint_welded_protocol_gate_v4.py chinese_cabinet
python -I tools/mmtrain/probe_endpoint_welded_protocol_gate_v4.py WoodenChair_01
python -I tools/mmtrain/probe_endpoint_welded_protocol_gate_v4.py ceramic_vase_02
python -I tools/mmtrain/probe_endpoint_welded_protocol_gate_v4.py namaqualand_boulder_04
```

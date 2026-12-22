# Repo-fixture bracket feature scan and source-only span rules, 2026-12-22

**Decision.** Extending the span-2/span-4 bracket feature scan to the two
repository fixtures torus (1,152 faces, step 36) and rounded_cube (1,200
faces, step 36) completes a five-asset comparison (with croissant,
sweet_potato, crowbar_01). On rounded_cube all 28 configurations are
exchange-eligible; 12 configurations pass the sampled-surface budget gate at 8
of the 15 target levels (696-1,128 faces), and the oracle even-level ladder
(two grid levels apart: targets at 94%, 88%, ..., 58% of source faces) passes
7 of 7 sampled budgets. The source-only rule "per target choose the span whose
selected mesh maximizes sampled normal consistency to the source" recovers the
oracle sampled-pass count on four of five assets (rounded_cube 8/8 targets
across all 15 levels, torus 3/3, crowbar_01 3/3, sweet_potato 2/2) and 4/6 on
croissant. On the natural even-level seven-budget ladder it gives rounded_cube
7/7 sampled-gate passes (also 7/7 with the continuous-normal variant), but only
croissant 1/7, sweet_potato 2/7, crowbar_01 2/7 and torus 0/7 (torus passing
targets lie at the odd levels 9, 11 and 13: 828, 756 and 684 faces). The
continuous-surface gate remains weak everywhere (rounded_cube 2/7 on the even
ladder). This is an exposed-fixture positive result on rounded_cube, not a
transfer pass, and the candidate remains not cleared.

## Five-asset span-rule comparison

`oracle S/C` counts target levels (of 15) with at least one passing config;
`even` uses levels k = 2, 4, ..., 14; `maxSampNorm all15` counts targets whose
max-sampled-normal span choice passes.

| Asset | Faces / step | Eligible configs | Sampled-pass configs / targets | Oracle S / C | Oracle even S / C | maxSampNorm even S / C | maxSampNorm all15 S / C |
|---|---|---:|---:|---:|---:|---:|---:|
| croissant | 1,990 / 62 | 28 | 6 / 6 | 6 / 10 | 3 / 5 | 1 / 5 | 4 / 8 |
| sweet_potato | 2,042 / 62 | 28 | 3 / 2 | 2 / 6 | 2 / 3 | 2 / 3 | 2 / 5 |
| crowbar_01 | 2,300 / 70 | 26 | 4 / 3 | 3 / 9 | 2 / 5 | 2 / 4 | 3 / 8 |
| rounded_cube | 1,200 / 36 | 28 | 12 / 8 | 8 / 6 | 7 / 4 | **7 / 2** | 8 / 4 |
| torus | 1,152 / 36 | 28 | 3 / 3 | 3 / 3 | 0 / 1 | 0 / 0 | 3 / 2 |

## rounded_cube even-level ladder, max-sampled-normal span choices

| Level k | Target faces | Chosen pair (span) | Ops | Pooled SSE | Wins | Image | Sampled D/N | Continuous D/N | Sampled gate | Continuous gate |
|---:|---:|---|---:|---:|---:|---|---|---|---|---|
| 2 | 1,128 | 0-4 (4) | 29 | -59.8% | 7/8 | pass | pass / pass | fail / pass | **pass** | fail |
| 4 | 1,056 | 3-5 (2) | 24 | -7.3% | 6/8 | pass | pass / pass | fail / pass | **pass** | fail |
| 6 | 984 | 5-7 (2) | 31 | -22.0% | 6/8 | pass | pass / pass | fail / pass | **pass** | fail |
| 8 | 912 | 7-9 (2) | 27 | -10.8% | 6/8 | pass | pass / pass | fail / pass | **pass** | fail |
| 10 | 840 | 8-12 (4) | 64 | -44.2% | 8/8 | pass | pass / pass | pass / pass | **pass** | **pass** |
| 12 | 768 | 10-14 (4) | 65 | -36.6% | 8/8 | pass | pass / pass | fail / pass | **pass** | fail |
| 14 | 696 | 12-16 (4) | 55 | -22.0% | 8/8 | pass | pass / pass | pass / pass | **pass** | **pass** |

All seven sampled-gate passes hold on pooled SSE, view wins, SSIM, FLIP, XOR,
and both sampled surface statistics; the continuous-surface distance check
fails at five of the seven budgets while continuous normal agreement passes in
all seven. At levels 2 and 14 the alternative span choice (1-3 and 13-15)
passes the continuous gate but fails the sampled gate, so the span rule
genuinely selects for the sampled statistic.

Passing target levels: k=14 (696), 12 (768), 10 (840), 9 (876), 8 (912), 6
(984), 4 (1,056), 2 (1,128). The max-sampled-normal span choices on the even
ladder are 0-4 at k=2, 3-5 at k=4, 5-7 at k=6, 7-9 at k=8, 8-12 at k=10, 10-14
at k=12 and 12-16 at k=14, all sampled-gate passes (for example, span-4 12-16
at k=14 gives pooled SSE -22.0% and 8/8 wins). Torus passing targets are 828
(7-11 span 4, pooled -35.3% and 8/8 wins, matching the earlier torus bracket
scan's single pass), 756 (9-13 span 4) and 684 (11-15 span 4), all at odd
levels, so the even-level ladder has oracle 0/7 there.

## Scope and limits

Exposed repository fixtures and three welded PolyHaven assets; frozen selector
(ico12 + N 0.01); sector-normalized exchange eligibility; spans 2 and 4 grid
steps only; 48x48 four-sample CPU rasterizer; eight oblique scoring views;
sampled and continuous surface statistics recorded separately. The
max-sampled-normal rule and the even-level ladder were examined after earlier
span-rule analyses on the exposed assets; rounded_cube's 7/7 is therefore an
exposed-fixture development result, not held-out confirmation. No hardware,
complete-cost or novelty claim. Receipts (create-only):

- `out/endpoint-bracket-features-repo-rounded_cube-20261222.json` (351.0 s);
- `out/endpoint-bracket-features-repo-torus-20261222.json` (250.3 s);
- the three welded feature receipts named in
  [ENDPOINT_BRACKET_FEATURES_RESULT_20261222.md](ENDPOINT_BRACKET_FEATURES_RESULT_20261222.md).

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/scan_endpoint_bracket_features_repo.py rounded_cube
python -I tools/mmtrain/scan_endpoint_bracket_features_repo.py torus
```

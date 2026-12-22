# Source-only span selection and bracket ceilings on three welded assets, 2026-12-22

**Decision.** Extending the 28-configuration span-2/span-4 bracket scan with
recorded source-referenced features on croissant, sweet_potato and crowbar_01
(17-level grids; 15 distinct target levels per asset; all eligible configs
audited) shows that the best source-only span rule, "per target choose the span
whose selected mesh has the smallest continuous surface distance to the
source", recovers 5/6 (croissant), 2/2 (sweet_potato) and 2/3 (crowbar_01,
sample out of the rule-discovery assets) of the oracle sampled-gate-passing
targets. Oracle sampled-gate ceilings are 6/15, 2/15 and 3/15 targets
(11/45 in total), however, and simple span-2-only gives 4, 1 and 3 targets
(8/11 of oracle). Other source-only criteria (largest continuous normal
agreement, lowest predicted 12-direction rendered SSE, largest sampled normal,
surface-verified preference) do not do better. Because passing targets are
sparse and their pass/fail outcome depends on stock-relative rendered error not
visible from source geometry alone, no source-only rule evaluated reaches a
five-budget ladder with four of five budgets passing; bracket freedom raises
individual passing targets but is not sufficient by itself for the transfer
gate.

## Recorded features and rule results

Per-configuration features recorded: continuous distance/normal of the selected
mesh to the source (three-point quadrature), sampled 20,000-point distance/
normal to the source, predicted 12-direction rendered SSE relative to the
source, stock and fine 12-direction SSE, group count/sizes/savings, and gate
outcomes. All eligible configs: 28 of 28 (croissant, sweet_potato) and 26 of 28
(crowbar_01; two ineligible).

| Asset | Faces / step | Eligible configs | Sampled-pass configs / targets | Oracle C targets | Span-2 S targets | Span-4 S targets | minContDist pickS / pickC | surface-pref pickS / pickC | maxContNorm S | minPred12 S |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| croissant | 1,990 / 62 | 28 | 6 / 6 | 10 | 4 | 2 | **5** / 8 | 5 / 7 | 3 | 3 |
| sweet_potato | 2,042 / 62 | 28 | 3 / 2 | 6 | 1 | 2 | **2** / 5 | 2 / 5 | 2 | 1 |
| crowbar_01 | 2,300 / 70 | 26 | 4 / 3 | 9 | 3 | 1 | **2** / 8 | 3 / 8 | 2 | 2 |

`surface-pref` prefers options whose sampled surface checks pass (tie: minimum
continuous distance). `pickS`/`pickC` count targets whose chosen config passes
the sampled/continuous budget gate.

## Per-asset observations

- **croissant**: oracle sampled targets 1,866 (span 4), 1,804 (2), 1,680 (2),
  1,370 (2), 1,308 (4), 1,246 (2). minContDist picks five of six (misses 1,866
  by preferring 1-3 over 0-4 because its continuous distance is slightly
  smaller: 7e-6 versus 8e-6, while 1-3 wins only 5/8 views).
- **sweet_potato**: oracle sampled targets 1,422 (8-12, span 4) and 1,670
  (5-7 span 2 and 4-8 span 4); minContDist picks a passing config at both.
- **crowbar_01**: oracle sampled targets 1,600 (9-11, span 2), 1,880 (5-7,
  span 2) and 2,090 (2-4 span 2, 1-5 span 4); minContDist picks 1,880 and
  2,090 correctly but chooses 8-12 at 1,600 (continuous passes, sampled fails).
  Here span-2-only incidentally matches the oracle 3/3.

## Scope and limits

Three position-welded geometry-only PolyHaven assets; frozen selector (ico12 +
N 0.01); sector-normalized exchange eligibility; spans 2 and 4 grid steps only
(larger spans and non-grid targets untested); 48x48 four-sample CPU rasterizer;
eight scoring views; sampled and continuous surface statistics recorded
separately. The minContDist rule was identified on croissant and sweet_potato;
crowbar_01 is the cleanest out-of-sample check and it missed one of three
passing targets. No held-out, hardware, complete-cost or novelty claim.
Receipts (create-only):

- `out/endpoint-bracket-features-croissant-20261222.json` (295.7 s);
- `out/endpoint-bracket-features-sweet_potato-20261222.json` (327.9 s);
- `out/endpoint-bracket-features-crowbar_01-20261222.json` (173.1 s).

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/scan_endpoint_bracket_features.py croissant
python -I tools/mmtrain/scan_endpoint_bracket_features.py sweet_potato
python -I tools/mmtrain/scan_endpoint_bracket_features.py crowbar_01
```

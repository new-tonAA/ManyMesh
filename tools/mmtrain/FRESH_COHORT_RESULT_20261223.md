# Pre-registered fresh PolyHaven CC0 cohort: static exchange gate result, 2026-12-23

**Decision.** The static exchange-knapsack candidate **fails its
pre-registered transfer gate on a fresh PolyHaven CC0 cohort** (protocol
frozen before acquisition and scoring in
[FRESH_COHORT_PROTOCOL_20261223.md](FRESH_COHORT_PROTOCOL_20261223.md)).
Twelve fresh models were recruited by metadata-only rule; four failed
extraction or weld/audit; eight weld-and-audit-passing assets were scored with
the frozen selector, the even-level seven-budget ladder and the source-only
max-sampled-normal span rule. **No asset reaches the asset-pass threshold of
five of seven sampled-binding budgets** (GreenChair_01 3/7 is the maximum;
Sofa_01 2/7; Ottoman_01 and SchoolChair_01 1/7; GothicCommode_01,
BarberShopChair_01 and ammo_box 0/7; anthurium_botany_01 has no eligible
exchange configuration). Transfer clearance required at least four of eight
weld-and-audit-passing assets; the result is **0 of 8; cleared = false**. Under
the pre-registered decision rule the candidate is not cleared on this cohort;
the negative result is recorded without post-hoc modification of the rule.

## Frozen selection and acquisition

- Catalog: PolyHaven models endpoint fetched 2026-12-23, 522 models,
  SHA-256 `a307634a01438a57acd874b76b9c14806de1fa67f04d42dc16504f162913dbb1`.
- Exposure exclusion: 146 slugs (directories under prior
  `out/polyhaven*/assets/` trees plus catalog slugs named in the tracked
  confirmation pool/protocol files).
- Fresh and bounded (800 <= catalog polycount <= 6000): 96 models; ASCII slug
  order; first 12 selected (selection SHA-256
  `8334da5d35636af887ddca0998a5977cdf04ef0c68e3d6a0646d66f390149d95`,
  manifest SHA-256
  `50949a4c78d56438cfaec0e91ef22bd13aac67ea5fc9642f60b450f5dc67bcfc`).
- PolyHaven models are CC0; authors and API checksums are recorded in the
  tracked summary `fresh_cohort_manifest_summary_20261223.json`.

| Selected asset | Extraction / topology | Welded faces | Scoring outcome |
|---|---|---:|---|
| ArmChair_01 | extraction pass, topology audit fail (area) | 5,626 | not scored (weld/audit fail) |
| BarberShopChair_01 | pass | 4,280 | scored |
| GothicCommode_01 | pass | 3,897 | scored |
| GreenChair_01 | pass | 4,213 | scored |
| Ottoman_01 | pass | 4,240 | scored |
| SchoolChair_01 | pass | 5,072 | scored |
| SchoolDesk_01 | extraction pass, topology audit fail (duplicate) | 4,162 | not scored (weld/audit fail) |
| Sofa_01 | pass | 4,101 | scored |
| adjustable_wrench | extraction pass, topology audit fail (area) | 5,390 | not scored (weld/audit fail) |
| ammo_box | pass | 4,382 | scored |
| anthurium_botany_01 | pass | 67,152 | scored (no eligible config) |
| bench_vice_01 | extraction fail (skinned mesh) | - | not scored (extraction fail) |

## Frozen gate results (sampled-binding surface statistic)

Asset passes with at least 5 of 7 even-level budgets; transfer clearance needs
at least 4 of 8 weld-and-audit-passing assets.

| Asset | Faces | Eligible configs /28 | Sampled-pass configs (S / C) | Even-ladder passes S / 7 | Even-ladder passes C / 7 | Oracle even-level sampled ceiling | Asset pass |
|---|---:|---:|---|---:|---:|---:|---|
| BarberShopChair_01 | 4,280 | 3 | 0 / 0 | 0 | 0 | 0 | no |
| GothicCommode_01 | 3,897 | 11 | 0 / 3 | 0 | 1 | 0 | no |
| GreenChair_01 | 4,213 | 14 | 3 / 6 | 3 | 3 | 3 | no |
| Ottoman_01 | 4,240 | 20 | 1 / 3 | 1 | 2 | 1 | no |
| SchoolChair_01 | 5,072 | 9 | 1 / 1 | 1 | 1 | 1 | no |
| Sofa_01 | 4,101 | 21 | 3 / 7 | 2 | 3 | 2 | no |
| ammo_box | 4,382 | 8 | 0 / 2 | 0 | 0 | 0 | no |
| anthurium_botany_01 | 67,152 | 0 | - | 0 | 0 | 0 | no |

The even-ladder source-only span rule reaches the oracle even-level sampled
ceiling on every scored asset (3/7, 2/7, 1/7, 1/7 and 0/7; the ceiling itself
is below the gate everywhere). Seven even-level budgets are absent on some
assets because those bracket pairs are exchange-ineligible or lack a reachable
exact target with a valid stock; missing budgets count as failures.

## Budget-level observations

- Several failed budgets have large pooled SSE reductions but too few strict
  view wins: Ottoman_01 k4 pooled -78.7% with 5/8 wins; GreenChair_01 k2
  pooled -49.1% with 5/8 wins; Sofa_01 k2 pooled +15.1% (6/8 wins).
- Many budgets fail on the sampled surface statistic while all image checks
  pass: for example GreenChair_01 k6 (pooled -16.0%, 6/8, sampled normal fail)
  and k8 (pooled -46.9%, 8/8, sampled normal fail); GothicCommode_01 k6, k8;
  SchoolChair_01 k2 (8/8 wins, sampled normal fail); BarberShopChair_01 k4
  (sampled distance fail); Sofa_01 k8 (both sampled surface checks fail).
- Continuous-surface diagnostics are similarly low (GreenChair_01 3/7, Sofa_01
  3/7, Ottoman_01 2/7, GothicCommode_01 1/7, SchoolChair_01 1/7, others 0/7).

## Protocol amendment (disclosed)

The draft protocol required "even target face count". By the rim parity lemma
savings are always even, so reachable targets have the parity of the source
face count; for odd-F assets (GothicCommode_01 3,897; GreenChair_01 4,213;
Sofa_01 4,101) that requirement excluded every reachable target. The
requirement was removed on 2026-12-23 before the amended scoring runs (all
other rules and the gate unchanged). The seven even-F asset receipts from the
draft run are unaffected because all their targets were even; all eight assets
were rescored with the corrected script so every receipt carries the same
script SHA-256 `bc7e752d861fb747029aa83c0a22820c203123a915130368e49a1b3f882b48ec`;
draft receipts were archived locally outside the tracked tree.

## Scope and limits

Twelve fresh PolyHaven CC0 models disjoint by slug from prior pools (same
vendor family); welded geometry only; frozen static selector (ico12 + N 0.01);
even-level seven-budget ladder with source-only max-sampled-normal span rule;
48x48 four-sample CPU rasterizer; eight oblique scoring views; sampled 20,000-
sample binding surface statistics, continuous three-point quadrature diagnostics
separately. No hardware timing, complete-frame cost, strong-baseline
comparison, or novelty claim. Per-asset scoring wall times 46-1,057 s.

Reproduction from the repository root:

```powershell
python -I tools/mmtrain/fetch_fresh_polyhaven_cohort.py
python -I tools/mmtrain/score_fresh_cohort_bracket.py BarberShopChair_01
python -I tools/mmtrain/analyze_fresh_cohort_gate.py
```

Tracked result files: `fresh_cohort_selection_20261223.json`,
`fresh_cohort_manifest_summary_20261223.json`,
`fresh_cohort_gate_report_20261223.json` (all under `tools/mmtrain/`); raw
receipts and downloads remain under `out/polyhaven-fresh-cohort-20261223/`
and `out/endpoint-fresh-cohort-*-20261223.json` (ignored local files).

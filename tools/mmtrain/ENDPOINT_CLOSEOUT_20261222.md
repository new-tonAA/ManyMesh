# Endpoint exchange-knapsack close-out, 2026-12-22

This note consolidates the work done after
[ENDPOINT_EXCHANGE_SYNTHESIS_20261222.md](ENDPOINT_EXCHANGE_SYNTHESIS_20261222.md).
**Status: the static exchange-knapsack candidate is neither cleared nor
closed; the SIGGRAPH 2027-level algorithm goal is not established.** Positive
development results exist on exposed fixtures, but no transferable rule passes
the budget gate on a held-out cohort, and there is no GPU implementation,
complete-frame cost, strong-baseline comparison, or fresh licensed
confirmation cohort.

## 1. Positive findings

1. **rounded_cube (repository fixture, 1,200 faces).** On the even-level
   seven-budget ladder (grid levels k=2,4,...,14; targets 94% to 58% of source
   in 6.25% steps) the frozen static selector with a source-only span rule
   ("per target choose the span whose selected mesh has the largest sampled
   normal consistency to the source", no scoring-view or stock access) passes
   the **sampled-surface budget gate on 7/7 budgets**: pooled eight-view SSE
   -59.8%, -7.3%, -22.0%, -10.8%, -44.2%, -36.6%, -22.0%; 7-8 of 8 strict wins;
   SSIM, FLIP, XOR and both sampled surface statistics pass. The
   continuous-surface gate passes only 2/7 (continuous distance fails at five
   budgets while continuous normal passes at all seven). Alternative span
   choices at k=2 (1-3) and k=14 (13-15) pass the continuous gate but fail the
   sampled gate.
2. **Monkey (15,744 faces, exposed protocol fixture).** Frozen static
   selector (ico12 + N 0.01) passed the binding sampled-surface budget gate on
   5/5 budgets (continuous diagnostic 3/5).
3. **Lucy (33,446 faces, independent large scan).** Top two stages pass all
   six checks on 7/8 and 6/8 scoring views under both sampled and continuous
   surface definitions (targets 31,358 and 29,270 faces); lower budgets decay
   to 1/0/0 all-check views.
4. **Source-only span rule.** The max-sampled-normal span rule recovers the
   oracle sampled-pass target count on four of five assets across all 15 span-
   2/4 bracket targets: rounded_cube 8/8, torus 3/3, crowbar_01 3/3,
   sweet_potato 2/2; croissant 4/6.
5. **Eligibility and group rules.** Sector-normalized rim validity rescued
   10 of 80 stage slots across 16 welded assets (every chosen mesh still passed
   the strict topology/boundary audit). The v4 positive-only group rule
   (restrict to positive raw sector-valid parts when the target saving is
   reachable) avoids rim-invalid merges: on the 59,066-face boulder, naive
   merging produced 9-17 sector-invalid merged groups per stage, while the
   positive-only subsets kept exact-savings reachability on all four stages.
6. **Larger welded assets (8k-59k faces).** chinese_cabinet 2-4 passes both
   gates (pooled -5.3%, 6/8 wins); ceramic_vase_02 2-4 passes the continuous
   gate only (sampled surface fails); WoodenChair_01 has two eligible stages
   that pass image checks (pooled -46.0% and -22.0%) but fail normals;
   namaqualand_boulder_04 (59,066 faces, 1,457-2,423 groups per stage) passes
   no budget gate and is essentially neutral against stock (pooled +1.3%,
   +0.7%, +0.1%, -3.6%; 3-6 of 8 view wins), though its 4-8 stage passes every
   image and both surface checks.
7. **Theory.** Rim-parity lemma (all group savings even; proved from
   `3t = 2e_i + r` and verified on 9,162 exchange groups over all 136
   snapshot pairs of croissant with zero exceptions), cycle-space
   characterization of boundary-preserving changes, sector-normalized disk
   legality and commuting exchange, exact-savings knapsack, and the relation
   to the seam-lock Euler identity (417 Monkey nodes exact) are recorded in
   [ENDPOINT_EXCHANGE_THEORY_20261222.md](ENDPOINT_EXCHANGE_THEORY_20261222.md).

## 2. Negative results and closed hypotheses

- **Welded PolyHaven cohort.** 22 scored assets (19 from the protocol receipts
  plus yellow_onion and long_life_food; ceramic_vase_01/03, strawberry_
  chocolate_cake, shader_ball and others exchange-ineligible): 76 of 95 stage
  slots eligible, 608 view cells, 368 strict SSE wins (61%); budget-gate
  passes 8 sampled, 17 continuous, 6 both; maximum two sampled passes per
  asset; no asset reaches 4/5. Larger assets under the frozen path have at
  most two eligible stages (boulder four, none passing).
- **Selector hypotheses closed on 2026-12-22:** normal-penalty weight scan
  (lambda 0.01/0.03/0.1/0.3 gives all-check totals 14/14/7/9 of 120);
  iterative direction reweighting (wins 88 -> 71/70 of 120; gates 3/6 -> 2/2
  and 1/2); exact 12-direction portfolio re-ranking (wins 60 vs 57, sampled
  gate 2 vs 2, continuous 4 vs 5); baseline-anchored IRLS hinge selection
  (wins 88 -> 74; 3/6 -> 2/2); surface-verified span preference (no better
  than max-sampled-normal); additive linearization error as primary blocker
  (direction correlations 0.71-0.97, pooled overestimate 1.30-1.64x, exact
  re-ranking no gain); low raster resolution as primary blocker (96x96 raises
  wins 32 -> 36 and 28 -> 32 of 40 on croissant/sweet_potato but sampled gates
  stay 1/5 each and continuous are 1/5 and 2/5 versus 2/5 and 2/5).
- **Oracle bracket ceilings are sparse and stock-relative.** Of 15 grid target
  levels per asset, at most 6/15 (croissant), 2/15 (sweet_potato), 3/15
  (crowbar_01), 8/15 (rounded_cube) and 3/15 (torus) pass under oracle span
  choice; the natural even-level ladder gives 1/7, 2/7, 2/7, 7/7 and 0/7 under
  the max-sampled-normal rule. Passing depends on stock-relative rendered
  outcomes invisible to source-only rules.
- **Metric disagreement.** Sampled and continuous surface statistics disagree
  on many budgets (welded cohort sampled 8 vs continuous 17, both 6;
  rounded_cube even ladder sampled 7/7 vs continuous 2/7; individual stages
  cross in both directions). Every future gate must fix the binding surface
  statistic before scoring; the original protocol states sampled binding,
  with continuous three-point quadrature as a post-hoc diagnostic.

## 3. Proposed next gate (would clear or close the candidate)

No local unexposed cohort remains: the PolyHaven pool is exposed, and the
Thingi10K nominal test split was audited as exposed on 2026-12-19. Recruit a
fresh licensed cohort (at least three closed or lightly bounded assets of
5k-40k faces) and freeze before any candidate score is inspected:

1. Selector: frozen ico12 + N(0.01) static exchange knapsack.
2. Budget ladder and span rule: declared in advance; candidate is the even-
   level exact-budget ladder (every second grid level, 6.25% face steps) with
   the source-only max-sampled-normal span rule.
3. Binding surface statistic: sampled 20,000-point cone distance and normal
   (original protocol); continuous quadrature reported separately.
4. Gate: at least 4 of 5 (or 5 of 7) budgets with pooled eight-view SSE
   <=95% of same-face meshopt v1.3, >=6/8 strict view wins, and no regression
   of mean SSIM, mean gray FLIP, sample XOR, sampled distance and sampled
   normal; exact target faces and strict topology/boundary audit on every
   output.
5. Baselines and costs: attribute-aware meshopt v1.3, QEM, Wild Mesh where
   licensed; complete offline build time and memory; GPU-accelerated selection
   and complete-frame rendering cost; source-level novelty recheck including
   Lambert et al. 2018 (full text access blocked to date).

If the gate fails on the frozen cohort, close the static exchange-knapsack
candidate. Until then it remains a non-cleared lead.

## 4. Scope and limits of the evidence

All runs use the 48x48 four-sample CPU rasterizer unless a higher-resolution
check is named; eight oblique scoring views; position-welded geometry only;
recorded receipts are create-only under `out/`; no held-out confirmation,
hardware timing, complete-frame cost, or novelty claim. Individual result
documents give the per-stage tables and reproduction commands.

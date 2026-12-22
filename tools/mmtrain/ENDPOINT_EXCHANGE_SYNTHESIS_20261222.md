# Exchange-knapsack exact-budget simplification: synthesis (2026-12-22)

This report consolidates the endpoint-exchange line of work from
[ENDPOINT_REFINEMENT_RESULT_20261221.md](ENDPOINT_REFINEMENT_RESULT_20261221.md)
through the transfer probes of 2026-12-22. It states the mechanism, what was
measured, what the evidence supports, what remains unproven, and a proposed
pre-registered next gate. No candidate is cleared.

## 1. Mechanism

1. **Snapshot ladder.** On a source mesh of `F` faces, generate meshoptimizer
   v1.3 position-only `LockBorder` snapshots at nearby exact face counts
   (e.g. `F`, `F - step`, `F - 2*step`, ... down to about `F/2`). Some
   snapshots contain a degenerate two-face reversed-orientation duplicate
   ("pillow"); removing the two pillow faces yields a valid manifold mesh with
   the source boundary. This was observed on Monkey (43/132 snapshots at step
   30), Lucy (5/17), carved_wooden_elephant (3/17), and the repository
   torus/rounded_cube grids (0).
2. **Commuting exchange groups.** Given a fine snapshot `L_i` and a coarse
   snapshot `L_j`, the face-set difference is partitioned into independent
   exchange groups `(a_g, b_g)` (faces removed from `L_i`, faces added from
   `L_j`) closed under shared directed-edge incidence and paired unique-edge
   incidence, each a disk with matching rim and at most 128 faces per side.
   Every subset of a valid stage is legal (boundary and topology audited);
   neutral or face-increasing groups are merged with distinct positive
   reducers by the Monkey-protocol rule. Merging was required on Lucy and the
   welded PolyHaven assets; some assets/stages remain exchange-ineligible
   (ceramic_vase_01: peaks 208-421, failed disks 1-5; rounded_cube 2-4 and
   11-15).
3. **Exact-savings knapsack.** For a target face count `T`, solve the 0-1
   knapsack over group savings `|a_g| - |b_g|` for exact target savings.
   Selectors measured:
   - **In-view rendered linear cost** (runtime view-dependent proxy): additive
     SSE linear terms from `score_endpoint_refinement.deltas` for the current
     view; optionally plus relative geometric penalties.
   - **Static multi-view rendered cost** (view-independent, offline): additive
     rendered-SSE terms averaged over 12 fixed icosahedral view directions
     (disjoint from the scoring cube diagonals), normalized, plus
     `0.01 * N_g/Nmin` (or `0.02` for `D/Dmin + N/Nmin`), where `D` and `N`
     are source-geometry patch costs and `Dmin`, `Nmin` are the exact knapsack
     minima on the stage.
   - A bracket half-width scan (snapshots at `T + Delta`, `T - Delta` with
     saving `Delta`) showed bracket width and target choice strongly affect
     out-of-sample transfer.

## 2. What the evidence shows

### 2.1 View-dependent in-view selection (Monkey, 8 diagonal scoring views)

- Unregularized linear cost beats same-face stock in 40/40 (budget, view)
  cells (mean pooled SSE change -99.5% to -41.2% by budget, strict SSE wins
  40/40, SSIM 40/40, FLIP 40/40, XOR 40/40), but sampled surface checks pass
  in only 17/40 (distance) and 21/40 (normal). Continuous-surface diagnostic:
  distance 12/40, normal 6/40, both 0/40.
- Normalized geometric penalty `lin/max|lin| + 0.5*D/maxD + 0.25*N/maxN`
  (exploratory grid) restores continuous checks: all checks 33/40 (distance
  37, normal 35), SSE 39/40, mean -44.9%; stage-level all checks 8/8, 8/8,
  8/8, 7/8, 2/8. The best per-budget SSE win at 12,792 faces is +0.8% for D-only.
- Stage-relative penalties (no max normalization) `lin/max|lin| + 5*(D/Dmin) +
  0.5*(N/Nmin)` give 32/40 all-check cells (SSE 40/40, normal 40/40, distance
  34/40, mean -44.4%) on Monkey, but 0/40 all-check cells on torus and
  rounded_cube (distance 6/40, normal 20/40; rounded_cube 0-6 mean SSE
  +270.6%).
- Relative sum cap `G <= (1+eps) Gmin` with `G = Dsum/Dmin + Nsum/Nmin` is
  feasible 40/40 for eps 0.05-0.4 and keeps 38-40/40 strict SSE wins but
  passes continuous normal 39-40/40 and distance only 16-17/40; `Gmin` is
  2.39-2.86, so individual D and N minima are not jointly attainable.

### 2.2 Static view-independent selector across assets

- **Monkey** (15,744 faces, 17-snapshot grid at step 492, five midpoints
  15,252-9,348): frozen `ico12 + N(0.01)` passes the original binding
  sampled-surface budget gate on **5/5 budgets** (pooled oblique SSE -54.2%,
  -13.4%, -10.3%, -17.0%, -12.0%; 7/8, 8/8, 7/8, 8/8, 6/8 strict wins; 6-8
  faces exact and boundary-audited); the post-hoc continuous diagnostic passes
  3/5 (continuous normal fails narrowly at 15,252 and 9,348). `DN(0.02)`
  behaves similarly (sampled 5/5, continuous 3/5).
- **Torus and rounded_cube** (1,152/1,200 faces): the frozen rule on wide
  stages gives 21/40 strict SSE wins and 0/40 all-check cells; on
  Monkey-pattern stages 48/64 strict SSE, 45/64 at <=95% SSE and 16/64
  all-check cells (rounded_cube 4-8 and 8-11 pass 7/8 all-check views each;
  two rounded_cube stages are exchange-ineligible).
- **Lucy** (33,446 faces, independent, closed): frozen rule on five stages
  (grid indices 1-3-5-8-10-12; step 1,044; 5 pillows) gives 27/40 strict SSE
  wins, 23/40 at <=95% SSE and 14/40 all-check cells (both surface
  definitions required). Stages 1-3 (target 31,358) and 3-5 (29,270) pass
  7/8 and 6/8 views; lower targets (26,660, 24,050, 21,962) fall to 1, 0, 0.
- **Welded PolyHaven** (exact-position weld): croissant (1,990), sweet_potato
  (2,042), carved_wooden_elephant (2,752; 3 pillows): 120 cells give 86/120
  strict SSE wins, 72/120 at <=95%, SSIM 75, FLIP 84, XOR 90, distance 56,
  normal 72, all-check 14. Under the protocol budget gate with split surface
  metrics: sampled-binding gate 2/15 budgets, continuous gate 6/15, both
  2/15; no asset reaches 4/5. ceramic_vase_01 (10,296) has no eligible stage.
- **Normal-penalty weight scan** on welded assets (lambda_N 0.01, 0.03, 0.1,
  0.3): all-check totals 14, 14, 7, 9 of 120; heavier regularization does not
  raise joint passes.
- **Feasibility sampling** (250 random exact-savings subsets per stage,
  2026-12-22): joint continuous-surface feasibility vs stock is 0/250 on
  torus 0-12 (no sampled subset meets either stock surface check), 1/250 on
  torus 12-16 and rounded_cube 6-7, 10/250 on rounded_cube 0-6, 15/250 on
  rounded_cube 7-16; only one sampled feasible subset improved image SSE
  (rounded_cube 6-7, -11.7%, 7/8 wins). On these assets, surface feasibility
  of the exchange lattice relative to stock is the dominant limit.
- **Coarse Monkey budgets after pillow repair** (six clean stages around
  7,240-4,332 faces, 48 cells): in-view linear selection wins strict SSE in
  41/48 cells but mean change is only -1.05% to -3.46% (<=95% SSE 7/48; all
  checks 19/48); relative penalty gives 37/48, -0.88% to -2.46%, 4/48, 20/48.
  The large upper-half-grid headroom does not reach coarse LOD budgets.
- **Torus bracket width scan** (targets 1,116-828, Delta 18/36/72, 14
  configurations): only target 828 with Delta 72 (fine 900, coarse 756, 59
  groups) passes the budget gate under both surface definitions (pooled SSE
  -35.3%, 8/8 wins); all Delta 18 configurations fail; the other 13 fail
  mostly on wins/pooled SSE. Bracket width and target choice strongly affect
  transfer; a single post-hoc pass is not a rule.

### 2.3 Runtime shape

Per-view selection of one stage rasters the fine snapshot plus added patch
faces (1.09-1.24x one fine snapshot) and a source reference pass (1x), total
2.09-2.77x one snapshot at selection resolution, plus a 2-3 ms Python
knapsack; selections reproduce the archived choices exactly. No GPU
implementation or hardware timing exists.

## 3. Prior-art boundary

- Hoppe (SIGGRAPH 1997): view-dependent refinement of progressive meshes by
  screen-space geometric error and frame-rate regulation, not exact per-view
  face budgets or rendered-error knapsack.
- Lindstrom and Turk (ACM TOG 2000): static greedy edge-collapse sequence
  minimizing RMS rendered luminance over 20 fixed dodecahedral views. The
  static scorer's fixed-view rendered error is close to this; only the
  exact-budget knapsack over the commuting exchange decomposition is
  provisionally distinct.
- Lambert, Benard, Guennebaud (PACMCGIT 2018) and Zhou et al. (2002): view-
  and patch-level directional error metrics; Lambert source blocked in this
  pass.
- No novelty claim. Source-level verification against selective-refinement
  preconditions and image-driven simplification variants remains incomplete.

## 4. What is still missing for a method claim

1. A **transferable selector** that clears the frozen budget gate on at least
   four of five budgets on assets not used for tuning, with the binding surface
   statistic declared before scoring. Current transfer is partial: Monkey 5/5
   sampled (single fixture), Lucy 7/8 and 6/8 views at the top two budgets
   (under both surface definitions), welded PolyHaven 2/15 sampled budgets,
   rounded_cube two middle stages 7/8 views, torus one post-hoc configuration.
2. **Complete cost**: GPU or C++ implementation of the snapshot/lattice build
   and selection, measured offline build time, memory, complete-frame draw
   time against strong baselines (attribute-aware meshopt v1.3, QEM, Wild Mesh
   where applicable) on independent licensed assets.
3. **Held-out confirmation**: an independently licensed asset cohort not used
   for any tuning, scored once with frozen parameters.

## 5. Proposed pre-registered next gate

On three independently licensed assets (not the exposed PolyHaven pool, not
Monkey, Lucy, torus or rounded_cube), freeze and evaluate a single selector
rule (candidate direction: static multi-view rendered cost with a source-
geometry selection criterion; bracket width and penalty weight chosen by a
source-only rule) at five exact budgets between 100% and 50% of source faces:

- exact target faces, strict topology and source-boundary audit on all 15;
- binding surface statistic: sampled 20,000-point Chamfer/normal (original
  protocol); continuous quadrature reported separately;
- gate: at least 4 of 5 budgets with pooled eight-view SSE <=95% of same-face
  meshopt v1.3 and >=6/8 strict view wins, and no regression of SSIM, FLIP,
  XOR, sampled distance, sampled normal;
- report per-asset and aggregate, complete offline build cost, memory, and
  any excluded asset.

If this gate fails, close the static exchange-knapsack candidate.

# Candidate card: exchange-knapsack exact-budget simplification (2026-12-22)

Status: **development measurement, not cleared**. The static form passed the
original sampled-surface endpoint gate on 5/5 Monkey budgets but failed
continuous-surface checks on 2/5 and failed transfer to two other repository
assets. This card records the mechanism, guarantees, prior-art boundary and
the falsification gate a successor would have to pass.

## 1. State and representation

An offline ladder of simplifier snapshots of the source mesh at nearby exact
face counts (pinned meshoptimizer v1.3 position-only `LockBorder` at 17 targets
per range, with degenerate two-face pillows removed when present). Between a
fine snapshot `L_i` and a coarse snapshot `L_j`, the face-set difference is
partitioned into **commuting independent exchange groups** `(a_g, b_g)`: faces
`a_g` present in `L_i` are removed and faces `b_g` present in `L_j` are added.
The partition is the finest one closed under shared directed-edge incidence and
paired unique-edge incidence, and each group is required to be a disk with a
matching rim and at most 128 faces per side. A selection is any subset `S` of
the groups; applying `S` to `L_i` yields a mesh at face count
`|L_i| - sum_{g in S} (|a_g| - |b_g|)`.

## 2. Legal operation

Exact-savings 0-1 knapsack (`score_endpoint_refinement.choose`) over the
groups of one stage, minimizing an additive per-group cost. Two scoring
variants were measured:

- view-dependent (runtime proxy): cost is the current view's additive rendered
  SSE linear term, optionally plus relative geometric penalties;
- static (view-independent): cost is the rendered-SSE linear term averaged over
  12 fixed icosahedral view directions (disjoint from the cube-diagonal scoring
  views), normalized, optionally plus `0.01 * N_g/Nmin` (or `0.02` for
  `D/Dmin + N/Nmin`), where `D`, `N` are source-geometry patch costs and
  `Dmin`, `Nmin` are the stage's exact knapsack minima.

## 3. Claimed invariants and guarantees (proved or checked)

- Every subset of a valid stage group reaches the exact target face count and
  passes `probe_endpoint_refinement.audit` against the source boundary
  (checked on all reported selections; the underlying independence bound is
  proved in the endpoint protocol).
- On the Monkey stream the six-stage lattice reaches every even face count
  from 7,872 to 15,744; with pillow repair the grid extends to 3,942 faces
  (132/132 audited snapshots, 131/131 eligible consecutive transitions).
- The knapsack is exact for the additive cost model; interaction terms were
  measured separately (joint oracle gains over additive were 0.4-5.9% SSE on
  the five Monkey budgets, not included in the selector).

## 4. Strongest prior art and source-checked difference

- Hoppe (SIGGRAPH 1997): view-dependent selective refinement of progressive
  meshes driven by screen-space geometric error and frame-rate regulation, not
  exact per-view face budgets or rendered-error knapsack.
- Lindstrom and Turk (ACM TOG 2000): static greedy edge-collapse sequence with
  RMS rendered-luminance cost over 20 fixed dodecahedral views. Fixed-view
  rendered error driving simplification is occupied; our static scorer uses a
  similar fixed-view idea (12 icosahedral directions).
- Lambert, Benard, Guennebaud (PACMCGIT 2018): direction-evaluable
  view-dependent patch metric (source unavailable in this pass).
- **Provisional difference only:** exact-budget knapsack selection over a
  commuting exchange decomposition (with its legality/reachability contract).
  This has not been verified in full text against selective-refinement
  preconditions or image-driven simplification variants; no novelty claim.

## 5. Strongest baselines and equal-resource comparison

Measured comparator so far: same-face meshoptimizer v1.3 `LockBorder` snapshot
(fresh simplification at the exact target count), scored with 48x48
four-sample CPU rasterization, eight oblique directions, PSNR/SSIM/FLIP/XOR and
geometry statistics. Required before any method claim: attribute-aware
meshoptimizer v1.3, preserve-border QEM, textured-in-the-wild simplification
where inputs permit, and complete build + selection cost (the 12 fixed-view
rendered terms need 12 rasterizations of the source and patch sets per stage;
no GPU timing exists).

## 6. Cheap falsification gate and current evidence

A successor formulation must pass, on **independently licensed assets not used
for tuning**, with frozen parameters:

- at least 4 of 5 budgets with pooled eight-view SSE at least 5% below the
  same-face meshopt control and at least 6/8 view wins;
- no regression of SSIM, FLIP, XOR, sampled surface distance and normal, with
  the binding surface statistic declared before scoring (sampled vs continuous
  quadrature, which currently disagree on 2/5 Monkey budgets);
- exact target faces, strict topology and source-boundary audit.

Current evidence: Monkey static `ico12 + N 0.01` passes the original
sampled-surface gate 5/5 (continuous 3/5); the same frozen rule gives 21/40
strict SSE wins and 0/40 all-check cells on torus and rounded_cube; coarse
Monkey stages (27-46% faces) show only -1% to -3.5% mean gains. The candidate
is therefore **not cleared**; the next action is a transferable selector and
held-out asset preflight, not promotion.

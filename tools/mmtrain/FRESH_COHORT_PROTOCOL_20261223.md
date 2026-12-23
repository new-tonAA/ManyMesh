# Fresh PolyHaven CC0 cohort protocol for the static exchange selector, 2026-12-23

Written and frozen before downloading or scoring any new asset. The purpose
is to test the static exchange-knapsack candidate on a cohort of PolyHaven CC0
models not present in any prior ManyMesh pool. One frozen run; no tuning,
selection or exclusion after scores are seen.

## 1. Cohort recruitment (metadata only)

1. Catalog: PolyHaven public API `https://api.polyhaven.com/assets?t=models`
   fetched 2026-12-23; raw JSON saved and SHA-256 recorded.
2. Exposure exclusion: remove every slug that appears as a directory under any
   `out/polyhaven*/assets/` tree in the workspace, or that matches a catalog
   slug mentioned in the tracked files
   `tools/mmtrain/polyhaven_confirmation_pool_20261125.json` or
   `tools/mmtrain/polyhaven_confirmation_protocol_20261125.json`. The excluded
   set is recorded (146 slugs at freeze time).
3. Source complexity: keep models with catalog `polycount` between 800 and
   6000 inclusive (bounded runtime for the protocol ladder).
4. Ordering: ASCII sort of the remaining slugs; take the first 12 slugs.
5. Acquisition: PolyHaven public API `files/<slug>`, 1k glTF record; download
   `source.gltf` and its external geometry buffer with the API's size and MD5
   checks; extract static geometry to `geometry.obj` using
   `extract_static_gltf_geometry.py`; record SHA-256 of all files. All 12
   assets are reported regardless of extraction or audit outcome; no asset is
   replaced.

License: PolyHaven models are CC0 per current PolyHaven policy; authors are
recorded in the catalog and manifest.

## 2. Geometry preprocessing

Exact-position welding (coordinates rounded to 1e-6, vertex order by first use
in the face stream), endpoint audit (`probe_endpoint_refinement.audit`)
requiring an oriented manifold with boundary; results reported for all 12
assets. No removal from the report.

## 3. Exchange construction (frozen)

- 17-level snapshot grid: targets `F - step*i` for i = 1..16,
  `step = largest even integer <= (F//2)//16`, meshoptimizer v1.3 position-only
  `simplify` with `LockBorder` from source. Degenerate reversed two-face pairs
  ("pillows") are removed from snapshots before auditing (recorded per asset).
- Even-level seven-budget ladder: k = 2, 4, 6, 8, 10, 12, 14 (targets between
  about 94% and 58% of F in 6.25% steps). For each k, two bracket pairs are
  considered: span 2 = (k-1, k+1) and span 4 = (k-2, k+2).
- A pair is eligible iff: no reversed directed face reuse; every component has
  at most 128 faces per side; every group passes sector-normalized rim
  equality (`probe_endpoint_fans.valid_group`). Groups: all raw components when
  all savings are positive; otherwise only the positive raw groups if the
  target saving is reachable from their subset sums; otherwise merged groups
  whose union is sector-valid.
- Frozen selector on each eligible pair: exact-savings 0-1 knapsack with cost
  `normalize(sum over 12 icosahedral directions of additive rendered-SSE
  deltas) + 0.01 * N/Nmin`, where N is the source normal-disagreement patch
  cost and Nmin the knapsack minimum (identical to the 2026-12-22 static
  rule). Target saving: nearest reachable subset sum to half the pair's
  total saving with a valid exact-count stock. (Amendment 2026-12-23, bug fix
  before scoring the odd-face-count assets: the draft required an even target
  face count; by the rim parity lemma reachable targets have the parity of F,
  so odd-F assets have only odd reachable targets. The requirement is removed;
  all other rules and the gate are unchanged. Even-F assets were unaffected
  because all savings are even.)
- Span choice per budget k: among eligible pairs, the one whose selected mesh
  has larger sampled normal consistency to the source (20,000-sample cone,
  seed 20261221); single eligible pair chosen as is; no eligible pair = budget
  failure.

## 4. Scoring and gate (frozen)

- Reference: source mesh. Scoring views: 8 cube-diagonal directions; 48x48
  four-sample headlight rasterizer (frozen ManyMesh benchmark).
- Stock comparator: fresh meshoptimizer v1.3 position-only `LockBorder`
  simplification of the source at the exact target face count (repaired
  pillows; audited).
- Binding surface statistic: sampled-surface (20,000-sample cone) distance and
  normal consistency. Continuous three-point quadrature statistics are
  reported separately as diagnostics only.
- Per-budget gate: pooled 8-view SSE at most 95% of stock; at least 6 of 8
  strict view SSE wins; mean SSIM no worse than stock; mean gray LDR-FLIP no
  worse; total sample XOR no worse; sampled distance no worse; sampled normal
  consistency no worse.
- Asset pass: at least 5 of the 7 even-level budgets pass the sampled gate.
  Transfer clearance: at least half of the weld-and-audit-passing assets pass
  (all 12 assets reported; no exclusions).
- Descriptive reporting: all 28 span-2/4 configs per asset (eligible or not),
  pooled SSE, wins, image and surface checks, oracle ceilings, and continuous
  diagnostics.

## 5. Decision rule

If the transfer clearance criterion is met on this frozen cohort, the static
exchange-knapsack candidate advances to baseline, cost and novelty gates. If
not, the candidate is not cleared on this cohort and the negative result is
recorded without post-hoc modification of the rule.

# Filtered-boundary contour-impact sample screen

Status: **frozen before opening image scores.** This is a development-only
proxy-fidelity test on a previously used mesh. It does not test a complete
simplification sequence, full shaded image quality, or a research contribution.

## Question and rejection rule

On the same authored source mesh and three fixed views used by the earlier
real-candidate screen, does the fixed 16-frequency filtered-silhouette proxy
rank legal collapses when the sample contains geometry-predicted contour
changes? The strongest available comparator is the exact filtered-silhouette
SSE for those same candidates; the original CornerSimplifier priority and a
view-projected displacement score are additional ranking controls. If the
frozen proxy fails any per-view rank or regret threshold below, close this
proxy configuration on this asset. A pass permits only a new, separately
frozen multi-asset full-render feasibility test.

## Frozen inputs and candidate sample

- Reused development asset: Poly Haven `crystalline_iceplant`, original
  13,094-triangle `reference.obj`.
- Source OBJ SHA-256:
  `c9dbd3d248ae5a4f0b62c056f05f4cccfc0c792f344f1f00cb8b9a0d2efdcd49`.
- Initial-state candidate capture SHA-256:
  `d149b241f52093fc118c3728f0da32b6349f688a577e01f51355cfa269dbab04`.
  It contains 21,314 legal directed edge-collapse candidates.
- Candidate selector SHA-256:
  `e985a6a024bfcee212810109a14eca52f6edf94a980b581872fd950d46c0d9e9`.
  It uses only the source positions, face adjacency, view directions, and
  candidate targets. For each candidate, it sums projected displacement of
  the removed/kept vertices to the proposed target over angles 0.2, 1.7, and
  3.4 radians, but only in views where an affected face touches a projected
  front/back or open-boundary contour. It selects the four largest scores
  within each original CornerSimplifier-priority quartile. No image score is
  read by this rule.
- Frozen sample receipt SHA-256:
  `dc6feb1cd38a2e08b6a08ebe786e5866ec7bc78fc7b0fcaa652acf98cb7ecb7c`.
  Candidate IDs, in selection order: `9099, 4108, 9999, 10000, 4932, 1673,
  1674, 9423, 8617, 8618, 13190, 13195, 9961, 9962, 1563, 1564`.
- Geometry audit SHA-256:
  `6a4f7e021378732dd917b0e895f5f3fe80ef11ec6bef72ba57256980117a22d8`.
  Fourteen of 16 candidates pass the pre-image eligibility gate: each removes
  exactly two triangles, preserves the directed boundary, adds no duplicate,
  nonmanifold, orientation-conflict, or degenerate-area faces, and has minimum
  signed normal ratio at least 0.20. The two ineligible candidates remain
  visible in the raw receipt and are excluded from quality ranking. Do not
  replace them. Stop if fewer than 12 eligible candidates remain.

## Frozen rendering, metrics, and gates

- Score the three views at angles 0.2, 1.7, and 3.4 radians with the existing
  orthographic setup, 128-pixel image, 3x supersampling, and Gaussian sigma
  0.9. This is an opaque silhouette proxy, not Filament or PBR rendering.
- Primary proxy: 16-frequency spectral filtered-silhouette SSE. Eight-,
  32-, and 64-frequency results are diagnostics only.
- Exact comparator: direct filtered silhouette SSE for the same geometry-
  eligible candidates. Also report the original CornerSimplifier priority as
  a ranking control. The projected-displacement value is only a frozen sample
  selection rule; it is not a collapse-quality score.
- Per view, require Spearman rho >= 0.60 between the 16-frequency proxy and
  exact SSE, and proxy-selected exact-SSE regret <= 5% versus the exact
  sampled oracle. The proxy choice must be no worse than the lowest-priority
  eligible candidate in at least two of three views.
- Treat the views as correlated diagnostics; do not compute asset-level
  confidence intervals. Report all candidates/views, eligibility, exact
  face counts, per-view rankings and regrets, stage timings, and script/input
  hashes.
- This result cannot establish full-image PSNR, SSIM, LDR-FLIP, preference,
  runtime advantage, or mobile performance. Those require a later frozen test
  against CornerSimplifier/QEM and meshoptimizer at matched face budgets with
  the actual renderer and independently held-out assets/views.

## Reproduction

Run the geometry-only selection and audit before scoring:

```sh
python tools/mmgeo/select_contour_impact_candidates.py \
  out/filtered-boundary-real-pool-preflight-20261129/crystalline_iceplant_candidates.json \
  --out out/filtered-boundary-real-pool-preflight-20261129/contour-impact-sample.json
python tools/mmgeo/audit_filtered_boundary_candidate_pool.py \
  out/filtered-boundary-real-pool-preflight-20261129/crystalline_iceplant_candidates.json \
  --source out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/reference.obj \
  --out out/filtered-boundary-real-pool-preflight-20261129/contour-impact-geometry.json \
  --candidate-ids-json out/filtered-boundary-real-pool-preflight-20261129/contour-impact-sample.json
```

Only after matching the frozen capture/sample hashes and the >=12 eligibility
gate, score and analyze:

```sh
python tools/mmgeo/evaluate_boundary_candidates.py \
  out/filtered-boundary-real-pool-preflight-20261129/crystalline_iceplant_candidates.json \
  --out out/filtered-boundary-real-pool-preflight-20261129/contour-impact-scores.json \
  --size 128 --scale 3 --candidate-ids-json \
  out/filtered-boundary-real-pool-preflight-20261129/contour-impact-sample.json
python tools/mmgeo/analyze_filtered_boundary_candidate_screen.py \
  out/filtered-boundary-real-pool-preflight-20261129/contour-impact-scores.json \
  out/filtered-boundary-real-pool-preflight-20261129/contour-impact-geometry.json \
  --out out/filtered-boundary-real-pool-preflight-20261129/contour-impact-analysis.json
```

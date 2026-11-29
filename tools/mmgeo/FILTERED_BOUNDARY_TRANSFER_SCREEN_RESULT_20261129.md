# Filtered-boundary proxy transfer screen

Status: **failed the frozen transfer-feasibility gate**. The fixed one-collapse
proxy and geometry-only sample rule did not produce informative silhouette
rankings on enough of the frozen assets. No full-image quality comparison or
simplification gain was measured.

## Frozen screen and eligibility

The study used all 18 CC0 Poly Haven sources pinned in the
[protocol](FILTERED_BOUNDARY_TRANSFER_SCREEN_PROTOCOL_20261129.md). Each asset
was scored at three fixed orthographic views. A geometry-only selector sampled
16 initial Corner collapses, stratified across original priority quartiles and
ordered by projected contour impact. Before image scoring, all candidates were
audited for exact two-face removal, boundary preservation, topology changes,
degenerate faces, and a signed normal-ratio floor of 0.20.

All 18 source hashes and face counts matched the frozen manifest. Every asset
retained at least 12 of 16 candidates after the geometry gate, so all 18
proceeded to scoring. The number of eligible candidates was:

| Asset | Eligible / 16 | Informative views / 3 |
|---|---:|---:|
| Megaphone_01 | 16 | 0 |
| Ottoman_01 | 16 | 0 |
| SchoolChair_01 | 16 | 0 |
| Sofa_01 | 14 | 0 |
| antique_ceramic_vase_01 | 16 | 0 |
| brass_vase_01 | 12 | 0 |
| bronze_shark_statue | 16 | 2 |
| bronze_whale_statue | 12 | 0 |
| bull_head | 12 | 0 |
| concrete_cat_statue | 16 | 1 |
| drain_cleaner | 16 | 2 |
| dustpan | 12 | 0 |
| food_pears_asian_01 | 16 | 0 |
| lemon | 16 | 0 |
| moon_rock_02 | 12 | 2 |
| moon_rock_03 | 14 | 2 |
| moon_rock_05 | 14 | 0 |
| moon_rock_06 | 16 | 1 |

An informative view was defined before scoring as having at least four
distinct exact filtered-silhouette SSE values among eligible candidates. Only
10 of 54 asset/view pairs were informative, and only 4 of 18 assets had at
least two informative views. The gate required 12 informative assets, so the
overall result fails.

## Ranking result on the informative views

On the 10 informative views, the 16-frequency proxy matched the exact sampled
oracle in all 10: Spearman rho was 1.0 and exact-SSE regret was 0%. Across all
assets, the proxy choice was no worse than the original Corner-priority choice
in at least two views for 18/18 assets. Most of these ties occurred in views
where candidate errors had no useful variation; they do not demonstrate a
quality advantage.

This is a mixed feasibility signal: the spectral representation ranks the
tested exact filtered-silhouette objective perfectly when this sample creates
enough measurable variation, but this selection rule produces informative
variation on too few assets to justify a broader geometry-quality study. Close
this proxy plus sampler configuration. Do not progress to full-image scoring,
the confirmation pool, mobile testing, or a novelty claim based on this result.

## Limits and next decision

The loss is opaque orthographic silhouette coverage at 128x128 with 3x
supersampling and Gaussian sigma 0.9. It excludes depth, color, material,
lighting, MSAA, FSR1, temporal behavior, full sequences of collapses, and
rendering or update cost. Assets are reused development models, not an
independent confirmation cohort. No conclusion about general simplification
quality follows.

The next experiment must introduce a distinct geometry-only mechanism that
creates useful legal contour variation across a broad frozen cohort, or close
this filtered-boundary direction. It must be selected before image scoring and
must ultimately face full-image Corner/QEM and meshoptimizer controls at equal
face budgets. Do not make repeated candidate-sampler variants on these same
18 assets.

## Reproduction and provenance

The per-asset candidate, sample, geometry-audit, and score files are on the
D-drive WSL filesystem under
`/root/ManyMesh-build/filtered-boundary-transfer-20261129/`. The compact
[geometry preflight](../../out/filtered-boundary-transfer-20261129/preflight.json)
SHA-256 is
`970215e25323ef649e1296fc5be1a7e8a3b7d53e0ccfaf75ade5d822a23c726c`; the
[machine-readable result](../../out/filtered-boundary-transfer-20261129/transfer_result.json)
SHA-256 is
`1d52038ff569a54ef183760d2037d51f566230969d2a5486f258de18ef570eae`.

The WSL metrics environment was verified after the run; the version-field
omission from the compact receipts is documented in the
[execution amendment](FILTERED_BOUNDARY_TRANSFER_SCREEN_EXECUTION_AMENDMENT_20261129.md).

- Frozen protocol SHA-256:
  `6c45ecc7168ba4c2bf08ae70b11688c0d838105598ad49e1779fad34559d7ed1`.
- Staged runner SHA-256:
  `f191c5e4ec514adc7c0f9d97a1be2ed81f7ffbb5e5a5386b73a8b1ae852efde6`.
- Candidate sampler SHA-256:
  `e985a6a024bfcee212810109a14eca52f6edf94a980b581872fd950d46c0d9e9`.
- Exact silhouette scorer SHA-256:
  `cbf88d7009f50ea23ba26cd09858c28ce540a915b2b5fce2ca840c58dfa366c6`.
- Capture binary SHA-256:
  `cccd84e749503bcefbfbb9acbbff606bb96dd9c17fdf2bee9fd31ddbff1771e2`.
- Metrics environment: NumPy 2.5.5, SciPy 1.18.1.

All rendering-independent work ran on the laptop's D-drive WSL2 Ubuntu
filesystem. This screen is CPU geometry and proxy analysis; it contains no GPU
or phone measurement.

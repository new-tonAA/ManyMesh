# Filtered-boundary real-mesh candidate screen

Status: **frozen before silhouette scoring**. This is a one-asset proxy-fidelity
screen, not independent confirmation, a production comparison, or a novelty
claim. It asks whether the cumulative spectral residual that showed a signal
on procedural strips can rank real authored-mesh single-collapse silhouette
changes.

## Frozen input and candidate pool

- Asset: Poly Haven `crystalline_iceplant`, CC0 per the pinned earlier asset
  receipt; source `reference.obj`, 13,094 triangles, SHA-256
  `c9dbd3d248ae5a4f0b62c056f05f4cccfc0c792f344f1f00cb8b9a0d2efdcd49`.
- Candidate capture: `mm_capture_candidates` from the WSL checkout at
  `21cef5a92739edd6d1d751417a2c20efe4ec2a2d`; the exact Windows/WSL source
  and CMake hashes and executable hash are recorded in the preflight report.
  Its binary SHA-256 is `cccd84e749503bcefbfbb9acbbff606bb96dd9c17fdf2bee9fd31ddbff1771e2`.
  The candidate source SHA-256 is
  `23b74541f9488a6583170710d42de56716cbd1aad981485ce0481710702d8a12` and
  `tools/mmgeo/CMakeLists.txt` is
  `2cf06c074f705d66d3ce7dce0cd5a25e0ea999c5ba5d967a87f8b48f9d5279cc`.
  The capture contains 21,314 initially legal CornerSimplifier candidates;
  captured JSON SHA-256 is
  `d149b241f52093fc118c3728f0da32b6349f688a577e01f51355cfa269dbab04`.
  This is one candidate per directed edge's existing best placement, not all
  possible placements and not a regenerated sequential pool.
- Freeze the complete capture JSON by SHA-256 before scoring. For each of the
  three fixed view angles, select 16 candidate IDs by uniform priority
  quantiles over the sorted complete pool, exactly as implemented by
  `evaluate_boundary_candidates.py`. Use the same IDs at every view.

## Frozen screen and measurements

- Orthographic silhouette projection, output 128x128, 3x supersampling, and a
  separable Gaussian filter with sigma 0.9 output pixels. Fixed view angles are
  `0.2`, `1.7`, and `3.4` radians. No lighting, materials, texture, depth,
  occlusion, MSAA, FSR, or temporal history is included.
- Compare the exact filtered silhouette SSE of each sampled collapse against
  the unchanged source silhouette with the squared residual norm from the
  cumulative spectral proxy. The primary proxy is fixed at 16 frequencies,
  matching the previously tested dynamic strip setting. The script's 8-, 32-,
  and 64-frequency values are diagnostics only and cannot replace the primary
  after results are observed.
- The strongest available quality comparator at this stage is an exact
  filtered-silhouette render for the same 16 candidates. The geometry-ranked
  comparator is the lowest original CornerSimplifier priority among those
  sampled candidates. The exact-sample oracle is an upper bound, not a method.
- Before opening image scores, audit the deterministically selected sample for
  exact removal of two triangles, no new duplicate faces, nonmanifold edges,
  orientation conflicts, or degenerate-area faces, exact directed-boundary
  preservation, and retained-face normal ratios >=0.20. If fewer than 12
  candidates pass, stop with `inconclusive eligibility`; do not replace them
  with other candidates. The frozen geometry-only audit is
  `audit_filtered_boundary_candidate_pool.py` (SHA-256
  `69946465dd709e3d6296812dc2aa22302201fdcbd6709ae8858adeee6354f46a`).
  This proxy screen does not certify full ManyMesh production quality.
- Primary continuation gate: Spearman rank correlation between proxy and exact
  silhouette SSE must be at least 0.60 in each of the three views, and the
  proxy's selected candidate must be within 5% of that view's exact sampled
  oracle SSE. Define regret as `(proxy SSE - oracle SSE) / max(oracle SSE,
  1e-12)`. Also require the proxy choice to be no worse than the
  priority-ranked candidate in at least two of three views. Failure closes
  this 16-frequency proxy on this asset; a pass only permits freezing a
  separate multi-asset real-render feasibility test.
- Primary scoring script SHA-256:
  `0ebd72314455f3401469a9767ec1b03c6f80bf7fb8dd36da820e2216857f42ab`.
- Frozen-gate analyzer SHA-256:
  `d76c999063c41c7ae1114956dc66c49274cea4cc78aefd3b77553f12f1a86c27`.
- Report all candidates and views, exact face counts, all four spectral
  diagnostics, per-view rank/selection outcomes, candidate extraction time,
  exact silhouette-raster time, feature time, and script/environment hashes.
  Treat the three views as correlated diagnostics; do not compute asset-level
  confidence intervals from them.

## Reproduction

The raw candidate pool is in the ignored local directory
`out/filtered-boundary-real-pool-preflight-20261129/` and its hash is frozen in
the dated report after copying it from the D-drive WSL build. Score only after
the raw hash matches the report:

```sh
python tools/mmgeo/audit_filtered_boundary_candidate_pool.py \
  out/filtered-boundary-real-pool-preflight-20261129/crystalline_iceplant_candidates.json \
  --source out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/reference.obj \
  --out out/filtered-boundary-real-pool-preflight-20261129/geometry_preflight.json
python tools/mmgeo/evaluate_boundary_candidates.py \
  out/filtered-boundary-real-pool-preflight-20261129/crystalline_iceplant_candidates.json \
  --out out/filtered-boundary-real-pool-preflight-20261129/scores.json \
  --size 128 --scale 3 --candidates 16
python tools/mmgeo/analyze_filtered_boundary_candidate_screen.py \
  out/filtered-boundary-real-pool-preflight-20261129/scores.json \
  out/filtered-boundary-real-pool-preflight-20261129/geometry_preflight.json \
  --out out/filtered-boundary-real-pool-preflight-20261129/analysis.json
```

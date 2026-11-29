# Filtered-boundary proxy transfer screen

Status: **frozen before candidate capture, geometry auditing, or image scoring**.
This is a development feasibility screen for a single-collapse silhouette
proxy. It cannot establish a simplification-quality win or a SIGGRAPH result.

## Question and decision

Does the existing 16-frequency Gaussian-filtered silhouette proxy rank legal
Corner collapses against exact filtered silhouette error on the fixed 18-asset
Poly Haven cohort, beyond the single-mesh feasibility screens? The strongest
scored comparator is exact filtered silhouette SSE on the same geometry-only
candidate sample. The original Corner priority provides a ranking baseline.

The sample rule, views, loss, and thresholds below are fixed. No asset, view, or
candidate may be replaced after examining error scores. If the geometry gate
leaves fewer than 12 assets with at least 12 legal sampled collapses each, stop
before scoring. Otherwise advance the proxy only if at least 12 assets have two
informative views, at least 80% of informative views meet both ranking gates,
and at least 12 assets have a proxy choice no worse than Corner priority in two
or more views. A pass authorizes only a separately frozen full-image test.

## Frozen assets and geometry-only sampling

- Use all 18 assets in
  `tools/mmtrain/contour_priority_qem_polyhaven_18_validation_20261128.json`.
  The manifest is SHA-256
  `36a964346d668265fe233c10f9dd068d1f41c83bbc0c83a7ce2e0e8a25bf47ff`.
- The manifest pins CC0 Poly Haven sources, source-face counts, and SHA-256
  values. These assets were previously used for development quality studies;
  they are not a clean confirmation set. Resolve each path from the repository
  root and abort if any source hash or face count differs.
- Capture the initial legal Corner candidates with the pinned
  `mm_capture_candidates` binary. Within each asset's four original Corner-
  priority quartiles, select four candidates with the greatest summed
  projected endpoint movement over fixed view angles `0.2`, `1.7`, and `3.4`
  radians, considering only candidates whose affected faces touch a projected
  front/back or open-boundary contour in at least one view. This selector uses
  geometry and original priority only; it must not inspect silhouette-error
  images or scores.
- Audit the same 16 sampled IDs before image scoring. A candidate is eligible
  only if it removes exactly two faces, preserves the directed boundary, does
  not increase duplicate, nonmanifold, orientation-conflict, or degenerate
  faces, and has minimum signed normal ratio at least `0.20`. Do not replace
  ineligible samples.
- Keep candidate IDs and all ineligible candidates in the receipt. The asset
  remains eligible when at least 12 of its 16 sampled collapses pass.

## Frozen proxy and advancement gates

- Reuse the existing orthographic projection at 128x128, 3x supersampling,
  Gaussian sigma `0.9`, and the three fixed angles above. The representation is
  an opaque silhouette, not depth, color, shading, or a production renderer.
- Primary prediction: squared residual norm of the 16-frequency filtered
  silhouette spectrum. Frequencies 8, 32, and 64 are diagnostics only.
- Exact comparator: squared pixel error between directly filtered, supersampled
  silhouette coverage images for the same candidate and source. Also report
  original Corner priority.
- A view is informative only when at least four distinct exact SSE values occur
  among its geometry-eligible candidates. An asset is informative when at least
  two of its three views are informative.
- For each informative view, require Spearman rho at least `0.60` and proxy-
  selected exact-SSE regret at most `5%` versus the exact sampled oracle. The
  transfer gate requires at least 12 informative assets, at least 80% of all
  informative views meeting both thresholds, and at least 12 assets where the
  proxy choice is no worse than original Corner priority in two or more views.
- Preserve the unfiltered view-level values, asset-level pass status, capture
  time, score time, hashes, and every exclusion. Do not bootstrap views as
  independent asset samples.
- A pass indicates only sampled proxy-ranking feasibility. It does not show
  better final images, fewer faces at equal quality, less runtime, or a win
  over QEM/meshoptimizer. Any next experiment must render full images and
  include equal-face Corner/QEM and meshoptimizer controls.

## Frozen source and implementation identities

- Manifest: `36a964346d668265fe233c10f9dd068d1f41c83bbc0c83a7ce2e0e8a25bf47ff`.
- Candidate-capture binary:
  `cccd84e749503bcefbfbb9acbbff606bb96dd9c17fdf2bee9fd31ddbff1771e2`.
- Candidate-sampling script:
  `e985a6a024bfcee212810109a14eca52f6edf94a980b581872fd950d46c0d9e9`.
- Exact silhouette scorer:
  `cbf88d7009f50ea23ba26cd09858c28ce540a915b2b5fce2ca840c58dfa366c6`.
- Candidate-capture interface header:
  `47ef7808e47226dc500399ab0e5f4d0bed628d800d236a796a8ddeb747cc479f`.
- This staged runner:
  `f191c5e4ec514adc7c0f9d97a1be2ed81f7ffbb5e5a5386b73a8b1ae852efde6`.
- Metric environment: `/root/manymesh-metrics/bin/python`; record exact NumPy
  and SciPy versions in the prepared receipt.

## Reproduction

Run the geometry-only preparation stage first in `ManyMesh-Ubuntu-D`. It
creates one capture, one geometry-selected sample, and one topology audit per
asset. It must finish for the entire frozen manifest before scoring starts.
The capture and prepared files are written to the WSL D-drive virtual disk.

```sh
/root/manymesh-metrics/bin/python /mnt/e/ManyMesh/tools/mmgeo/run_filtered_boundary_transfer_screen.py prepare \
  --repo-root /mnt/e/ManyMesh \
  --manifest /mnt/e/ManyMesh/tools/mmtrain/contour_priority_qem_polyhaven_18_validation_20261128.json \
  --capture-tool /root/ManyMesh-build/tools/mmgeo/mm_capture_candidates \
  --out /root/ManyMesh-build/filtered-boundary-transfer-20261129
```

Only if `scoringAuthorized` is true, run the frozen scoring stage:

```sh
/root/manymesh-metrics/bin/python /mnt/e/ManyMesh/tools/mmgeo/run_filtered_boundary_transfer_screen.py score \
  --manifest /mnt/e/ManyMesh/tools/mmtrain/contour_priority_qem_polyhaven_18_validation_20261128.json \
  --out /root/ManyMesh-build/filtered-boundary-transfer-20261129
```

The scorer writes per-asset metrics beside the captures and an aggregate
`transfer_result.json`. Do not copy raw generated geometry into tracked source
directories or score the reserved confirmation pool.

# Wild-mesh simplification baseline protocol (2026-12-17)

## Question and decision

Does the public TypeScript implementation of Liu, Zhang, and Yuksel's
SIGGRAPH Asia 2025 wild-mesh simplifier provide a materially stronger image-
quality baseline than ManyMesh, QEM, and meshoptimizer at the same realized face
budgets? This is a baseline screen, not a new ManyMesh method or a claim that
the third-party implementation exactly reproduces the paper.

## Frozen method and inputs

- Implementation: `illusioneering/textured-mesh-simplification`, MIT license,
  commit `3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9`. This repository says it is
  agent-engineered and is not an author reference implementation.
- Algorithm entry point: its `simplifyRawMesh` API, default local-radius
  virtual-edge policy, default vertex welding, and geometry-only operation.
  No parameter sweep, texture bake, scene-dependent adjustment, or code change
  to that checkout is allowed during this screen.
- Assets: the same 14 exposed development assets in
  `polyhaven_fresh_asset_matched_face_screen_20261125.json`; the source is each
  asset's pinned `geometry.obj`. This is not held-out confirmation data.
- Budget: each output must exactly match the current-source ManyMesh actual
  face count in `out/current-source-actual-face-20261217/report.json`. Do not
  replace a missed target with a nearby count.
- Reference and camera/raster protocol: the normalized full-source reference,
  same 12 orthographic views, 2x2 box samples per output pixel, flat-normal
  grayscale operator, and 256/512/1024 resolutions from
  `CURRENT_SOURCE_RESOLUTION_SENSITIVITY_20261217.md`.
- Metrics: PSNR, SSIM, official LDR-FLIP (67/134/268 pixels per degree),
  silhouette XOR, and coverage MAE. Aggregate views inside each asset; report
  all assets and paired 10,000-draw asset bootstrap intervals (seed
  `20261217`).
- Eligibility: exact face count; no duplicate or degenerate triangles;
  manifold, consistently oriented output; and preservation of the frozen
  source-boundary contract. Ineligible outputs may be shown as geometry-only
  diagnostics but must not enter the quality ranking.
- Cost: report per-asset CPU wall time for OBJ parsing, virtual-edge setup, and
  simplification. This excludes Node process startup, GPU time, and texture
  transfer; it is not an interactive frame-time result.

## Interpretation gate

The current implementation is a relevant external comparator because it
supports triangle-soup and multi-component simplification through simplicial
2-complexes and virtual edges. It is not a drop-in ManyMesh cluster-DAG
comparator: it does not enforce ManyMesh's shared multi-parent cut or locked
cluster boundaries. Report those constraints and every ineligible asset
alongside all image metrics. A quality win under relaxed topology/boundary
conditions is diagnostic only. No result from this protocol establishes
novelty, mobile performance, texture quality, temporal quality, or a SIGGRAPH
contribution.

## Reproduction state

At protocol freeze, no candidate mesh had been generated or scored. The source
checkout commit and license were checked, the package was installed with
scripts disabled in `ManyMesh-Ubuntu-D`, and its simplifier-specific test files
passed (8 files, 51 tests). The full third-party suite result is recorded in
the dated result report after the baseline run.

# BC-1. Base cut seam attribution

BC-1 asks how much of the equal-face ManyMesh deficit can be reproduced by
adding the actual selected-cut seam locks to a global QEM solver. The same
geometry-only solver with just the physical border fixed is the paired control.
The archived ManyMesh, fast-simplification QEM and meshoptimizer arms show how
these two controls sit relative to the original comparisons.

## Frozen before simplifying or scoring the new controls

- Reuse the 21 CC0 development assets, source hashes, 16 source groups,
  exact face targets, 24 camera poses per asset, native 640 x 360 4x MSAA
  path, full-source references, and standard quality metrics from the
  [Iris Xe operator-floor experiment](OPERATOR_FLOOR_DECOMPOSITION_PROTOCOL_20261201.md).
  Use its pinned renderer and archived native captures. The 30-model
  confirmation pool stays reserved.
- Derive contiguous face ownership from the archived PLY and DAG selection
  order only after binding the PLY and adapter hashes and checking exact
  normalized triangle order against the rendered OBJ. The sum of the node
  face counts must match the emitted count; deduplicated or skipped faces
  would make ownership ambiguous. Pin vertices shared by selected nodes and
  verify that every internal seam edge corresponds to an interior source edge.
  Resolve ambiguous normalized positions using exact float32 positions in the
  hash-verified original OBJ. Record any asset whose mapping fails.
- Both new controls use the same area-weighted quadric solver, welded source
  indices, placement candidates and legal edge collapse checks. The locked
  control fixes shared positions and uses the existing no-new-seam-chord
  contract. Verify each protected edge is still used by two faces. Any
  result missing its exact target, oriented physical boundary, valid vertex
  links, or original component Euler/boundary signature is ineligible. Open
  source surfaces keep their open boundaries. The archived arms use their
  original boundary tolerance of one float32 epsilon in normalized units
  with bijective endpoint matching. The two new controls use exact
  float32 boundary equality. This audit checks combinatorial
  topology and local collapse legality; global self-intersections are untested.
- Score both controls against the same source renders with PSNR on sRGB RGB,
  SSIM, LDR-FLIP at 67 pixels/degree, and silhouette XOR at 8/255. Use the same
  camera hashes, exact GPU identity, and renderer executable hash. Aggregate
  equally over views within each asset and over assets within each source
  group. Resample source groups 20,000 times with seed 20261202.
- Define the paired seam penalty as unlocked QEM PSNR minus locked QEM PSNR.
  Require all 21 assets and 16 families for an attribution decision. A 95%
  interval lower bound of at least 2.1 dB identifies a substantial seam penalty
  relative to the archived 4.23 dB cohort gap. An interval entirely within
  [-0.5, +0.5] dB rules out a large penalty in this control. Intermediate or
  imprecise estimates leave both directions open. Report the archived baselines
  and the new solver's global baseline separately so cross-implementation
  differences are visible. If eligibility drops, report any valid subset as
  descriptive evidence and leave the cohort attribution unresolved.

The selected interfaces are a static constraint proxy. The experiment omits
constraints exercised at intermediate DAG levels, the original per-group
budget allocation, and all runtime behavior. It cannot identify the full
effect of partitioning or disambiguate placement from other DAG differences.
Garland and Heckbert's [quadric simplification](https://www.cs.cmu.edu/~garland/quadrics/)
and the previously inspected [clustered HLOD work](../../docs/manymesh/siggraph-prior-art-screen-20261123.md)
establish the nearest baselines. Applying the constraint control here is a
diagnostic and supplies no novelty claim.

## Reproduction

Run from the workspace root in the existing `ManyMesh-Ubuntu-D` distro.
`python` below is the pinned `/root/manymesh-metrics/bin/python`. The absolute
receipt paths in the archived operator-floor run assume the same workspace
mount at `/mnt/e/ManyMesh`.

```sh
python tools/mmtrain/preflight_base_cut_seams.py \
    --out out/base-cut-bc1-seam-preflight-final-20261202
python tools/mmtrain/prepare_base_cut_controls.py \
    --preflight out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
    --out out/base-cut-bc1-controls-20261202
python tools/mmtrain/score_base_cut_controls.py \
    --geometry-receipt out/base-cut-bc1-controls-20261202/geometry_receipt.json \
    --out out/base-cut-bc1-iris-xe-20261202
python tools/mmtrain/audit_base_cut_scores.py \
    out/base-cut-bc1-iris-xe-20261202/score_receipt.json \
    --out out/base-cut-bc1-iris-xe-20261202/score_audit.json
```

The four archived render arms remain in their original capture tree. Only
the two new controls write PNGs, up to 1,008 images over 84 renderer runs.

The supplementary geometry diagnostic can run after control preparation. It
uses 100,000 area-uniform samples in each direction, normalized source units,
and nearest sampled point distance and absolute normal dot. These statistics
have a sampling floor and do not enter the BC-1 decision.

```sh
python tools/mmtrain/measure_base_cut_surface.py \
    out/base-cut-bc1-controls-20261202/geometry_receipt.json \
    --out out/base-cut-bc1-controls-20261202/surface_receipt.json
```

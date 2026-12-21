# Endpoint exchange structure and in-view selection on two more assets, 2026-12-30

Status: frozen reproduction protocol for an exploratory second-asset probe
(an inline prototype preceded this file; no pre-registered decision gate, no
method or novelty claim).

## Question and fixed inputs

The 2026-12-28 view-dependent selection result used only the Monkey fixture.
This probe checks whether (a) the commuting-exchange decomposition discovered
there exists on other repository assets and (b) the in-view exact-budget
knapsack selection still beats the same-face meshopt snapshot.

Frozen assets (geometry-only OBJ read and triangulated in face-use order):

- `assets/models/torus/torus.obj` (closed, 1,152 faces), stages 0->12 and
  12->16.
- `assets/models/rounded_cube/rounded_cube.obj` (closed, 1,200 faces), stages
  0->6, 6->7 and 7->16.

For each asset let `F` be the source face count and `step` the largest even
integer not exceeding `F/32` (36 for both assets). For
`targets = F - step*i, i = 1..16`, the same meshoptimizer v1.3
`simplify(..., LockBorder)` batch helper used by the Monkey protocol produces
snapshots. Every snapshot must reach its exact face count and pass
`probe_endpoint_refinement.audit` against the source boundary.
For each frozen stage `(a, b)`, `probe_endpoint_refinement.components(levels[a],
levels[b])` gives the independent exchange group. Require every operation to
save faces (`|a| > |b|`), every side at most 128 faces, every patch a disk with
matching rim, and no reversed-winding face reuse from `levels[a]` in
`levels[b]`.

The stage target is the subset savings closest to half of the group's total
savings (ties toward the larger saving), solved by exact subset-sum DP. The
comparator is the frozen meshoptimizer snapshot at the exact target face count,
which must pass the same audit.

Views are the eight normalized cube-diagonal directions, same order
(`for sz in (-1,1) for sy in (-1,1) for sx in (-1,1)`), projected
orthographically into 48x48 with four fixed samples and bounds padded by 4% of
the larger projected extent. Shading, metrics and surface statistics are the
frozen `score_endpoint_refinement` / `compare_refinement_meshopt` helpers
(20,000 samples per direction, seed 20261221).

For each view, the selector computes the additive per-operation SSE terms with
`score_endpoint_refinement.deltas` against the source reference, scales by
`10^12 / max|term|`, solves `score_endpoint_refinement.choose`, applies the
subset to `levels[a]`, and compares the resulting mesh with the stock snapshot
on SSE, SSIM, gray LDR-FLIP, sample XOR, sampled mean distance and sampled
normal agreement. All selected meshes must reach the exact target face count
and pass the boundary audit.

## Receipt and reproduction

`probe_endpoint_second_asset.py` writes the create-only receipt
`out/endpoint-second-asset-20261230.json`.

```powershell
python -I tools/mmtrain/probe_endpoint_second_asset.py
```

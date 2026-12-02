# BC-5. Replay the intermediate DAG schedule

Compare direct and staged endpoint QEM at identical final node quotas.
Both use the same archived source face ownership, endpoint candidates,
area-weighted quadrics and topology rules. The staged arm visits real
descendants bottom-up at their recorded face counts and locks interfaces
against the rest of the source at each step. A staged loss below 0.5 dB
on both models would weigh against a large effect in this screen.

Repeated group, simplify and split construction is established in
[meshoptimizer's clustered LOD](https://zeux.io/2026/09/30/billions-of-triangles-redux/).
The comparison tests a construction schedule using a common solver.
It does not test novelty or reproduce the archived Corner simplifier.

## Frozen geometry and capture

- Use the two CC0 development assets and exact Linux output counts from the
  [lineage preflight](LINUX_DAG_LINEAGE_PREFLIGHT_20261202.md): 6,546 for
  Crystalline Iceplant and 2,118 for Ottoman. The Windows Ottoman archive
  has 2,120 faces and is ineligible as an equal-face comparator.
- Every active node locks all original source vertex slots shared with
  outside faces. Its physical boundary is preserved by the same
  fixed-boundary solver. Require exact directed patch boundaries and
  cut-open component signatures relative to the original patch. Rebuild
  quadrics from the current stage mesh in the staged arm. Require exact
  counts at every stage. The direct arm makes one call per selected node.
- Score both whole outputs if all nodes qualify. Otherwise form a common
  subset: replace a selected node in both arms only if both arms meet all
  counts and topology checks and are seam-compatible with its native
  Linux mesh. Keep the identical native node in both arms everywhere
  else. Do not redistribute failed quotas. Verify per-node native PLY
  slices against decoded MMB triangles before allowing this assembly.
  Record every failure, eligible source-face coverage and how many
  actual merges contributed. Require at least 80% eligible source faces
  in both models and at least one eligible Ottoman merge for the mechanism
  screen. Any narrower paired result is descriptive.
- Require strict assembled source topology, source border correspondence
  and exact overall faces. Score the eligible pair and native Linux reference
  at 640×360, 4× MSAA on the earlier Iris Xe pipeline with 24 paired views
  per model, against the original source images. Where eligible, include
  stock meshoptimizer at the same count. Report PSNR, SSIM, LDR-FLIP,
  silhouette XOR, sampled surface distance and normal agreement, with raw
  image audit and build cost. Treat two reused assets as a screen. A large
  loss is at least 2.0 dB in both models with FLIP in the same direction.
  A mixed result remains unresolved.

Both arms use neutral shading. This study leaves attribute transfer,
deployment cost, mobile performance and quality on new assets open.

## Reproduction

Use the previously verified Linux lineage sidecars and the existing
`/root/manymesh-metrics/bin/python` environment from the workspace root.
The image reference and executable paths are pinned to the local
`/mnt/e/ManyMesh` mount.

```sh
python tools/mmtrain/replay_dag_stage_quotas.py \
  --sidecars out/base-cut-bc2-ancestry-preflight-20261202/source_slots_staged \
  --out out/base-cut-bc5-stage-replay-20261203
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 python tools/mmtrain/score_dag_stage_quotas.py \
  --geometry out/base-cut-bc5-stage-replay-20261203/geometry_receipt.json \
  --out out/base-cut-bc5-iris-xe-20261203
python tools/mmtrain/audit_dag_stage_scores.py \
  out/base-cut-bc5-iris-xe-20261203/score_receipt.json \
  --geometry out/base-cut-bc5-stage-replay-20261203/geometry_receipt.json \
  --out out/base-cut-bc5-iris-xe-20261203/score_audit.json
```

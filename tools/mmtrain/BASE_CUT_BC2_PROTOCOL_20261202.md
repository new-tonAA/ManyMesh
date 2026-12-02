# BC-2. Fixed group face quotas

Does enforcing ManyMesh's per-node face quotas reduce image quality even when
the source partition, seam locks, simplifier and total face count are held
fixed? Compare the BC-1 global seam-locked QEM solver with the same solver
restricted to those quotas. A loss below 0.5 dB across the eligible cohort
would rule out a large quota penalty in this control.

This is an attribution experiment. [Funkhouser and Séquin](https://www.cs.princeton.edu/courses/archive/spr01/cs598b/papers/funkhouser93.pdf)
already formulated LOD as a budget allocation problem. [Clustered HLOD with
simplified boundaries](https://doi.org/10.1111/cgf.70380) also treats the
interaction between boundaries and triangle distribution. The comparison
provides evidence about ManyMesh's implementation.

## Geometry admission before rendering

- Use the same 21 CC0 Poly Haven development assets and frozen face targets
  as [BC-1](BASE_CUT_BC1_PROTOCOL_20261202.md). Use its scored ManyMesh OBJ,
  source OBJ, DAG JSON, PLY and verified internal source edges.
- On the source, cut face adjacency at the verified seam edges. On the
  archived cut, split face adjacency at changes in selected node ID. Recover
  source ownership only where the two sets of connected components have a
  unique one-to-one correspondence under their oriented source-edge boundary
  signatures. For closed components, require an unchanged, oriented source
  face witness and reject conflicting witnesses. Check complete source face
  coverage, no allocation to cull-only nodes, and exact agreement with every
  selected node's archived base-triangle count. This verifies a static
  partition by a source/cut boundary correspondence. Original collapse
  histories are outside this evidence.
- Use the same global area-weighted QEM priorities, candidate positions,
  manifold link checks, fixed vertices and seam chord checks for both arms.
  The quota arm rejects any collapse that would put a node below its frozen
  cut count. Owner labels stay attached to source triangle slots, so every
  surviving triangle has a stable owner. Require the final output to match
  each node's quota and overall topology, preserve component topology and
  directed boundaries per node, and preserve the locked seams exactly.
- Verify the original BC-1 locked arm and its per-node counts from surviving
  source triangle slots in a deterministic replay. Check its exported bytes
  against the BC-1 receipt before reusing scores. Record all mismatches,
  ambiguous mappings and unattainable exact quotas. Keep ineligible assets
  out of quality aggregates.

## Scoring and decision

Reuse the pinned Iris Xe renderer, reference images, and cameras from BC-1.
Capture only the new quota arm at 640×360 4× MSAA, 12 views at each of two
distances. Rehash all reused inputs. Report paired PSNR, SSIM, LDR-FLIP,
silhouette XOR, and sampled surface distances and normal agreement. Report
each asset, exact face counts, the two arms' node counts, and CPU preparation
cost separately. Use equal source-group means and 20,000 bootstrap samples
with seed 20261202, following BC-1. The primary difference is global locked
QEM PSNR minus quota QEM PSNR.

- If any of the frozen source mappings or quotas is ineligible, report the
  valid subset and avoid a complete-cohort attribution.
- If the primary 95% interval lies entirely within [-0.5, +0.5] dB, the
  test supports a small quota effect. If its upper bound is below -0.5 dB,
  the frozen quotas improve PSNR under this solver. If its lower bound is
  at least 3.08 dB, the penalty reaches half of the 6.159 dB BC-1 remainder.
  Otherwise report the interval and retain both solver and allocation as
  potential contributors. Report FLIP and the other metrics independently
  when they disagree.

Reused desktop development assets only. Keep the 30-model confirmation set
reserved. Global self-intersection, dynamic DAG cuts, complete frame time
and mobile performance are outside this comparison.

## Reproduction

From the workspace root in ManyMesh's WSL distro, reuse the BC-1 output
directory and `/root/manymesh-metrics/bin/python`. The renderer and archived
image paths are bound to this machine's `/mnt/e/ManyMesh` workspace.

```sh
python tools/mmtrain/preflight_base_cut_ownership.py \
    --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
    --out out/base-cut-bc2-ownership-20261202
python tools/mmtrain/prepare_base_cut_quotas.py \
    --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
    --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
    --out out/base-cut-bc2-controls-corner-audit-20261202
python tools/mmtrain/score_base_cut_quotas.py \
    --geometry-receipt out/base-cut-bc2-controls-corner-audit-20261202/geometry_receipt.json \
    --out out/base-cut-bc2-iris-xe-20261202
```

## Patch topology clarification before image scoring

The first geometry preflight applied the assembled mesh's welded vertex link
test separately to each node. It rejected disjoint triangle fans that happen
to meet at a pinned vertex. The revised audit cuts those fans apart in the
node's corner connectivity, checks component signatures and directed boundary
edges there, and still requires an unchanged manifold audit on the fully
assembled, welded mesh. A fixed seam vertex must preserve the exact set of
incident node IDs, including point contacts. Both the archived quota and the
free allocation controls use this audit. Neither the original rejected run nor
the clarified run was used to choose image metrics or thresholds.

# Certified Hausdorff simplification prior-art delta (2026-12-27)

Bounded source check on 2026 simplification and error-bound literature. It
updates the prior-art boundary only; no candidate is opened and no algorithm,
quality, or cost result is claimed.

## PQ-Free HD and certified Hausdorff-bounded simplification

Hu and Chen, *PQ-Free HD: Priority-Queue-Free Hausdorff Distance for Triangle
Meshes on GPU*, ACM Transactions on Graphics 45(4), Article 48 (SIGGRAPH 2026),
DOI [10.1145/3811324](https://dl.acm.org/doi/10.1145/3811324), public code
<https://github.com/huzhihao2001/pqfree-hd>. Indexed metadata, abstract and
section-level search excerpts describe a GPU branch-and-bound computation of
exact directed Hausdorff distance with a priority-queue-free batched traversal
and new culling tests, and an application as an error-bound verification oracle
inside a GPU QEM simplifier that rolls back violating collapse batches. The
indexed excerpt reports strict enforcement of a user Hausdorff upper bound and
cases where baseline QEM uses more faces than the bounded simplifier at a
comparable error. The full text was not retrieved in this pass (the ACM page
returned HTTP 403).

A related SIGGRAPH 2026 paper in the same issue, Fan et al., *GPU-accelerated
Certified Hausdorff Distance Between Triangle Meshes*, TOG 45(4), Article 47,
covers certified exact Hausdorff distance on the GPU.

## Consequence for ManyMesh claims

- A standalone novelty claim for "certified geometric error bound" or
  "Hausdorff-bounded simplification" is occupied by 2026 work; any future
  ManyMesh guarantee must be a distinct operation or contract, for example a
  per-cut bound over legal mixed cluster-DAG cuts, and must be compared against
  these bounded simplifiers as baselines.
- The wider Hausdorff-bounded QEM approach uses different target
  guarantees (spatial bound) from the repository's rendered-image objective;
  that task difference alone is not a novelty claim.
- No local reproduction, parity test, or quality comparison with PQ-Free HD was
  run. Its GPU/CUDA-specific implementation is not a drop-in control on this
  workstation.

## Clustered simplification full-text status unchanged

The search confirmed *Parallel Clustered Mesh Simplification with Quantifiable
Error for Unified Mesh Representations in Rasterization and BVH-Based Digital
Twin Simulations* (Alfrink and Roßmann), ACM Transactions on Parallel Computing
13(3-4), DOI [10.1145/3821431](https://dl.acm.org/doi/10.1145/3821431),
published online 11 September 2026. This is the paper already recorded in the
[HLOD ASAP prior-art delta](../../tools/mmgeo/HLOD_ASAP_PRIOR_ART_DELTA_20261205.md);
its full text still could not be fetched here (HTTP 403). Indexed excerpts
describe cube-cluster groups simplified atomically with locked inter-group
edges, a modified QEM with angle, boundary-edge and tip constraints, and
unified clustering for rasterization fullness and BVH SAH. The provisional
boundary recorded there remains unchanged: clustered DAG LOD with quantifiable
error is occupied.

## Other bounded hits

- US patent publication US20260080605A1, *Highly Compressed Triangles - Including
  rotation*, describes 128-256-triangle clusters organized into a DAG for LOD
  with compressed index encoding. Treat as prior art for cluster-DAG encoding
  claims; no local comparison was run.
- RemeshingAgent, arXiv:2611.20533 (November 2026), is a single-author
  preprint on repair-based decimation of generated building meshes with a
  minimal-triangle-budget formula. It is not peer-reviewed evidence and does
  not address image quality or cluster DAGs; no claim is drawn from it.

## Decision

No candidate passes the prior-art boundary or is cleared for implementation.
Any future error-bound claim must clear the PQ-Free HD and certified-Hausdorff
baselines above, and any cluster-DAG error contract must clear the Alfrink and
Roßmann work.

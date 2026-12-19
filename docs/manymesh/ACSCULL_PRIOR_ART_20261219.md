# ACSCull prior-art screen (2026-12-19)

## Finding

Tarigan's *ACSCull: visibility-aware triangle elimination for skinned
characters under an admissible Camera Set* (MethodsX 2026) is a directly
relevant mobile-rendering precedent. It samples camera/pose tuples inside a
declared gameplay envelope, renders per-triangle IDs, removes triangles never
observed in those samples, and exports an ordinary glTF mesh. The paper reports
27–55% triangle removal across eight character bundles, with held-out mean SSIM
of at least 0.9999 inside its sampled envelope and at least 0.9997 under its
stated pitch/distance perturbations. The [paper](https://doi.org/10.1016/j.mex.2026.104074)
and [Apache-2.0 reference implementation](https://github.com/jttarigan/acscull)
are public.

## Mechanism comparison

| Dimension | ACSCull | ManyMesh research target |
|---|---|---|
| State | Triangle visibility bitset over sampled camera/pose pairs | A legal shared cluster DAG and its selectable cuts |
| Operation | Delete triangles absent from all sampled visibility buffers | Reduce geometry while preserving topology/boundary contracts across cuts |
| Objective | Minimize submitted triangles under a bounded gameplay camera/pose envelope | Improve source-relative image quality versus measured render cost |
| Guarantee / evidence | Finite sampling followed by separate finite held-out SSIM checks | No candidate has yet passed held-out quality and cost gates |

Offline view-conditioned triangle deletion and image-based validation are
therefore established. Sampling a camera set, dropping never-seen triangles,
or adding a camera-envelope sidecar is not a new ManyMesh algorithm.

ACSCull targets skinned characters with a narrow, known gameplay envelope. It
does not simplify a freely viewable authored asset, construct legal mixed-cut
cluster-DAGs, or certify visibility over a continuous camera/pose domain. Its
reported SSIM is measured against the pre-elimination merged mesh with the
paper's renderer, not against QEM/meshoptimizer at matched faces or complete
frame time. The result is an adjacent baseline, not ManyMesh evidence.

## Decision

Do not open ACSCull-style sampled culling as a SIGGRAPH contribution. If a
future workload has a genuinely bounded camera and pose set, reproduce the
public baseline on a licensed asset and measure sampling misses, silhouette
coverage, topology, full-frame cost, and quality against ordinary cluster LOD.
That application-specific comparison does not reopen the current free-view
algorithm gate. This audit adds no ManyMesh quality, performance, or novelty
result.

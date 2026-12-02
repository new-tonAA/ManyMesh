# Fixed-partition compatibility recovered 12 stock cuts

With the BC-6 indices, node quotas and source slots unchanged, checking
cross-patch edge and face ownership and shared vertex fan endpoints
admitted **12/16** models. The earlier blanket rejection admitted zero.
The new rule retained **3,220** edges between protected source vertex
slots, each with two incident faces belonging to one patch. It rejected
three models for malformed patch incidence and Brass Vase for two
genuine cross-patch edge and two face conflicts. The [geometry receipt](base_cut_bc7_geometry_20261203.json)
records the first four conflict keys and patch owners.

## Image and geometry results

These 12 development models form 10 source groups. Each candidate matches
the BC-3 endpoint QEM source patch and its face count at every final node.
The original source, cameras, resolution (640×360), full-resolution 4× MSAA,
and Iris Xe WSLg D3D12 rendering path are the same for all arms. The archived
ManyMesh and global meshoptimizer arms are included at equal total faces.
Means weight source groups equally after averaging views and models.

| Arm | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Archived ManyMesh | 50.178 | 0.996169 | 0.001495 | 0.1491 |
| BC-3 endpoint QEM | 54.475 | 0.998279 | 0.000954 | 0.0880 |
| Compatible stock meshoptimizer with node quotas | 54.811 | 0.998287 | 0.000982 | 0.0901 |
| Global stock meshoptimizer | 58.055 | 0.998963 | 0.000774 | 0.0545 |

Constrained stock minus endpoint QEM was **+0.336 dB** [−0.034, +0.821]
and **+0.000028 LDR-FLIP** [+0.000005, +0.000052]. The PSNR interval
crosses zero and FLIP worsened on average. Seven of 12 models improved
PSNR and only two improved FLIP.
Mean absolute normal dot was 0.987249 versus 0.987637. Mean p95
bidirectional sample distance (100,000 points in each direction) was
0.007375 versus 0.007362 in normalized source units. The global stock arm
still led constrained stock by **3.244 dB**. That difference also changes
partition and quota constraints, so it cannot alone distinguish those effects.

## Audit and decision

The local conditions checked both source and simplified states for each
patch. The assembled all-source and all-simplified surfaces and 48
representative mixed cuts passed the strict manifold and original border
audits. The four excluded cases remain excluded from quality scoring.
Median check and OBJ export time was 0.507 s on the eligible subset.
That Python preparation time excludes baseline simplification and rendering.
The independent audit rehashed both arms and their reference images and
reproduced the 288 paired PSNR results and primary bootstrap interval.

The revised rule recovers valid fixed-partition candidates that are
excluded by the blanket condition. It does not yield a verified quality
gain over the same-quota control. Keep the BC-6 eligibility failure and
the original whole-cohort gate separate from the BC-7 subset result.
The next prospective method should change the actual allowable seam
collapse set or the partition design, and verify compatibility across
all tested hierarchy cuts. Global self-intersections, untested cuts,
deployment cost and mobile performance remain open.

- [Frozen compatibility protocol](BASE_CUT_BC7_PROTOCOL_20261203.md)
- [Geometry admission and conflict witnesses](base_cut_bc7_geometry_20261203.json)
- [Paired scores and captures](base_cut_bc7_scores_20261203.json)
- [Independent image audit](base_cut_bc7_scores_AUDIT_20261203.json)

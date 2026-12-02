# One quadric restart has a small effect on the matched cut

On all 16 BC-3 development models, rebuilding the error quadrics from the
halfway mesh increased PSNR by **0.109 dB** in the paired comparison, with a
95% source-group interval of **[-0.014, +0.261] dB**. This meets the frozen
small-effect rule of ±0.5 dB. LDR-FLIP and silhouette XOR intervals cross
zero. The restart changes the stored quadrics substantially (median
relative Frobenius norm change 18.4%) while producing a small quality
effect in this setup.

## Measured results

Both branches started from the same halfway mesh. Each used the same
source positions, seam incidence, final node quotas, endpoint options,
and topology checks. The retained branch reproduced the BC-3 OBJ and
material bytes on every model. Means weight the 12 source groups equally
after averaging each model's 24 view-distance pairs. The original source
reference and new arm use 640×360 4× MSAA on Iris Xe via WSLg D3D12.

| Arm | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Retain accumulated quadrics | 55.570 | 0.998430 | 0.000893 | 0.0778 |
| Restart quadrics once | 55.679 | 0.998474 | 0.000880 | 0.0764 |
| Archived ManyMesh | 50.934 | 0.996501 | 0.001405 | 0.1340 |
| Archived meshoptimizer | 58.795 | 0.999012 | 0.000741 | 0.0513 |

The restart improved mean PSNR on 11/16 models. Individual paired deltas
ran from -0.294 to +0.776 dB. It reduced LDR-FLIP by 0.000013 on average
[-0.000002, +0.000031]. The meshoptimizer reference matches total faces
and retains a 3.117 dB PSNR lead over the restart branch on this cohort.

The p95 bidirectional sampled surface distance was 0.007438 with retained
quadrics and 0.007429 after restarting, in normalized source units. Absolute
normal dot was 0.988691 and 0.988726. Each estimate uses 100,000 surface
samples per direction. Median shared Python checkpoint time was 15.80 s.
Median continuation was 23.75 s for retaining and 19.90 s for restarting,
in execution order. These are offline observations with shared machine
load. Peak RSS per worker reached 164,408 KiB and includes both branches
and the Python environment.

## Verification and decision

- All 16 models matched all 683 node quotas and the 69,172 total output
  triangles. Both branches passed the assembled topology, cut-open patch
  topology, boundary, and locked seam checks. Every output coordinate came
  from the original source mesh.
- The 32 new renders supplied 384 images. The independent audit verified
  corresponding camera files, device logs and PNG hashes, reproduced PSNR
  within 1.43e-14 dB and reproduced the primary interval.
- This one restart under fixed final constraints is too small to explain the
  remaining 4.636 dB BC-3 gap. The next test can use the actual recorded
  parent/child schedules of Linux DAGs. A separate
  [lineage preflight](LINUX_DAG_LINEAGE_PREFLIGHT_20261202.md)
  verified two such builds and their original source face ownership.

This test uses a single artificial restart on reused assets. Actual layer
boundaries, regrouping, attributes, moving cuts and deployment timings still
require separate comparisons.

## Artifacts

- [Frozen protocol](BASE_CUT_BC4_PROTOCOL_20261202.md)
- [Geometry, quotas and resource receipt](base_cut_bc4_geometry_20261202.json)
- [Per-view measurements](base_cut_bc4_scores_20261202.json)
- [Independent raw-image audit](base_cut_bc4_scores_AUDIT_20261202.json)

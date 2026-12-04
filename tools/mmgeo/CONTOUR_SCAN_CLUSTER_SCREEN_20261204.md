# Contour-risk scan clustering screen (2026-12-04)

## Decision

**Closed as a negative control (0/1).** A fixed-view contour-risk traversal
changed the cluster hierarchy, but it did not preserve image quality at a
matched face budget and did not improve the measured GPU timestamp. This is
not a SIGGRAPH method and is not enabled in a production path.

## Frozen protocol

- Asset: `chinese_armchair/geometry.obj`, 2,675 source triangles.
- Candidate: `ClusterBuildMode::ContourScan`, with 128 vertices / 128
  triangles per cluster, `dag-group=8`, balanced tier, split charts enabled.
- Contour proxy: 32 fixed Fibonacci-sphere directions. Each shared edge was
  scored by the fraction of directions for which the two incident triangle
  normals switch front/back; boundary edges received the maximum score. The
  traversal starts at the highest-risk unvisited triangle and expands through
  adjacent triangles in descending risk order.
- Reference: the original 2,675-face mesh, rendered at 256x256 in the frozen
  three-view camera manifest with 4x MSAA. Each capture used 3 batches of 16
  frames on the Intel Iris Xe / D3D12 adapter.
- Control: meshoptimizer simplification from the same source at exactly 1,339
  faces. The contour candidate also has exactly 1,339 faces; both PLYs were
  normalized with the same normal reconstruction step.

## Result

| candidate | faces | mean PSNR (dB) | mean SSIM | mean LDR-FLIP | mean silhouette XOR | p50 GPU (ms) |
|---|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,339 | 39.1451 | 0.996911 | 0.007876 | 0.000539 | 0.12536 |
| contour-risk scan | 1,339 | 32.6041 | 0.989696 | 0.014193 | 0.003179 | 0.12870 |

Relative to meshoptimizer, the contour scan loses **6.5410 dB PSNR**,
0.007216 SSIM, and 0.006317 LDR-FLIP, while its p50 GPU timestamp is **2.66%
slower**. The candidate hierarchy is topology-clean and has 122 nodes, so the
failure is a quality/cost result rather than a coverage or crack-check failure.

## Interpretation

The contour proxy is too weak to make a useful hierarchy objective: sorting
clusters by local normal flips does not account for projected size, visibility,
or the accumulated error of a legal DAG cut. It therefore cannot be promoted
to the active method. The next experiment must change the measured hierarchy
objective or stop the SIGGRAPH-method claim; another spatial, contour-weight,
partition, or ratio sweep is not justified by this screen.

Raw capture: `out/armchair-contour-scan-r501/multiview_hardware.json` (local,
not committed).

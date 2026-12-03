# BC-15. Measure the cost of simplifying small independent groups

At equal total faces, grow the source-node groups while keeping the same
vendored stock simplifier. Compare with the original per-node stock cuts
and the archived whole-mesh stock cuts. This tests the joint cost of
small independent simplification domains, their locked interfaces, and
their individual quotas. The two-node union in BC-9 used endpoint QEM.
This study changes the group size using the stock solver from BC-7.

Nanite alternates locked group boundaries between levels. Upstream
meshoptimizer groups, simplifies, and reclusters with boundary locks.
The 2026 HLOD ASAP work instead maintains progressive internal and
boundary meshes. The test below is a static diagnostic of the existing
ManyMesh quotas and partitions. It supplies no novelty claim for merging
groups or for boundary simplification.
[Nanite course](https://advances.realtimerendering.com/s2021/Karis_Nanite_SIGGRAPH_Advances_2021_final.pdf) ·
[meshoptimizer cluster LOD](https://github.com/zeux/meshoptimizer/blob/master/demo/clusterlod.h) ·
[HLOD ASAP](https://doi.org/10.1111/cgf.70380)

- Freeze the 12 BC-7 development assets and all their original per-node
  quotas. Use the source edge-adjacency graph. Order pairs of original
  nodes by descending count of shared source edges, breaking ties by
  increasing node indices. At capacity 2, then 4, then 8, sweep this order
  and merge adjacent groups if the resulting group fits the capacity.
  Carry groups forward between capacities. Each resulting group gets the
  sum of its nodes' original output quotas. A capacity is a maximum.
- Invoke the same vendored WASM `LockBorder` worker on each distinct
  connected union of source node patches. Concatenate in source-node
  order. Each solo node reuses its original BC-6 output, with the BC-7
  all-solo mesh hash reproduced before using it. A failed union reverts
  its members to the original solo cuts. Report each quota, interface,
  or topology failure. An invalid whole arm remains ineligible.
- Require the exact group quota, cut-open topology, directed exterior
  border, and shared vertex-link ports. Check possible source/decimated
  edge and face ownership conflicts between atomic groups and verify
  source, simplified, and checkerboard mixed assemblies. Record the
  actual grouped source coverage, removed internal boundary edges and
  offline time. Group membership couples future cut decisions, so this
  experiment alone does not establish an equal-cost LOD method.
- Score each eligible arm on the 24 BC-7 camera-distance pairs with the
  original source, neutral material, 640×360, Iris Xe, and 4× MSAA. Keep
  the archived global stock context at the same total faces. Report PSNR,
  SSIM, LDR-FLIP, foreground silhouette XOR, bidirectional surface-distance
  p95 and mean absolute matched normal dot. Independently recover the
  primary gate from recorded frames and the verified topology receipts.
- The primary comparison is capacity 8 versus per-node stock. Bootstrap
  paired source groups with 20,000 draws and seed 20261215. Require at least
  10 eligible models, each with successful group unions covering at least
  half of original faces. The lower PSNR limit must exceed +0.5 dB and the
  upper LDR-FLIP limit must fall below zero to consider larger domains.
  Report the residual gap to global stock and the dB fraction of the
  original gap recovered on the identical paired set. The capacity 2
  and 4 estimates are secondary and are not candidate-selection tests.

Keep the reserved confirmation assets untouched. A future runtime study
would have to measure the effect of coupled groups on legal dynamic cuts,
streaming, and equal-time quality. These three static configurations do
not isolate seam freedom from quota pooling or solver trajectory changes.

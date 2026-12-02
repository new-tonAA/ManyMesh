# BC-11. Moving fixed interfaces without reallocating faces

Can we improve the simplified image by moving the fixed seam between
two patches? Compare two partition objectives using the same stock
simplifier and exact counts. [Quick-VDR](https://techreports.cs.unc.edu/papers/04-011.pdf)
already balances clusters and reduces shared vertices. Ladeuil et al.
also use feature-weighted graph partitioning and construct HLODs with
simplified boundaries. This screen isolates the effect of changing where
stock simplification locks a fixed interface. It makes no novelty claim
for either balanced or feature-aware partitioning.
[Weighted feature graph](https://diglib.eg.org/bitstream/handle/10.2312/egp20251025/egp20251025.pdf) ·
[Clustered HLOD construction](https://doi.org/10.1111/cgf.70380)

## Frozen geometry

- Use the 12 geometry-admitted BC-7 development models and the deterministic
  disjoint pair selection from BC-8. Keep each node's original source face
  count and target face quota. Never transfer faces between different pairs.
- Freeze the owner of any face that touches the physical or cross-pair
  exterior. Begin each search with the archived owners. At every step,
  consider exchanging one eligible interface-adjacent face from each side,
  preserving both source face counts and each side's dual-component count.
  Take the largest positive decrease in internal cut cost, with local
  source face indices as the tiebreaker. Stop when no such exchange exists
  or after 12 exchanges.
- The compact objective gives each cut edge a cost of one. The angular
  objective uses `1 - 0.75 * arccos(dot(n1,n2)) / pi` for source face unit
  normals. Under isotropic orthographic directions, the angular fraction
  equals the probability of opposite facing signs before occlusion. The
  angular objective favors edges with that property and sees no rendered
  images or evaluation camera directions.
- Verify cut-open component Euler characteristics and boundary-loop counts
  on both sides of the new source seam. Run the exact BC-6 vendored WASM
  simplifier with `LockBorder`, original per-node quotas and unchanged
  endpoint positions. Reproduce the original BC-7 output hashes and verify
  the new outputs' directed borders, protected fan endpoints and ownership.
  On an inadmissible pair, keep identical original stock geometry in both
  arms. Record every fallback and no-op. Check each admitted partition's
  source/simplified combinations, assembled manifold topology, mixed-cut
  sample and exact total before scoring. Individual patches can mix within
  a partition. A pair must switch as a unit between partition variants.

## Frozen scoring

Compare angular minus compact as the main effect, then both against the
archived compatible meshoptimizer and global stock. The first two arms
and original stock use the same simplifier, original mesh, source count
and quota per node. The global comparator matches total faces. Use 24
archived views per asset, neutral material, 640×360 and 4× MSAA on Iris Xe.
Report PSNR, SSIM, LDR-FLIP, silhouette XOR, sampled geometry errors, moved
face counts, exposure-weighted cut and edge counts, fallback causes and
construction time. Independently verify frame hashes and PSNR.

For the primary attribution require at least eight models where the
source faces in pairs with distinct admitted angular and compact partitions
account for at least 25% of that model's source faces. Bootstrap source
groups with 20,000 draws and seed 20261211. Require the lower PSNR bound
above +0.5 dB and the upper FLIP bound below zero against compact and
against original compatible stock before advancing. Report eligible image
results even if the coverage check fails. Keep the confirmation pool reserved.

This is a static fixed-partition offline screen. Hierarchy transitions,
global intersections, frame time and mobile performance remain unmeasured.

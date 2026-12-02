# BC-8. Synchronized internal seam edits at matched budgets

Can a bounded sequence of jointly accepted endpoint collapses improve a
fixed-partition cut without replacing its node face quotas with a merged
quota? The primary comparison is locked per-node endpoint QEM. A full
union of the same adjacent pairs is the seam-release and budget-reallocation
control. All three arms match total faces and exterior patch boundaries.

[Clustered HLOD with simplified boundaries](https://onlinelibrary.wiley.com/doi/10.1111/cgf.70380)
already describes jointly simplified boundaries. This experiment tests
a narrower mechanism and makes no novelty claim.

## Frozen development inputs

- Use the 12 geometry-admitted BC-7 models, the same original source
  references, immutable node assignments, exact node quotas, neutral
  material, and stock meshoptimizer scores. Use the original BC-6 node
  responses for the common fallback.
- Deterministically match disjoint adjacent pairs by decreasing original
  shared edge count, breaking ties by node indices. Consider only pairs
  with at least three shared edges and at least four faces of reduction
  required per node. Keep every other node identical across arms.
- For each pair, run endpoint QEM separately at its two node quotas
  with every original seam fixed. The synchronized arm first collapses
  edges that have one face on either side and have endpoints with two
  incident seam edges each. Protect every source vertex still referenced
  outside the pair and the pair's exterior boundary. Accept the longest
  even prefix within the smaller of eight collapses and half of either
  node's required face reduction. An even number preserves the two-face
  interior collapse parity. Use source endpoints and the same QEM
  topology and orientation rules. Replay the accepted vertex replacements
  on both sides, verify their shared edge chain, then separately simplify
  both sides at their original node quotas with the revised seam locked.
- The union arm removes the internal interface, keeps the same exterior
  locks, and simplifies to the sum of the two quotas. If any of the three
  arms fails its exact-count, topology or interface checks, keep the same
  BC-7 pair in all arms. Record the attempted pairs and explicit failures.
  Do not borrow budget across a pair's exterior.
- Source and all candidate states must agree on each pair block's directed
  exterior and cut-open component signatures. Verify protected vertex
  fan endpoints and avoid overlapping edge and triangle ownership across
  different selectable blocks. Check the assembled mesh for each arm.
  The two synchronized nodes change as one block. Mixing one side of
  a shortened internal seam with its unedited neighbor is outside the
  admitted state model.

## Measurements and decision

Use the pinned Iris Xe pipeline at 640×360 with 4× MSAA and the same 24
cameras per asset. Report source-relative PSNR, SSIM, LDR-FLIP, silhouette
XOR, surface distance and normals, plus the rate of edited source faces,
per-model failures and offline build time. Reuse the BC-7 compatible stock
and global meshoptimizer context at the same total face counts. Verify
raw image hashes, camera pairing and PSNR independently.

The primary difference is synchronized minus locked PSNR, with group
bootstrap intervals from 20,000 draws and seed 20261208. Treat fewer than
eight models with at least half their source faces in qualifying pairs as
an incomplete coverage result. Even if that threshold is met, advance
this development candidate only if the PSNR lower bound exceeds +0.5 dB
and the FLIP upper bound is below zero against the locked arm. Report
comparisons with the union and strongest stock control before considering
an independent asset confirmation.

This is a fixed-cut prototype with pair-coordinated states. It does not
test all original DAG cuts, self-intersection, deployment cost or mobile
performance.

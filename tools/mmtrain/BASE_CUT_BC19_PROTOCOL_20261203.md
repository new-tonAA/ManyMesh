# BC-19. Replay global face allocations with independent group solves

BC-18 held every interface fixed and gained +1.109 dB on average by
simplifying all groups together. That change affects the face allocation,
quadric context, error scaling, and collapse trajectory. Measure the
allocation effect alone by replaying its realized quotas with the same
independent v1.3 group solver and fixed source groups as BC-18.

- Keep all eight BC-18 sources, archived group order, shared vertex pins,
  simplifier flags, and exact total faces. Use only per-group quotas from
  the archived global locked arm. Confirm forward/reverse repeatability and
  demand each quota exactly. Check every group exterior and shared vertex
  fan, source and simplified ownership conflicts, and mixed assemblies.
  Record invalid pairs without substituting geometry or tuning targets.
- Compare with the archived v1.3 independent groups at the old quotas and
  with the global locked cut at the new quotas. The first difference
  changes only quota allocation. The second holds realized allocations
  fixed and includes the solver domain and trajectory. Keep the official
  cluster-LOD output as a separate equal-total-face context control.
- Use the pinned Iris Xe renderer, native 4× MSAA, neutral shading,
  640×360, and the 24 archived view-distance pairs per asset, all against
  the original full source. Record PSNR, SSIM, LDR-FLIP, silhouette XOR,
  sampled distance and normal deviation, measured offline time, and every
  budget or topology failure. Recompute PSNR and FLIP from raw frames.
- Require at least six paired source assets. Pair 20,000 source-group
  bootstrap draws with seed 20261219. Recognize a material allocation
  effect when the lower PSNR bound exceeds +0.5 dB and the upper FLIP bound
  falls below zero. Use a wholly contained ±0.5 dB PSNR interval for a
  small effect. Apply the same rules to the remaining same-quota contrast.

The replay uses face counts measured from a global solver. It supplies
an offline control without a new quota selector or a dynamic LOD claim.
The reserved independent assets remain unscored.

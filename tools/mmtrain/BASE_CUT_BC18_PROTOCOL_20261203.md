# BC-18. Separate solver version, fixed quotas, and internal boundary locks

Does the gap to the current hierarchy come from the old solver, independent
group quotas, or pinned interfaces? Keep the eight admitted BC-16 models,
full geometry references, and exact stock face counts. Reuse the corrected
legacy grouped cuts and the official v1.3 hierarchy's first coarser cut.
The new controls use the pinned v1.3 JavaScript simplifier with zero
attribute channels and the same original endpoints. These controls diagnose
constraints in conventional simplification. They make no new method claim.
[Simplifier documentation](https://meshoptimizer.org/#simplification) ·
[Hierarchy defaults](https://github.com/zeux/meshoptimizer/blob/v1.3/demo/clusterlod.h)

- **Group quota:** replace only the corrected legacy simplifier with v1.3.
  Supply the identical BC-16 effective groups and selected face quotas.
  Run one call per group with `LockBorder` and lock all source slots shared
  across groups, including isolated contacts. Preserve all selectable group
  interfaces and verify the full assembled cut. The old wrapper's explicit
  protections were checked after simplification. This arm adds explicit
  protection for isolated shared slots if present, and its comparison to
  legacy then includes that difference. Report those contacts.
- **Global, interface locked:** simplify the whole source in one call with
  the identical shared slots locked. Keep every source interface edge,
  reconstruct group ownership through the candidate's dual graph, and
  verify group borders, fan endpoints, and mixed assembly. Record the new
  face quotas selected by the global solver. Group quotas can move only in
  this comparison with the group-quota arm. The solver's domain and collapse
  trajectory change too.
- **Global, interface released:** use the same whole-mesh call without
  internal pins. Compare to the global locked call. Both global calls use
  `LockBorder` to protect the physical exterior, the same index and vertex
  order, flags, error cap, and target. This paired comparison isolates the
  effect of pinning the tested internal interfaces for this solver.
- The v1.3 worker must reproduce output indices and errors when the request
  order is reversed. No quota retargeting, padding, fold-removal fallback,
  vertex placement, or permissive simplification after a failure. Check the
  exact face count, original directed border, and welded topology before
  quality scoring. Retain per-arm failures and report paired availability
  separately for every contrast.
- Use the pinned Iris Xe capture at 640×360 with native 4× MSAA, neutral
  material, the original full source and the 24 archived camera-distance
  pairs. Report PSNR, SSIM, LDR-FLIP, silhouette XOR, sampled distance and
  normal deviation. Recompute PSNR and FLIP from raw frames. Report offline
  solver time separately from rendering. Leave the independent assets
  unscored.
- Use 20,000 paired source-group bootstrap draws with seed 20261218.
  Require six covered models per contrast. Interpret an effect over +0.5 dB
  with the lower PSNR bound above +0.5 dB and the upper FLIP bound below
  zero as material. Interpret a PSNR interval wholly inside ±0.5 dB as
  small. Compare the updated group arm to the archived official v1.3
  hierarchy too. A global unlocked cut supplies quality context without
  the local-switch contract. None of these static comparisons establishes
  equal-frame-time behavior or a validated paper method.

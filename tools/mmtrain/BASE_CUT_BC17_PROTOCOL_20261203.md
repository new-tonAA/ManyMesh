# BC-17. Recheck the domain-size effect with the corrected WASM count

Hold the BC-15 source inputs, exact budgets, and effective partitions fixed.
Rebuild both the per-node and up-to-eight-node meshes with the same
vertex-count correction from BC-16. This isolates whether the archived
domain-size effect survives that correction. The grouping remains a
historical layout and both arms are development controls.

- Preserve every original node quota and pool the same quotas inside each
  archived effective group. Use exact targets, unchanged endpoints, and
  `LockBorder`. Check both batch orders, group borders and vertex-link
  ports, mixed assemblies, and original topology. Keep all 12 BC-15 assets
  in the eligibility table. Record results from both arms only when both
  geometries pass. Cap-two and cap-four eligibility is descriptive.
- Render the admitted per-node and eight-node meshes on the 24 fixed
  camera-distance pairs with full original references, neutral material,
  native 4× MSAA, and Iris Xe at 640×360. Report PSNR, SSIM, LDR-FLIP,
  silhouette XOR, and sampled geometry normals and distance. Recompute
  PSNR and LDR-FLIP from the captured pixels before aggregation.
- Require at least 10 eligible models, a lower paired PSNR interval above
  +0.5 dB, and an upper FLIP interval below zero to confirm a domain-size
  effect in the corrected pair. Use 20,000 source-group bootstrap draws
  and seed 20261217. Report changes from the archived values descriptively
  on the same admitted assets. No image participates in admission or
  changes the group layout.

BC-16 remains the separate, stronger hierarchy comparison. This study
measures one static domain-size effect, with the reserved assets and
mobile analysis untouched.

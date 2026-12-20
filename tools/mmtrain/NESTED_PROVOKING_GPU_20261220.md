# Frozen draw trial for nested provoking records

After the [discrete screen](NESTED_PROVOKING_PROTOCOL_20261220.md),
before hardware scoring. Use all 14 embedded parent meshes, separately
report the seven ManyMesh parents and the seven controls including their
existing repairs. Preserve all prior exclusions, licenses, exposure and
source geometry. Apply the identical meshoptimizer v1.1 cache permutation
to every method within each parent. Rotate corners only cyclically. No
claim about smooth normal, material seam or general texture transport.

- Compare the original greedy provoking stream G, identical independent
  reupload D, unchanged greedy owners with local routing R, simultaneous
  solution N, expanded triangle soup E and indexed position-only vertices
  with per-face normal fetched by primitive index P. No decoding table in
  the three provoking draws. Vertex records hold XYZ and normal directly.
  The ordinary corner's normal has no effect. Use float32 attributes,
  uint32 indices and the same light, clip and depth state in every arm.
  Use explicit flat interpolation on E, G, D, R and N. Use three float32
  values per normal for P. Check the vertex and index bytes against the
  verified assignment and include all uploaded mesh buffers. Report CPU
  assembly and upload separately from timestamps.
- Intel Iris Xe D3D12, 512 square 4x MSAA, one instance and a dense 8x8
  grid. First three eyes of the archived orbit for all 14 inputs, full
  source normalization. A full original-source flat reference is captured
  at each combination. Preserve source face order. For each asset parent,
  grid and eye use four 16-frame sweeps after 8 warmup frames per arm.
  Compare G,D,R,N,E,P in forward and reverse order, then N,E,P,G,D,R in
  forward and reverse order. Capture the first sweep. Compare each
  opposite-order pair separately. Use mean of sweep medians after grouping
  views. Do not filter noisy measurements. Any failed capture remains
  recorded and must be rerun at identical conditions.
- Require byte-identical PNGs to E on every view for an exact image claim,
  including coverage, depth-tie and cyclic-order effects. Report PSNR,
  SSIM, 67 PPD LDR-FLIP and silhouette XOR against the original source.
  Deduplicate repeated image pairs only for offline metrics. Geometry and
  triangle attributes must agree up to cyclic rotation. Full-source
  distances and absolute normal agreement are unchanged by identical
  triangle sets and inherited from the prior parent measurement
  (values preserved in the [draw receipt](nested_gpu_raw_20261220.json)).
- For each grid, compare N to G, R, E and P. Report paired bootstrap
  means and 95% percentile intervals over seven assets, averaging
  within each asset over its two parents before resampling (200,000,
  default_rng 20261220). Require ≥5% mean savings against G and R
  in each reversed pair, the 95% upper endpoint below zero on pooled
  sweeps, absolute mean D/G noise below 2% per reversed pair and
  exact images. P is an additional performance comparator for this
  flat attribute task, with no requirement to encode a unique face ID
  via vertex index. A win over G alone cannot establish superiority
  over the fastest valid alternative. Single-object and grid results
  remain separate. No production, full-frame or mobile claim.

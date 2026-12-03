# BC-13. Visible contour placement at identical seam counts

At the same certified seam count, can source occlusion improve selection
of a locked interface over projected contour length without occlusion?
Visibility-guided simplification and feature-weighted partitioning are
established. This experiment isolates source occlusion in seam placement.
[Williams et al.](https://pages.jh.edu/dighamm/version2/research/2003_02_perceptually_guided_simplification_of_lit_textured_meshes.pdf) ·
[Ladeuil et al.](https://diglib.cgv.tugraz.at/items/7116d87a-0f1c-4c78-9dab-ca458cbe96c5)

- Use the 11 BC-12 geometry-admitted development models and their exact
  source and output quotas. Keep the two-sided source, pair list, and
  exterior owners. The candidate pairs are those for which the BC-12
  assembly uses a certified minimum, including unchanged greedy minima.
- Use 16 orthographic Fibonacci directions with azimuth offset 0.137
  radians. Per internal mesh edge, accumulate projected edge length
  when incident triangles have opposite facing signs. That is the
  facing-only objective. For the visibility objective multiply each
  addend by the unoccluded edge fraction against all source triangles.
  Omit incident faces and reuse the repository's segment visibility
  clipping kernel. These views are distinct from the archived renderer
  views. No candidate image is used to construct or select a seam.
- Solve two balanced cut MILPs with the certified minimum number of cut
  edges as a hard upper bound. Use the same two-second solver limit per
  arm and accept only certified optimal results. Lock the pair exterior
  and preserve the cut-open surface type. Run the same stock WASM worker
  with the verified BC-12 prefix. Keep the identical BC-12 layout and
  simplified mesh in both arms if either solve or local topology/quota
  check fails or both solves choose the same layout. Require the same
  actual seam count, even when the chosen interiors differ. Verify
  directed borders and protected ports, assembled
  topology, and mixed-state composition before capturing an asset.
- Score the geometry-admitted cohort at the same per-node and total face
  counts using the pinned 24 Iris Xe views, native 640×360, 4× MSAA, and
  the full source reference. Report PSNR, SSIM, LDR-FLIP, silhouette XOR,
  surface metrics, geometry coverage, construction cost, and excluded
  models. Require at least six models with distinct admitted layouts
  covering a quarter of source faces. For advancement require the lower
  paired PSNR bound above +0.5 dB and upper LDR-FLIP bound below zero
  against facing-only and both archived compact comparators. Use
  20,000 source-group bootstrap replicates with seed 20261213.

This study holds seam edge counts fixed. Its proxy uses source contours
before raster filtering. Evidence for actual screen quality comes from
the independent views. Global intersections, hierarchy transitions,
equal frame time and mobile measurements remain open.

# BC-12. Certified balanced seam cuts

Test whether solving the unweighted seam objective more thoroughly improves
the whole-model image at the same per-node counts. The primary comparison
is BC-11 greedy compact repartitioning. Exact prescribed-size graph
bisection and minimizing shared cluster vertices are established techniques.
This study supplies an offline control for the effect of search quality.
[Exact graph bisection](https://www2.imm.dtu.dk/pubdb/pubs/1934-full.html) ·
[Quick-VDR](https://techreports.cs.unc.edu/papers/04-011.pdf)

- Reuse the 12 BC-11 models, their 207 disjoint pairs, original source
  sizes, output quotas, and frozen exterior faces. Replay the greedy compact
  meshes from the recorded face assignments and match their OBJ hashes.
- Use the existing BC-11 mixed-integer formulation with a six-second time
  limit per pair. Minimize internal seam edge count while fixing exterior
  face labels and both source sizes. Use an optimum only when its integer
  cut count matches the solver lower bound and is strictly below the actual
  greedy count. Keep the greedy assignment for equal minima, timeouts,
  failed topology checks, and unsuccessful stock simplification. Retain
  the available bounds and reasons. The optimizer sees no camera images.
- Require the cut-open surface type on each side, exact stock simplifier
  quotas, original protected exterior ownership, and unchanged directed
  boundaries after simplification. Audit each partition's source and
  simplified states and the combination of atomic pairs, including an
  assembled mixed-cut sample. Exclude any asset that fails assembly.
- Render the admitted equal-face outputs with the pinned Iris Xe path at
  640×360 with 4× MSAA, neutral material, full source reference, and 24
  archived views per model. Score PSNR, SSIM, LDR-FLIP, silhouette XOR,
  and sampled surface distances and normals. Report offline cost and
  separately recompute PSNR and the accepted face transfers from receipts.
- Require at least eight scored models where accepted replacements cover
  at least a quarter of the source faces. The primary exact-minus-greedy
  difference must have its lower PSNR bound above +0.5 dB and upper
  LDR-FLIP bound below zero before advancing. Compute 20,000 source-group
  bootstrap draws with seed 20261212. Report BC-7 original stock, BC-11
  angular, and equal-total global stock as additional comparators. Preserve
  the independent confirmation set. Report an eligible subset even if the
  coverage or quality gate fails.

The certificate is for the seam objective before topology postchecks. The
selected layouts cover static cuts. They leave hierarchy transitions,
global intersections, equal frame time and phone performance unmeasured.

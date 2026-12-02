# BC-10. Collapse priority at protected vertices

At the same partition, endpoints and per-node face counts, does removing
inherited quadric error from the collapse priority beat BC-3 endpoint QEM
and the compatible stock meshoptimizer control? A two-model development
trace found that past collapses in neighboring patches can contribute to
the cost of absorbing another vertex at the same fixed position. That
observation motivated this experiment, and it did not use image scores.

[Garland and Heckbert](https://www.cs.cmu.edu/~garland/Papers/quadrics.pdf),
Section 4, rank a contraction using the merged quadric at its proposed
position. [Stellar Mesh Simplification](https://www.visgraf.impa.br/Data/RefBib/PS_PDF/cgf-wilson/sibcgf.pdf)
also uses the merged error at the selected neighbor in its weld cost.
This study tests provenance and marginal ranking under frozen patch quotas.
It does not claim novelty for additive quadrics or endpoint contractions.

## Frozen interventions

- Use the 12 geometry-admitted BC-7 development models with BC-3's original
  global endpoint solver, source ownership, exact quotas, and seam locks.
  Replay the baseline and require its BC-3 OBJ and material hashes.
- **Other-patch subtraction.** For candidate absorption at a protected
  source vertex, subtract only the error at that position accumulated
  from previous absorptions belonging to a different owner. Attribute
  each removed vertex's full quadric to the owner of its live faces and
  verify this matches its original owner. Keep absolute ranking at all
  other edges. Clamp the corrected absolute score to zero as usual.
- **Marginal error.** Rank a proposal at endpoint `t` by `E(Qa+Qb,t) -
  E(Qa,a) - E(Qb,b)`, where `E(Q,p)` is the homogeneous quadratic form
  at `p`. Keep signed marginal gains. At a fixed endpoint `a`, this
  equals `E(Qb,a) - E(Qb,b)` and is invariant to contributions previously
  added to `Qa`. The allowable endpoints and every legality check are
  the same as in the baseline.
- Independently replay accepted priorities from the source quadrics and
  endpoint and owner histories. Audit each assembled mesh, protected slot
  membership, directed patch boundaries, and topology. Check composability
  across each original and simplified patch state and sample a mixed cut.
  Require exact quotas in both interventions for the common scoring cohort.
  Report all stalls and other exclusions before image capture.

## Frozen comparison

Use the full source and archive's 24 cameras per asset, neutral material,
640×360 and 4× MSAA on the pinned Iris Xe renderer. Report PSNR, SSIM,
LDR-FLIP, silhouette XOR, surface distances, normals, accepted collapse
counts, timing, and topology outcomes. Reuse the original BC-3 endpoint,
BC-7 compatible meshoptimizer, and global stock image results.

Require at least ten of twelve eligible paired models. Use 20,000 paired
source-group bootstrap draws with seed 20261210. A candidate must exceed
the locked BC-3 control by more than +0.5 dB at the lower PSNR bound and
improve LDR-FLIP at the upper bound. Before independent confirmation, the
same candidate must also have a positive lower PSNR bound and a negative
upper FLIP bound against compatible stock. Report both planned controls
and their unadjusted intervals. Neither a geometric trace nor agreement
on a single mesh advances the candidate.

This offline fixed-cut experiment leaves global intersections, hierarchy
transitions, equal frame time and phone performance unmeasured.

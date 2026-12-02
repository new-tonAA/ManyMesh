# BC-9. Separating seam geometry from face allocation

Can an exact face split chosen from both patches' endpoint-QEM trajectories
recover the union control's image-quality gain while preserving the interface?
BC-8 changed both the interface and the possible face split in its union
arm. BC-2 instead measured unrestricted asset-wide allocation with free
placement. This test keeps BC-8's pairs and adds the two missing controls.

[Hoppe](https://hhoppe.com/vdrpm.pdf) established adaptive refinement of
progressive meshes. [Ladeuil et al.](https://doi.org/10.1111/cgf.70380)
already address simplified cluster boundaries. Budget selection and seam
relaxation are established mechanisms. This experiment measures their local
effects and interaction in this repository's fixed-partition cut.

## Frozen geometry

- Use all 12 BC-8 development assets. Keep the original endpoints, exterior
  pins, pairs, common fallback patches and total count per pair immutable.
  Reproduce BC-8's locked, synchronized and union OBJ hashes before capture.
  The synchronized case reuses the exact accepted endpoint replacements.
- For each qualified pair and each seam state, advance each side's original
  endpoint-QEM trajectory in steps of two faces. Freeze that side's seam
  and exterior vertices exactly as BC-8 did. Enumerate every reachable
  budget within the pair's feasible exact sum, including its archived split.
- For each feasible complementary count, add the two cumulative accepted
  QEM costs. Pick the smallest sum, breaking ties by fewest faces moved
  from the archived split and then lower count on the first side. Budget
  selection uses no images. Record the chosen counts, objective, feasible
  alternatives, and contributing source faces. Different seam states can
  choose different face splits. QEM scores are only compared within each
  seam state because the synchronized prepass changes the input quadrics.
- Check the directed seam and cut-open topology of each selected side,
  face counts, and exterior vertex membership. Run the BC-8 block audit
  over the original and all candidate states and the assembled/mixed cuts.
  An asset that fails any comparison is excluded before capture. Fallback
  pairs stay unchanged, and a pair whose best split is the archived split
  remains in the result. Record all failures and zero-transfer pairs.

## Frozen comparison

Reuse the BC-8 full-source references, 24 fixed camera/view-distance
pairs, 640×360, neutral material and 4× MSAA on Iris Xe. Report PSNR,
SSIM, LDR-FLIP, silhouette XOR, sampled surface distance and normals, and
offline solve time. Retain the BC-8 union and the BC-7 compatible and
global meshoptimizer arms for context at the same total face count.

The primary comparisons are reallocated minus fixed under the locked and
synchronized seam states. Also report the interaction (the latter gain
minus the former), reallocated synchronized minus reallocated locked, and
union minus reallocated locked. Weight source groups equally after averaging
views and models. Use 20,000 bootstrap draws with seed 20261209. Require
at least eight models with changed splits spanning at least half their
source faces for a coverage claim under each seam state. A material
image-quality gain requires the lower PSNR bound above +0.5 dB and the
upper LDR-FLIP bound below zero. Both failures and partial coverage remain
reportable. A new method would also have to beat compatible stock before
using the independent confirmation pool.

This is a fixed-cut offline experiment. It uses paired atomic blocks and
assesses neither the original dynamic hierarchy nor global self-intersection,
frame time, temporal quality or on-device mobile performance.

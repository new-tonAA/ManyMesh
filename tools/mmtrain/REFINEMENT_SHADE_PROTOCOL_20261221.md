# Exact support of shaded forest samples, 2026-12-21

Measure whether the [coverage proof](REFINEMENT_SUPPORT_PROTOCOL_20261221.md)
extends to opaque depth with repeated colors on the same three views and
geometry. Compare against local key differences and the tighter exact depth
support with identical forest implications. Require agreement on every
conditional toggle and sampled whole-forest replay. Reject dense binary
inference if best width exceeds 24 or a single table exceeds 8 GiB.
This is a structural screen. No image-quality ranking or solver speed claim.

## State and operation

A key totally orders fragments by camera Z (larger wins), then by integer
shade (larger wins), with background below everything. Identical keys are
interchangeable. Let A be the set of reachable nearest keys for a subtree at
one sample. The stop branch gives a singleton and the split branch is the
set of maxima of independent choices from all child sets. For nonempty
sets A_i that latter set is exactly

    {k in union_i A_i | k >= max_i min A_i}.

Necessity follows from the maximum. For sufficiency pick a child supplying k
and all others at their minimum. The outside set B at a toggle is computed
by the same operation on the other roots and off-path sibling subtrees.
Use the background singleton for the empty product. This admits a sparse
per-sample implementation by ignoring subtrees with no hits anywhere.

Let a,b be the sorted stop and immediate-split keys at a node. A toggle
changes the depth/shade key somewhere iff a < b and min(B) < b. It changes
the shade somewhere iff a < b and either

- min(B) <= a and shade(a) differs from shade(b), or
- there exists k in B with a < k < b and shade(k) differs from shade(b).

For k >= b both outcomes coincide. These exhaustive cases plus the
connected-fiber argument in the coverage protocol give minimal support for
each sample shade over the full refinement family. Keeping just min(B)
and comparing its colors can drop a real dependency. With (depth,shade)
keys (1,10), (3,10) and B = {background, (2,20)}, the minimum gives 10 on
both sides while the second choice gives 20 and 10. Record real occurrences.
The union across samples suffices for the resolve. Sample witnesses need
not coexist.

## Distinction and limits

[Hierarchical Z-Buffer Visibility](https://www.cs.princeton.edu/courses/archive/spr01/cs598b/papers/greene93.pdf)
uses conservative depth over spatial regions. [Occlusion preserving
simplification](https://www.comp.nus.edu.sg/~tants/Paper/p47-law.pdf)
constructs conservative occluders. [REES](RASTER_EQUIVALENCE_CUT_DIAGRAM_HYPOTHESIS_20261214.md)
concerns equality of continuation states. [CVR-DP](CUTWISE_VISIBILITY_REACHABILITY_DP_HYPOTHESIS_20261214.md)
already anticipates frontmost depth and label sets. The distinction under
study is a necessary and sufficient test of individual expansion variables
using reachable outside colors, before budget assignment. This builds on
established observability and hierarchy concepts. No priority claim.

## Frozen inputs and decision

Inherit all hashes, positions, rotations, bounds, resolution, sample locations
and raster inclusion rule from the coverage protocol. Compute orthographic
barycentric depth in double precision. Use two-sided faceted headlight gray
round(32 + 223 abs(unitNormal.z)), black background. The original OBJ
and leaf geometry must give identical shades. Verify against exhaustive cuts
and all 187 conditional edges at 366 with outside leaves, and on the same
259 whole-forest replays as before. Compare per-sample shades before
resolve. Require the three fixed width heuristics on the joint three-view
scopes. Report counts, timings and memory. If feasible, follow up with a
separately frozen exact shaded optimization. Color here is fixed per
triangle in each view. This excludes cut-dependent smooth normals, shadows,
transparency, filtering and temporal effects. Use this reused asset only
for development.

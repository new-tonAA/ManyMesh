# Geometry-feasible exchange construction: prior-art delta (2026-12-25)

## Scope

Source-level check of the open ManyMesh problem “geometry-feasible exchange
construction.” The intended contract is an exact face-budget family of
composable patch exchanges that retains view-dependent rendered-error gains
while keeping each selected mesh within a continuous-surface non-inferiority
bound. No candidate algorithm or experiment is opened by this review.

## Directly relevant prior art

### Superfaces

Kalvin and Taylor, *Superfaces: Polygonal Mesh Simplification with Bounded
Error*, IEEE Computer Graphics and Applications (May 1996),
<https://www.cs.jhu.edu/~rht/RHT%20Papers/1996/Superfaces%20-%20Polygonal%20Mesh%20Simplification%20with%20Bounded%20Error.pdf>.

The method partitions a manifold polygonal mesh into surface patches, merges
faces under a bounded-approximation condition, simplifies shared patch borders,
and triangulates the resulting superfaces. It explicitly preserves topology
and describes nested multiresolution representations. Its stated bound is
vertex-to-simplified-mesh distance (with the reverse direction trivial because
output vertices are selected from the source); it is not the continuous
two-sided surface-distance contract required by the current exchange question.
Its face count follows the produced patch boundaries and triangulations; it
does not provide exact-target exchange families or a view-dependent image
objective. The paper also notes possible self-intersections between triangles
from different superfaces, so topology preservation does not imply embeddedness.

## Decision

The following broad claims are occupied and cannot support a new method by
themselves:

- generate a simplified mesh by partitioning and re-triangulating surface
  patches;
- preserve topology or shared patch boundaries during patch replacement;
- build nested LODs from bounded-error patches;
- bound a geometric approximation error while simplifying patches.

The remaining candidate distinction is narrower: **construct a discrete
family of patch exchanges whose face deltas compose to exact target budgets,
whose selected compositions satisfy a continuous two-sided surface
non-inferiority test, and whose current-view rendered-error gains survive the
composition**. Existing ManyMesh stock-snapshot exchange groups failed the
joint geometry-only feasibility screen; a selector change or ordinary
fixed-topology fit is not a candidate. A successor needs a materially new
patch-generation operation and a falsification test against Superfaces-style
bounded patch simplification, progressive patch LOD, QEM, and meshoptimizer.

No such operation has yet been specified. The geometry-feasible exchange line
therefore remains a research question, not a cleared candidate.

## Source check

The full Superfaces article was read, including its bounded-approximation
definition, three construction phases, border straightening, triangulation,
and multiresolution discussion. Limits above are stated at the granularity of
the source; this is a bounded prior-art check, not an exhaustive review.

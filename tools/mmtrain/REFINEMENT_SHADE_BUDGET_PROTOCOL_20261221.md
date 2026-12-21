# Fixed-face shaded interaction oracle, 2026-12-21

At exactly the saved 7,872 faces, compare the full three-view integer
resolved grayscale SSE with global optimization of additive per-expansion
image differences and the original saved cut. Reject this interaction
configuration unless the joint solution reduces SSE by at least 5% against
both controls and satisfies the frozen edge and boundary checks. This is
an internal mechanism ablation only. A pass warrants stronger comparisons.

Inherit the [shaded protocol](REFINEMENT_SHADE_PROTOCOL_20261221.md) and
the [coverage checks](REFINEMENT_SUPPORT_PROTOCOL_20261221.md). Use the same
reused source OBJ, three orthographic views, 48 by 48 and four samples.
At pixel p use the squared difference between sums of the four integer
shades for candidate and original. Report unnormalized SSE per view and
pooled. No exposure to additional assets. This is an oracle objective,
with no general rendering or perceptual quality claim.

Compile one table per distinct pixel scope. Enumerate ancestor-compatible
patterns, complete each minimally, and score all pixels in the group.
Use binary expansions with implication constraints and exact telescoping
face count. Continuous nonnegative table weights sum to one per group
and match each binary coordinate in expectation, forcing the unique matching
pattern. This is standard local marginal consistency with integrality
([Sontag et al., section 2](https://raw.githubusercontent.com/mlresearch/r6/main/assets/sontag08a/sontag08a.pdf)).
The [mixed-group MILP](../mmgeo/MIXED_GROUP_CUT_FRONTIER_20261117.md) used
set partitioning and sphere error. The [prior-art audit](../../docs/manymesh/SIGGRAPH_2026_MESH_RENDERING_DELTA_20261222.md)
already excludes a global integer program alone as novel. The operation under
study remains the prior protocol's shade support. The budget solver is a
control and oracle.

Use two additive controls. For each expansion n compute its exact global
SSE change from the minimal cut expanding its strict ancestors, and separately
from a cut fully expanded outside n with n stopped. Compare both to expanding
n by one step, with descendants stopped. Minimize the respective sum of
differences with identical implications and exact faces. Score all cuts by
direct compositing. Use SciPy HiGHS, zero requested relative gap, 120 seconds
per solve. Retain unresolved solves as inconclusive. Require the joint table
objective to match direct replay, and verify all 73 conditional cuts at node
366 with leaves outside, plus saved and extreme cuts, against direct scoring.
Record solver bounds, timing, memory and software versions. Face counts,
directed boundary, duplicate, degeneracy, orientation and edge incidence
must pass before reporting comparative effects. No equal-time claim or
promotion to a method from this diagnostic.

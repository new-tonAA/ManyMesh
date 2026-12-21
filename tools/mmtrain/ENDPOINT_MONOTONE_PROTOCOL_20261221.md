# Strictly decreasing updates and mixed intermediate cuts, 2026-12-21

Use the [normalized six-stage trace](ENDPOINT_FAN_PROTOCOL_20261221.md)
with 1,935 updates. Two increase faces and 25 are neutral. No path of
unchanged groups was monotone. Combine each such update with one different
strict reducer in the same stage in descending deficit then ID order.
Require strictly positive combined savings and no more than 128 faces
on either side. Prefer most shared input vertices, then nearest input
centroid squared distance then ID. This standard batching control may
give disconnected patches. It creates no extra geometry. Use the union
of member dependencies on the quotient graph, with transitive reduction.
A quotient ideal lifts to an ideal of the original dependencies. Stage
order prevents cycles. Reject on any failed pairing or replay.

Store the reversed trace starting with the coarse mesh, using local
indices into the removed patch vertices plus an explicit list of newly
referenced vertices. Include counts, reduced dependency arcs and all
handles. Require exact oriented face sets on all seven snapshots after
decoding and 32 mixed ideals plus the largest principal closure. Compare
storage with two and seven raw and pinned meshoptimizer v1.3 TRIANGLES
index streams in original snapshot order. Count a shared float32 source
position table for every arm. This is offline accounting with no codec
or runtime claim. [Hoppe](https://hhoppe.com/pm.pdf) and the prior
dependency review already cover progressive encoding and local refinement.

## Quality headroom

Measure whether intermediate states of the new representation can improve
the direct whole-mesh meshoptimizer v1.3 results at the same count. Use
the intermediate grid index nearest the midpoint of each multistep interval,
ties toward the finer mesh. This fixes indices 1, 3, 6, 9 and 13. Freeze
all stages outside the interval at their endpoint settings. Inside it,
take the subset of batched operations minimizing summed independent change
in three-view integer SSE from the finer endpoint at the exact target
count. Solve by exact 0-1 knapsack, excluding the later operation on ties.
This is the previous [additive control](REFINEMENT_SHADE_BUDGET_PROTOCOL_20261221.md)
on new feasible sets. No parameter or view search. No claim of optimizing
joint image loss. Reject quota misses before scoring.

Reuse the original Monkey OBJ, pinned simplifier, XYZ views and first-use
positions from the [shaded screen](REFINEMENT_SHADE_PROTOCOL_20261221.md).
Use its stored bounds and the [eight oblique directions](REFINEMENT_VIEW_TRANSFER_PROTOCOL_20261221.md)
with their archived bounds. Use consistent cyclic first-vertex
canonicalization for every arm and reference. Validate each directed
boundary, complete vertex links, uniqueness, winding, area and face count.
Report each view, pooled PSNR, SSIM, achromatic FLIP at 67 ppd, sample
XOR, and 20,000-per-direction sampled geometry and normal metrics as in
the [matched comparison](REFINEMENT_MESHOPT_PROTOCOL_20261221.md).
Only advance the control if at least four of five budgets give at least
5% lower pooled oblique SSE, six strict oblique view wins, and no regression
of mean SSIM, FLIP, sample XOR, sampled mean distance or normal agreement.
Report fit separately. This single reused asset gives no confirmation,
performance, or novelty claim. Stock cluster LOD, CornerSimplifier and
hardware measurements remain required for an eventual method.

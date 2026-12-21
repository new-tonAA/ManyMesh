# Fixed-root representation control, 2026-12-21

Determine whether an alternative with all original root interfaces and
the same per-root quotas can already beat the [forest minimum](REFINEMENT_FOREST_LIMIT_PROTOCOL_20261221.md).
This is a diagnostic using the known locked-group control from
[BC-15](BASE_CUT_BC15_PROTOCOL_20261203.md), with no method claim.

Recover each root's exact source faces from its descendant leaves and
verify the oriented triangle multiset against the OBJ up to cyclic order.
Report how many internal source edges shared between roots are absent
from the whole-mesh witness. Check directed boundary equality of each
node with the union of its immediate children, using exact source IDs.
Missing edges exclude literal reproduction under immutable seams.
They cannot establish a lower bound on the error of different geometry.

For each root separately use the same [pinned module and helper](REFINEMENT_MESHOPT_PROTOCOL_20261221.md)
on its original source faces in OBJ order, with compacted ascending source
indices and the certified joint cut's realized per-root count. Use LockBorder,
error limit 1e6 and one request per root. Reject any quota mismatch,
boundary mismatch, duplicate, degenerate, orientation or nonmanifold edge
failure per root or globally. No retries with different parameters. Inherit
the three fit cameras and all quality metrics from the matched forest replay.
If the pooled integer SSE is strictly below the certified minimum with the
same interfaces, that restricted construction is sufficient to beat the
forest. Otherwise this experiment leaves sufficiency unresolved. This is
a post-hoc diagnostic on a reused development asset.

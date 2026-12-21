# Same-region geometry substitution, 2026-12-21

Repeat the [three-root control](REFINEMENT_ROOT_CONTROL_PROTOCOL_20261221.md)
on the 71 nodes of the certified joint cut. Assign each source triangle
to its unique selected ancestor (possibly itself), keep each node's
actual count, and use the same pinned stock solver, input order, compacted
indices and locked boundary. Require all 71 quotas and directed boundaries
and the same local and assembled face and edge checks. Ineligibility stops
scoring. Report which nodes miss, and retain the source seam count and
whole-mesh missing-edge diagnostic regardless of eligibility.

Measure the same three fit views and frozen metrics if eligible. A strictly
smaller total SSE than 1,635,861 is sufficient to demonstrate headroom
within the existing selected regions. This is an exposed control. It cannot
establish that a different simplifier is optimal within each patch.

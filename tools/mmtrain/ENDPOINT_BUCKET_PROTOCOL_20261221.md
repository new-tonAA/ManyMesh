# Exact interval oracle completion, 2026-12-21

The [recursive screen](ENDPOINT_ORACLE_PROTOCOL_20261221.md) exceeded
500,000 calls at 12,792 and 9,348 faces. Preserve that receipt. Change
only the exact solver to bucket elimination with face savings as an
extra coordinate. The [forest screen](REFINEMENT_SUPPORT_RESULT_20261221.md)
already used elimination. [Dechter](https://arxiv.org/abs/1302.3572)
describes the general framework. This is a solver cross-check on the
identical problem and inputs, with no new algorithm claim.

Eliminate the current minimum-degree variable with fill, breaking ties by
index. Charge each monomial when its first variable leaves and each
removed variable's face savings once. For every assignment of surviving
neighbors keep the least cost for each attainable savings total within
the quota. Incoming messages summarize disjoint eliminated sets so the
correct merge is min-plus convolution. Minimize over each eliminated bit
and combine the terminal components in the same way. Costs can be signed.
Truncation above quota is exact because all savings are positive. Keep
the numerically smallest bit mask on ties. Reject widths above 16 or
more than 4 million retained message entries per instance as unresolved.
Verify against exhaustive small instances and against every solved case
of the previous screen including exact polynomial coefficients, witness
and costs. Preserve the same oblique comparisons, replays and limits.

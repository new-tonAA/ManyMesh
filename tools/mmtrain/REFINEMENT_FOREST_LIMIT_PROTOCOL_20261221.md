# Exact forest limit at matched faces, 2026-12-21

Use the unchanged [meshoptimizer control](REFINEMENT_MESHOPT_PROTOCOL_20261221.md)
from receipt SHA-256
`76ba6bfec441aeccec593344626fce55b95ceb35901644f30612b90f7e8786af`
and the certified joint cut at the same 7,872 faces. Inherit that protocol's
eligibility and metrics. Use the three original optimization views XY, YZ, ZX
and [shading](REFINEMENT_SHADE_PROTOCOL_20261221.md). Recompute direct
triangle rasters and require exact joint per-view integer SSE agreement.
If the external control has strictly smaller pooled SSE than the audited
integer lower bound, rule out every selector of this fixed forest for this
objective and budget. Otherwise the obstruction is unproven. Report the
other metrics descriptively. The mathematical comparison covers only summed
squared four-sample intensity errors. This is an exposed fit comparison.

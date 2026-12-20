# Counter stability diagnostic after the duplicate check

The original [calibration](PROVOKING_COUNTER_PROTOCOL_20261220.md) failed
7 of 84 duplicate comparisons at 64 instances. All 84 single-instance
duplicates agreed. The unique-corner and clipper-input controls passed
in both grids. Preserve every sample. Do not replace the exact gate.

Repeat the statistics draws only. Retain all 14 inputs, streams, grids,
cameras and forward/reversed orders. Take ten pairs per eye (60 draws
per stream and grid per mesh) on the same Vulkan adapter. Use no timing
from this follow-up. Require every unique-corner and input-primitive
count to be correct. For each mesh compare the complete distributions
of duplicate G and D, per-instance scaling, and the six independent
stream counts. Report nonmodal counts and excess magnitude, without
assigning a cause to fluctuations. For a separate typical-count result
require a unique mode above 75% in all cells, equal modes on duplicates
and exact scaling of each mode between grids. Check the conclusion
against the pessimistic and optimistic ratios using all measured
extrema including the original trial. Reject a typical-count conclusion
if these disagree on the 10.67% question or a modal check fails.

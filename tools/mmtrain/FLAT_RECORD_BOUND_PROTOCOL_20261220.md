# Can exact flat normals evade the one-record-per-face limit?

Freeze before screening. Use the [same fourteen cache-ordered parents](PROVOKING_BATCH_RESULT_20261220.md)
and unmodified float32 normals from packed_flat, including signs of zero.
The contract is flat attribute delivery only. A shader reading a unique
face ID is outside scope. Keep every position ID, face order, orientation,
original index width and shader. The counter study left only six calls
above the [conditional lower bound](PROVOKING_COUNTER_RESULT_20261220.md).

- State and operation. One record consists of position ID and a normal
  bit pattern occurring at that position. Cover each position at least
  once and each face by a record with its own label on any one of its
  three positions. Minimize the number of selected records. Assign a
  covering record as first corner by cyclic rotation. Other corners may
  use any selected record at that position.
- Equivalence. A valid draw supplies such a cover after deduplication.
  A position used only by ordinary corners can be given an arbitrary
  incident label at no additional cost. Conversely the assignments above
  realize any cover with at most its size. Single-label ownership of each
  face is sufficient, even when several qualifying records are available.
  A dual packing places nonnegative weights on faces and positions, with
  every candidate record seeing total weight at most one. Sum the coverage
  inequalities to lower-bound the optimum by the ceiling of total weight.
  Use integer weights and verify all constraints after rounding. Match
  a feasible integral cover to certify optimality independently of solver
  status. Retain both bounds if they differ.
- Prior work. [Vulkan flat shading](https://docs.vulkan.org/spec/latest/chapters/vertexpostproc.html#vertexpostproc-flatshading)
  defines the attribute rule. [Shared equal normals](https://community.khronos.org/t/normals-vertices-indices-and-shaders/73307)
  are established practice. [Face matching](https://dspace.library.uvic.ca/bitstreams/d1e9989c-bd50-4295-8ede-2cc90c3864a6/download#page=68)
  and our [nested assignment](NESTED_PROVOKING_PROTOCOL_20261220.md)
  require unique records. The local position-welded screen of 2026-12-13
  changed normals and used smoothing. The local status, gate, roadmap,
  prior-art and tool search found no certificate of the optimum for
  repeated flat labels in these assets. Set cover and dual packing are
  standard. This is a feasibility bound without a method novelty claim.
- Compare G and N with equal record merging and greedy maximum uncovered
  row count followed by reverse deletion. Use the smallest feasible
  baseline on each parent. Allow up to 10 s of integer search per input,
  with a continuous relaxation for lower bounds. Check small examples
  by enumeration. Report full payload 24 bytes per selected record plus
  12 per triangle. Record construction times and the complete certificates.
- Gate. For a hardware follow-up require mean savings of at least 10%
  of N records and 5% of records relative to the strongest feasible
  baseline, averaged within each of seven assets then over assets. If
  even the dual bound misses either gate, close exact reallocation for
  this cohort. If unresolved, retain the gap. These count thresholds
  only screen further work. They cannot establish execution savings.
  No camera, image or GPU test here. A future draw comparison requires
  separate registration against the same source, image and cost gates.

# Minimum indexed records simultaneously across nested face batches

Frozen before testing the algorithm. The previous single-round deletion study
left little reduction from further packing. Here preserve every triangle
and change how a flat per-face attribute is delivered. Test whether the
same index stream can minimize distinct vertex records in each nested
batch, then whether those savings translate to GPU time over strong
provoking-index baselines. This applies to flat attributes only.

## Candidate and duplicate check

- Each triangle requires a distinct provoking index equal to its face
  number. Store its flat attribute together with the position selected
  by rotating that face cyclically. Ordinary corners can read any record
  with their position. No winding reversal, face removal, extra draw,
  decoder or geometry motion. A batch is a node of a laminar family
  (two batches are disjoint or one contains the other).
- [Prior face-to-vertex matching](https://dspace.library.uvic.ca/bitstreams/d1e9989c-bd50-4295-8ede-2cc90c3864a6/download#page=68)
  already assigns provoking vertices by maximum bipartite matching
  and clones for excess faces. [meshoptimizer v1.1](https://github.com/zeux/meshoptimizer/blob/v1.1/src/indexgenerator.cpp)
  chooses a low-valence unused position and remaps other corners to
  the first owner. [Demo invariants](https://github.com/zeux/meshoptimizer/blob/master/demo/main.cpp)
  explicitly check unique face-number indices and cyclic rotations.
  The earlier attribute pulling experiment
  instead reconstructs interpolated corners. The earlier cost-unit audit
  measured duplication costs but did not optimize the assignment.
- The proposed distinction is **simultaneous local matching ranks and
  simultaneous use of the resulting records in one global index stream**.
  Single matching, valence heuristics, flat interpolation and geometry
  replication are established. Priority for the simultaneous result is
  unresolved. This is a research script only.

## Claim

For any batch B, let f count faces, v count incident positions and r
be maximum matching cardinality in its face-position incidence graph.
The minimum number of distinct records referenced by B is f + v − r.
Its f owners are all distinct records. They cover at most r distinct
positions since one face per covered position gives a matching. Every
other position needs its own record. We claim one assignment attains
these lower bounds simultaneously at every node.

Start with one arbitrary incident owner position per face. Visit nodes
bottom up. Within B match one representative owner face per currently
covered position. If this matching is smaller than r, take an augmenting
path from an uncovered position to a nonrepresentative face, stopping
early at any face whose owner position has several owners in B. Change
each path face to own the preceding position. The number of covered
positions in B increases by one. Each incoming position is distinct and
was either absent or previously owned solely by a reassigned face.
In **any subset** of B, k changed faces can lose at most k covered
positions and add k positions distinct from all unchanged owners there.
Therefore no subset loses coverage. Earlier disjoint nodes are untouched
and previously optimal descendants stay optimal. Induct to the root.
This argument does not apply to an overlapping node extending outside B.

For each ordinary corner choose the first owner of its position in the
smallest ancestor batch of that face containing one. If the whole mesh
has none, allocate one shared extra record for the position. Within any
batch containing an owner, every such corner uses an internal owner.
Within a batch without one, every corner of this position uses the same
external record since the first qualifying ancestor is identical. Thus
the same stream realizes f + v − r everywhere. The proof models distinct
indices per batch. Actual GPU cache behavior is outside the theorem.

## Screen

Use all 14 embedded parents from the previous archive (hashes repeated
in the [replay list](sliding_provoking_raw_20261220.json))
with the same 84757 exclusion, licenses, development split, geometry and
boundary. Also test small synthetic incidence systems by exhaustive
enumeration. Check every block with independent maximum bipartite matching.
Use fixed input order and separately a common meshoptimizer vertex-cache
order for every method. Use aligned consecutive blocks of 8, 16, 32, 64,
128 and 256 faces (including partial tails), plus the mesh root. Compare
the upstream greedy stream, the same owners with local corner routing,
global matching with first-owner routing, and the simultaneous algorithm.
Check face ID, cyclic order, position bytes, referenced records and totals.
Report whole payload bytes at float32 position plus normal and uint32
indices. Report runtime separately from independent audits.

Reject the theorem implementation on any mismatch. Require at least 5%
mean reduction in summed 32-face distinct references versus upstream
under common cache ordering and 1% versus just changing routing to
justify a hardware trial of the full assignment. Treat the unoptimized
order as a diagnostic. Freeze a new protocol before rendering. Hardware
evidence must compare identical geometry, explicit flat interpolation
and actual image quality including cyclic-order effects.

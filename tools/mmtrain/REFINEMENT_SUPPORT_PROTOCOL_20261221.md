# Essential refinement variables for raster coverage, 2026-12-21

On the same Monkey forest and samples as the [direct separator screen](CUT_RASTER_SEPARATOR_SCOPE_RESULT_20261221.md),
compare the exact set of observable refinement decisions with raw pixel
scopes, OR circuits and local changes alone, rejecting any coverage mismatch
or a best width above 24 for the XY view. This is a research oracle.

## Mechanism and prior work

- The state is an ancestor-closed set of expanded internal nodes in a forest.
  A single step replaces a frontier node by all immediate children. A child
  expansion implies its parent's expansion. No shared parents, root alternatives
  or extra constraints are allowed in this probe.
- For one sample let C(n) denote the hit bit of node n itself. The bit forced
  under all subtree cuts is F(n) = C(n) at a leaf, otherwise
  C(n) AND (OR of F(child)). For each n take O(n) as the OR of F over
  other roots and all off-path siblings on the root-to-n path.
  Mark internal n exactly when C(n) XOR (OR of C(child)) is true and O(n)
  is false. Compute the sets in two passes with packed sample bits.
- Each mark has a witness. Expand ancestors and choose a missing cut in
  each independent outside subtree. Toggling n changes that bit. Conversely
  every legal one-step change needs the local XOR and no forced outside hit.
  For two ideals agreeing on marks, delete maximal elements of their
  difference down to their intersection, then reverse the deletions on
  the other side. No step touches a mark, so the outputs agree. Thus this
  support is necessary and sufficient among subsets of the original expansion
  coordinates for the sample. The union over four bits is minimal for the
  mask and only sufficient for its popcount. Apply budget restrictions
  **after** finding support on the full ideal family. Fixed-budget slices
  need not be connected. Complete a partial assignment by closing its true
  coordinates upward toward the roots, discarding inconsistent assignments.
- [Danovaro et al., section 2.5](https://www.cs.umd.edu/~hjs/pubs/DanovaroMMGDDMA07.pdf)
  describe closed refinement sets. [Fu, Yu and Malik](https://websrv.cecs.uci.edu/~papers/date05/papers/2005/date05/pdffiles/09a_3.pdf)
  discuss circuit observability don't cares. Both concepts are established.
  [CVR-DP](CUTWISE_VISIBILITY_REACHABILITY_DP_HYPOTHESIS_20261214.md)
  propagates possible masks per budget. [Continuation dominance](CONTINUATION_DOMINANCE_CUT_DP_SCREEN_20261215.md)
  compares rendered states against all future masks. The [OR circuit](AUXILIARY_RASTER_CIRCUIT_SCOPE_RESULT_20261221.md)
  uses node selections and local copies. The difference under study is the
  exact toggle witness and connected-fiber proof giving minimal sample
  support before search. Ordinary variable elimination and Boolean support
  reduction are established. Priority, including against synthesis and
  visibility algorithms, is unresolved.

## Frozen development protocol

Use the existing repository Monkey fixture and geometry-only conversion from
[the graph receipt](CUTWISE_VISIBILITY_DP_REAL_GRAPH_SCREEN_20261214.md)
with first-face-use order. Pin graph, binary and OBJ hashes to the
[direct receipt](../../out/cut-raster-separator-scope-20261221.json).
No new downloads or independent assets. Use its 48 by 48 padded XY view,
four quarter-offset samples, flat opaque white on black. Also report XY+YZ
and XY+YZ+ZX in that order, same bounds rule per view. Rasterize the
original OBJ separately and require exact leaf parity. No depth or shading.
Record every scope, incidence counts, timings, versions, peak memory and hashes.

Compare local XOR and masked XOR with identical binary implication edges,
minimum degree and both minimum fill orders from the direct probe. Require
exact support against exhaustive single-step changes on all 73 subtree
366 cuts with all outside regions held at leaves. Replay the production cut,
root cut, full leaves and 256 seeded random cuts (seed 20261221) on all views.
Stop on any discrepancy. A passing width permits a restricted exact oracle.

For each passing view set minimize raw triangle count at zero per-pixel
resolved error by integer min-sum elimination with unary expansion costs
and implication edges. Backtrack and rerender. Cap any table at 8 GiB
and use a conservative stop at width above 24. Compare against full detail,
the saved cut (report mismatches), and greedy largest saving first, breaking
ties by lower ID, merging immediate frontier siblings only when the whole
result stays exact. Require exhaustive optimum parity on the conditional
366 case. Report raw counts, duplicate and degenerate faces, orientation,
nonmanifold and source boundary checks before interpreting savings.
Reject practical headroom on this fixture below 5% fewer faces than greedy
at identical zero error on the three-view case. This is a proxy for
opportunity only. No equal-time, general image quality, GPU, or novelty
claim follows. Those need stronger comparisons including exact-render beam,
matched QEM, CornerSimplifier and stock cluster LOD, new licensed assets,
full image and geometry metrics and measured complete costs.

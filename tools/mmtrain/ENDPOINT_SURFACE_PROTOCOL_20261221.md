# Nearest-surface diagnostic for the frozen cuts, 2026-12-21

The original sampled-cloud Chamfer and normal tests remain binding.
They can include nearest-point sampling error even on nearly coincident
surfaces. Re-evaluate the same stock, XYZ, diagonal additive and exact
diagonal cuts at the same five face counts with area-weighted deterministic
triangle quadrature against the opposite continuous mesh. Check whether
the signs of the observed distance and normal differences persist.
This is a post-hoc diagnostic, with no change to the transfer decision.

Follow the existing [nearest-triangle control](INSTANCE_SCALE_BARRAMUNDIFISH_SCREEN_20261125.md)
and [surface mapping](SOURCE_SURFACE_NORMAL_TRANSFER_20261217_PROTOCOL.md).
Use three samples per face at permutations of (2/3, 1/6, 1/6), equal
weight within each triangle. Compute the two area-normalized directed
means, then their arithmetic mean. Report distance in source units and
absolute normal dot. An identical oriented face matches itself with zero
distance. Else prefer smallest canonical target face on exact distance
ties. Traverse a binary bounding-box hierarchy, pruning only boxes farther
than a known feasible point. Verify the search by brute force on a
deterministic subset in each direction and test analytic inside, edge and
vertex cases. No floating-point exactness, integrated error bound or
independent confirmation is implied.

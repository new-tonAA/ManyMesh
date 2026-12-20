# Simultaneous optimization over uniformly offset batches

Frozen after [nested batches](NESTED_PROVOKING_PROTOCOL_20261220.md)
missed their [draw gate](nested_gpu_raw_20261220.json). Keep the same
14 development parents, 84757 exclusion, two orders, flat per-face
payload, cyclic-only rotation and face-index constraints. Replace
aligned partitions with a uniformly random starting offset for each
positive integer width W. Clip the first and last batches at the mesh
boundary. Minimize expected distinct references summed over batches.
Use the exact greedy and cache-optimized streams, whole-mesh matching,
local routing and the nested algorithm as controls. Compare at widths
8, 16, 32, 64, 128, 256. Require no regression at any width and at
least 5% mean improvement at width 32 over the nested solution on
cache-ordered inputs to justify repeating the GPU trial. This targets
a mathematical model. No inference that actual hardware realizes it.

[Kerbl et al.](https://www.tugraz.at/fileadmin/user_upload/Institute/ICG/Downloads/team_steinberger/Publications/ShadingRate.pdf)
investigate batch behavior and face ordering. Earlier work on [face
matching](https://dspace.library.uvic.ca/bitstreams/d1e9989c-bd50-4295-8ede-2cc90c3864a6/download#page=68)
already optimizes global owner count. Here the order is fixed and the
chosen variables are ownership and all ordinary references. The new
operation contracts face requirements in a [Rado matroid](https://www.dmlett.com/archive/v14/DML24_v14_pp27-30.pdf)
to maximize retained short gaps, including overlapping windows. Matroid
greedy is classical. Priority of this application is unresolved.

## Argument

Make a node per corner occurrence. There are m = 3F nodes. Each consecutive
pair of uses of an **output record** saves one reference exactly when
the two uses lie in one batch. A gap d in face numbers contributes expected
saving max(0,1−d/W). The total is additive by linearity, without independent
boundary assumptions.

Introduce a common hub. Each face must pick one hub edge to one of its
three occurrences. Allow optional links between occurrences of the same
input position. The union must be a forest. Thus the links form components
with at most one owner each. Feasible link sets form a matroid. In the
graphic matroid on hub edges and links, induce a Rado matroid with one
left item per face having its three hub edges as choices and one left item
per link with that link as its sole choice. Contract the independent set
of all face items. This leaves precisely the desired feasibility test.

Any index stream gives such a forest by connecting consecutive uses of
each output record. Conversely, on the chains of consecutive **input
position** occurrences, any feasible kept subset gives one record per
component, assigned its owner's face number or an extra index when
unowned. Each component is contiguous in the position's occurrence list,
so its exact reuse savings equal the sum over kept links.

There is no loss in restricting to consecutive input occurrences. In
the larger graph, any skipped link of length d is spanned by consecutive
links of lengths at most d. After all such consecutive links are made
available, adding the skipped link cannot raise rank. In any feasible
forest using it, delete it and reconnect the same two tree pieces by
an available edge on the adjacent-occurrence path. The resulting tree
stays acyclic even with the chosen hub edges. Repeat until all skipped
links are eliminated. Therefore greedy in increasing gap order on the
short list attains maximum rank at every gap threshold, giving maximum
expected savings at every width with one stream. The result is for the
average over all offsets, not the optimum for each offset.

Check a second rank identity independently. After admitting every
adjacent gap at most d, let C be the number of link components and r the
maximum matching from faces to these components. The optimal number
of kept links is m − C − F + r. Contracting all admitted links would
leave C components, at most r of which can hold owners. At least F−r
additional components are necessary. Conversely choose a maximum matching,
assign each unmatched face to any incident component (necessarily already
occupied), then split each chain between consecutive owners. This realizes
the bound. Verify at each distinct gap on small systems and at the six
declared thresholds on real meshes. Reject on any failed rank, offset
sum, cyclic, ownership, or brute-force check.

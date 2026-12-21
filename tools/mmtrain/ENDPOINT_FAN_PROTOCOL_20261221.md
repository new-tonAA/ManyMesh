# Fan normalization and dependency audit, 2026-12-21

The [first screen](ENDPOINT_REFINEMENT_PROTOCOL_20261221.md) failed its
simple-boundary requirement. On the 16 adjacent pairs the one failure was
a boundary visiting vertex 2249 twice at 4 to 5. This follow-up keeps all
17 exact snapshots and the same endpoints and 128-face cap. It changes
the admissible patch class, then checks dependencies within that class.
The original simple-disk screen stays closed.

## Normalized disk predicate

For each side of a forced component, give each connected sector of a
vertex link its own temporary copy. A path copy is named by the original
vertex and the ordered start and end neighbors of that directed path.
Require a single connected triangulated disk after this split and the
same directed boundary of named copies. Reject multiple closed fans or a
closed fan sharing a vertex with another sector. This is a combinatorial
check. Coordinates and actual mesh IDs are never split. The normalized
disk homeomorphism descends under identical boundary identifications.
Each substituted link path connects the same ports. New internal edges and
interior vertices must be absent outside, guaranteed within a stage by the
forced groups and the endpoint manifold checks. Reject opposite copies
of the same triangle in distinct groups. This differs from BC-7 only in
how the domains are found. No claim of a new manifold criterion.

## Across stages

Compile each eligible pair as the same forced exchanges, fine to coarse.
For each simplex ID (unoriented face, edge, vertex), order consecutive
updates changing presence, in stage order. A face reversal inside an update
would need separate directed handling. Exclude it here. Edge and vertex
appearance differences use the patch sets. Their differences concern
interiors because rim IDs and edges agree. Record face-only precedence,
face-producer to consumer only, and a conservative barrier on all touched
vertices between successive uses in different stages.

[Danovaro et al., section 2.5](https://www.cs.umd.edu/~hjs/pubs/DanovaroMMGDDMA07.pdf)
describe dependencies when one update removes cells inserted by another.
[Derzapf and Guthe](https://www.mathematik.uni-marburg.de/~derzapf/public/2012/Dependency%20Free%20Parallel%20Progressive%20Meshes.pdf)
study parallel adaption without adjacent split dependencies.
[Hoppe](https://hhoppe.com/vdrpm.pdf) gives split preconditions on neighboring
faces. Multi-Triangulation, independent parallel simplification, and
fixed-domain fan checks are established. The narrower question is a least
partial order for a fixed sequence of normalized disk substitutions with
reused simplex IDs and no per-step legality oracle. The order must admit
the recorded trace and **every** linear extension must be valid. No novelty
inference from this bounded review.

For each presence bit, the events changing it must form a chain. Otherwise
two incomparable events could both be enabled immediately after the union
of their strict predecessor sets. Both must individually be legal and
remain legal in both orders. A bit cannot support two such toggles with
prescribed signs. The trace fixes the chain direction. Conversely, chain
order gives each changed bit its required pre-state. All removed faces
are present, all inserted faces absent, and new internal edges and vertices
absent. Full old interior fans and edges already exhaust their incidences
in a manifold. The matching rim paths preserve complementary links.
Thus induction preserves the mesh for each prefix, including vertex IDs
that disappear and later return. This sufficiency assumes distinct
nondegenerate faces, identical normalized rim, fixed IDs, and that the
recorded stages satisfy the predicate. It covers neither self-intersection
nor error monotonicity. Check whether added chains contribute beyond
ordinary triangle lifetimes on the actual instance.

## Gate

Use the frozen path objective on all 136 pairs, ruling out any mandatory
size over 128 first. Report also the best path enforcing nonincreasing
face counts per operation. Keep nonmonotone events visible. Reject a
schedule with a failed predicate, incorrect replay of any endpoint, or
any invalid combination in the audit. Replay the selected path, 32
deterministic random ideals (seed 20261221, random half of a random
topological prefix as generators, with predecessor closure), and the
principal ideal of the most dependent event. Check directed boundary,
face uniqueness, area and every vertex link. Report actual trace and
predecessors, number of arcs and ordered pairs, critical depth, largest
forced closure, raw bytes of an explicit binary index/operation stream
against the two raw endpoints, build costs and memory. Retain this only
as a representation result unless it also beats a strong matched control
in measured quality and cost with a defensible mechanism distinction.

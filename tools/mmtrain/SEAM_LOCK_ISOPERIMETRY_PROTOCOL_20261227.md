# Seam-lock structure of locked-boundary cluster hierarchies, 2026-12-27

Status: mathematical preflight and exact structural audit on one frozen
instance. It is not a method result, novelty claim, or quality measurement.

## Question

How many vertices of a crack-free mixed cut of a cluster hierarchy are locked
to source positions by construction, and what structural identities connect
that count to the face budget and the number of selected regions? The answer
motivates or bounds future construction mechanisms that trade face allocation
against locked seam length.

## Definitions and identities (exact, combinatorial)

Consider a connected orientable triangle surface with genus `g` and `b0`
boundary edges. For a node `i` selected in a legal cut, let `F_i` be its face
count, `E_i` its edge count, `B_i` its boundary edge count, `V_i` its vertex
count, `V_bi` its boundary vertex count and `I_i = V_i - V_bi` its interior
vertex count, and `chi_i = V_i - E_i + F_i` its Euler characteristic. When
every non-boundary edge of the node has exactly two incident faces,
`3 F_i = 2 E_i - B_i`, and substituting `V_i = I_i + V_bi` gives the exact
identity

```
F_i = 2 I_i + 2 V_bi - B_i - 2 chi_i.
```

For a simple boundary cycle (`V_bi = B_i`) that is a connected disk
(`chi_i = 1`), this reduces to `F_i = B_i - 2 + 2 I_i >= B_i - 2`. For
disconnected or genus-bearing patches the general identity above is used; the
inequality `F_i >= B_i - 2` is then checked per node rather than assumed.

Summing over the `k` selected regions of a cut:

```
sum_i B_i = 2 E_s + b0,        V = F/2 + b0/2 + chi,
```

where `E_s` is the number of internal seam edges (edges shared by exactly two
selected regions), `F = sum_i F_i`, `chi = V - E + F` is the assembled cut's
Euler characteristic, and `V` is the vertex count of the assembled cut (every
non-boundary edge has two incident faces from two nodes; no face is duplicated
and no boundary edge is shared by more than two nodes). Every vertex incident
to an internal seam edge, and every vertex on the external boundary, is treated
as locked by the builder (`lockedVertices` plus `lockBorder`). Let `V_s` be the
number of vertices incident to at least one internal seam edge and `V_e` the
external boundary vertices. The lock fraction is `L = |V_s union V_e| / V`.
Since every seam component with `c` components and `j` junction vertices of
degree at least 3 satisfies `V_s = E_s - j + c_cycles` for its edge-induced
graph, `V_s <= E_s` whenever the seam graph has no isolated vertices, with
equality when it is a disjoint union of cycles or paths.

## Scale model (heuristic, not a theorem)

Define the boundary shape factor `c_i = B_i / sqrt(F_i)`. For a compact patch
of a triangular lattice the hexagonal minimum is `sqrt(6) = 2.449`. If a cut
uses `k` comparably sized regions with `F_i ~ F/k` and shape factor `c`, then

```
sum_i B_i ~ c sqrt(k F),     L ~ c sqrt(k / F) = c sqrt(k) / sqrt(r A),
```

where `r = F/A` is the face ratio and `A` the source face count. The model
predicts that at fixed budget the locked fraction grows as the square root of
the number of selected regions. It is a model, not an inequality: unbalanced
sizes, holes, and nonhexagonal shapes change `c`.

## Frozen audit

`audit_seam_lock_structure.py` reads the frozen Monkey hierarchy graph
`out/cvr-dp-monkey-20261214/position-default/lod_graph.json` and its MMB
`lod_graph.mmb`, verifies for all 417 nodes that the JSON face and boundary
counts equal the triangle-derived values and that `F_i - (B_i - 2) = 2 I_i >= 0`,
reports per-level shape-factor statistics, and computes the exact partition
statistics (face, vertex, boundary, shared-edge, shared-vertex, locked-union
and multiplicity histograms) for the frozen 79-node 7,872-face selected cut and
for the 124-leaf partition. It requires 168 external boundary edges, unique
assembled faces, and no boundary edge shared by more than two selected nodes.
Receipt: `out/seam-lock-structure-20261227.json` (create-only). Reproduction:

```powershell
python -I tools/mmtrain/audit_seam_lock_structure.py
```

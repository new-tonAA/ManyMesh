# Seam-lock structure of the frozen Monkey hierarchy, 2026-12-27

**Decision.** This is a structural audit and a scale model, not a method. It
records the exact combinatorial identities linking cut faces, boundary edges,
internal seam edges and locked vertices, verifies them on all 417 nodes of the
frozen Monkey hierarchy, and measures the exact lock fraction of its
7,872-face cut. No candidate is opened and no quality claim follows.

## Identities verified on all 417 nodes

For a selected node `i` with `F_i` faces, `E_i` edges, `B_i` boundary edges,
`V_bi` boundary vertices, `I_i = V_i - V_bi` interior vertices and Euler
characteristic `chi_i = V_i - E_i + F_i`, every node has each non-boundary edge
incident to exactly two faces, so `3 F_i = 2 E_i - B_i` and

```
F_i = 2 I_i + 2 V_bi - B_i - 2 chi_i.
```

This exact identity held on all 417 nodes (0 failures; `chi` values ranged from
-2 to 4, with 389 nodes of `chi = 1` and 28 nodes of other topology). The
disk special case is `F_i = B_i - 2 + 2 I_i`. The weaker inequality
`F_i >= B_i - 2` also held on all 417 nodes with minimum slack 26 (at levels 1,
3 and 4), so no stored node sits at the face-boundary floor and the floor is
not what bounds the stored node face counts.

Boundary shape factor `c_i = B_i / sqrt(F_i)`: 2.04 minimum across all nodes,
3.838 median across all nodes; per level (median): L0 3.18, L1 3.84, L2 4.13,
L3 3.97, L4 5.96, L5 5.94, L6 4.90, L7 2.83, L8 2.95. Selected nodes have
`c_i` between 3.41 and 7.26, median 4.46.

## Exact lock structure of the 79-node, 7,872-face cut

| Quantity | Selected cut | 124-leaf partition |
|---|---:|---:|
| Nodes / faces | 79 / 7,872 | 124 / 15,744 |
| Assembled vertices | 4,022 | 7,958 |
| Assembled edges / chi | 11,892 / 2 | 23,700 / 2 |
| External boundary edges (loops) | 168 (4) | 168 (4) |
| Sum of node boundary edges | 3,648 | 4,674 |
| Internal shared seam edges | 1,740 | 2,253 |
| Boundary-edge incidence histogram | 168 x1, 1,740 x2 | 168 x1, 2,253 x2 |
| Shared-edge vertices `V_s` | 1,668 | 2,141 |
| Locked vertex union (`V_s` with external boundary) | 1,821 | 2,285 |
| **Locked fraction** | **0.4528** | **0.2871** |

The selected cut's vertex multiplicity across the 79 node lists is
1: 2,354, 2: 1,515, 3: 147, 4: 6, so 1,668 vertices are shared by two or more
regions and 153 of those are junctions of three or four regions. The exact
sum identity `sum_i B_i = 2 E_s + b0` gives `3,648 = 2 x 1,740 + 168`, and
`V = F/2 + b0/2 + chi` gives `4,022 = 3,936 + 84 + 2`; both checks are in the
receipt. Every assembled face is unique, no boundary edge is shared by more
than two selected nodes, and all assembled edges have one or two incident
faces.

Thus almost half (45.3%) of the vertices in this 50%-budget crack-free mixed
cut are locked to source positions by construction, and the 79-node cut has
1,740 internal seam edges versus 2,253 in the leaf partition (merging leaf
groups into 17 level-4 nodes removed 513 seam edges).

## Scale-model check

With `c_eff = sum_i B_i / sum_i sqrt(F_i) = 4.768` and `k = 79`, `F = 7,872`,
the balanced-region model `L ~ c_eff sqrt(k/F)` predicts 0.478 against the
measured 0.453 (the difference comes from seam-junction and multiplicity
effects; the exact identity is the receipt's `(sum B_i - b0) / F = 0.442` for
seam incidences per face). The model is reported as a heuristic scaling
statement only; unbalanced region sizes, regions with holes and nonhexagonal
shapes change `c`. For the 124-leaf partition, `L = 0.287` with the same
formula at `F = 15,744`.

## Limits and reproduction

One frozen development hierarchy and one frozen cut on the repository Monkey
fixture. This audit measures construction structure only. It does not measure
image quality, simplification error, speed, or novelty; the root control and
the 71-region payload control in the
[exact refinement support result](REFINEMENT_SUPPORT_RESULT_20261221.md)
remain the only quality evidence relating seam removal to SSE. A future
construction mechanism that reduces the locked fraction at a fixed face budget
would need its own pre-registered quality and cost gate.

Receipt: `out/seam-lock-structure-20261227.json` (create-only, 0.28 s;
Python 3.12.3, NumPy 2.5.4). Code only uses the standard library plus NumPy.
Reproduction from the repository root:

```powershell
python -I tools/mmtrain/audit_seam_lock_structure.py
```

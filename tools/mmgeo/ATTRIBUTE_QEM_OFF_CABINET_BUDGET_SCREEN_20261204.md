# Attribute-QEM-off cabinet budget screen

Date: 2026-12-04

## Decision

The fixed `attribute-qem=0` control did not produce an eligible matched-face
comparison on the frozen `chinese_cabinet` protocol. All four requested cuts
(35%, 45%, 55%, and 65%) exported the same 10,276-face geometry, while the
default construction's 65% control is 10,184 faces. Because the face budgets
do not match, no image-quality or performance ranking is reported.

This is a budget/eligibility failure, not evidence that disabling attribute QEM
improves or worsens quality. The control is closed for this screen unless a
new, predeclared construction can realize the requested budgets without
post-hoc retuning.

## Frozen inputs and command

- Asset: PolyHaven `chinese_cabinet`, original source hash
  `570d8a1a774a982b9ea057250b8a8781d6c09f3180060ec6a504c400996d1697`.
- Builder: current `main` source, DAG mode, 128/128 clusters, `dag-group=8`,
  balanced tier, ratio 0.7, and `--attribute-qem 0`.
- Command:

  ```text
  mmgeo geometry.obj --mode dag --levels 10 --ratio 0.7 \
    --target-ratio-cut 0.35,0.45,0.55,0.65 \
    --cluster-verts 128 --cluster-tris 128 --dag-group 8 --tier balanced \
    --attribute-qem 0 --dump-format ply --write-dag 1 --write-json 1
  ```

- Binary SHA-256: `42a40c4d8c87c712a097f86139b7e960bb079223cbabf1ec091aab9bd37cc339`.

## Receipt

The output directory is `out/chinese-cabinet-attr0-20261204-v1/`. The graph
reports 15,668 source triangles and 10,276 selected triangles. All four
`selected_ratio_*.ply` files are byte-identical to the selected cut.

| Artifact | SHA-256 |
|---|---|
| `lod_graph.json` | `fcd0aa4e0d4363743943e5b58d8ebb383134bf387df029be3f0869bb3dff9a7b` |
| `lod_graph.mmb` | `df2489e6e1e93ec27a5fdedebebeccadcc9fcB5dd7ce8e13879c8ccf244fe193` |
| `selected.ply` | `cd2ce402bc39ba22a438b748f61db684dfc33dc8b229698d1a251063d961f0fa` |

No hardware or quality measurement was performed because the eligibility gate
failed.

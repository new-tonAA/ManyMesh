# Source face lineage for two Linux DAG builds

The existing Linux `mmgeo` produced different cuts from the archived Windows
builds. Its own MMB, PLY and source OBJ can nevertheless be bound together.
The [cross-build replay](base_cut_bc2_cross_build_replay_20261202.json)
records the binary and output hashes.

| Model | Source faces | Base leaves | Selected nodes | Output faces | Intermediate stages | Merges |
|---|---:|---:|---:|---:|---:|---:|
| Crystalline Iceplant | 13,094 | 121 | 121 | 6,546 | 255 | 0 |
| Ottoman | 4,240 | 38 | 22 | 2,118 | 66 | 6 |

The lineage check verified equal binary and JSON child lists and node face
counts, full coverage of base leaves without a repeated selected descendant,
and exact reconstruction of every original triangle from the leaves and
source vertex table. It matched source triangle slots to leaves uniquely.
The number of original faces owned by each selected node agrees with the
graph's recorded `baseTri`. The exported cut matches the decoded oriented
triangles. Iceplant needed a unique one-to-one rounding match for 11 faces
with a maximum coordinate discrepancy of 7.28e-12 in source units.

These two checked builds provide inputs for a staged simplification test
that uses the actual leaf partition and parent ownership. They are distinct
from the Windows geometry used in BC-1 through BC-4. This preflight supplies
source correspondence only. A staged experiment still has to check every
coarse quota, boundary and output topology before comparing images.
All 321 stage budgets shrink by an even number of faces and thus pass the
necessary count condition for ordinary two-face collapses.

The verified inputs and array sidecar hashes are in the
[lineage receipt](linux_dag_lineage_preflight_20261202.json). On this
workstation the byte-for-byte sidecars are stored under
`out/base-cut-bc2-ancestry-preflight-20261202/source_slots_staged/`.

```sh
python tools/mmtrain/verify_linux_dag_lineage.py \
  --pair out/polyhaven-candidate-intake-20261124/crystalline_iceplant/geometry.obj \
    out/base-cut-bc2-ancestry-preflight-20261202/crystalline_iceplant \
  --pair out/polyhaven-expansion-20261124/Ottoman_01/geometry.obj \
    out/base-cut-bc2-ancestry-preflight-20261202/Ottoman_01 \
  --out out/lineage-reproduction.json --ownership-dir out/lineage-source-slots
```

# Per-triangle tile-footprint grouping screen (2026-12-04)

## Decision

Close `--triangle-tile-grouping` as a quality--cost candidate. Replacing each
node's projected bounding-sphere footprint with a conservative union of its
projected triangle bounds changed the bronze geometry, but the quality signal
did not translate into a cost reduction. Armchair was exactly the existing
selected geometry; bronze improved FLIP/SSIM slightly while becoming slower and
losing PSNR. The full gate is **0/2**.

This is a renderer-independent construction control, not a SIGGRAPH method.
The option remains research-only and off by default. No public `.mmb` format or
renderer API changed.

## Mechanism

The earlier tile-aware grouping scored a candidate by the union of projected
16x16 tiles covered by each node's bounding sphere. This control projects every
triangle in each node, takes a conservative screen-space triangle bounding box,
and unions those tiles over the frozen views. Group growth then minimizes the
same tile-footprint delta and deterministic distance/id tie-breaks. Triangles
whose vertices cross the near plane conservatively occupy the full view. The
construction leaves simplifier, attribute, topology, boundary, and crack-free
checks unchanged.

Enable it with:

```text
mmgeo ... --tile-aware-grouping 1 --triangle-tile-grouping 1
```

## Frozen protocol and results

Both assets used the checked-in Poly Haven sources, DAG mode,
`levels=10`, `ratio=0.55`, `target-ratio-cut=0.55`, 128/128 clusters,
`dag-group=8`, `tier=balanced`, the same three grouping views, and a 1,337- or
922-face selected cut. Hardware scoring used Intel Iris Xe/D3D12,
driver `31.0.101.4502`, 256x256 grayscale 4x MSAA, three eyes, and three
batches of 16 timestamped frames. Meshoptimizer is the strongest same-face
control; the source mesh is the reference.

| Asset | Arm | Faces / draws | Mean PSNR | Mean SSIM | Mean LDR-FLIP | Mean silhouette XOR | GPU p50 (ms) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| chinese_armchair | meshoptimizer | 1,337 / -- | 39.1457 | 0.996912 | 0.0078751 | 0.0005391 | -- |
| chinese_armchair | ManyMesh baseline | 1,337 / 33 | 33.274823 | 0.991166 | 0.0122433 | 0.00255839 | 0.131823 |
| chinese_armchair | triangle footprint | 1,337 / 33 | 33.274823 | 0.991166 | 0.0122433 | 0.00255839 | 0.131953 |
| bronze_ray_statue | ManyMesh baseline | 922 / 6 | 38.554348 | 0.997018 | 0.00317012 | 0.000401815 | 0.109661 |
| bronze_ray_statue | triangle footprint | 922 / 9 | 38.481412 | 0.997164 | 0.00296998 | 0.000401815 | 0.112266 |

Armchair's normalized selected PLY is byte-identical to its existing ManyMesh
baseline; its draw pass is **0.10% slower** in this capture. Bronze changes the
geometry and improves mean FLIP by **0.00020014** and mean SSIM by **0.000146**,
but loses **0.072936 dB** PSNR, is **2.37% slower**, and increases the selected
draw count from 6 to 9. The quality floor and the 5% cost floor therefore both
fail for bronze; no asset passes the complete gate.

## Reproduction

```sh
cmake --build /root/ManyMesh-build --target mmgeo test_manymesh --parallel 2
mmgeo <asset>/geometry.obj --out <out> --mode dag --levels 10 \
  --ratio 0.55 --target-ratio-cut 0.55 --cluster-verts 128 \
  --cluster-tris 128 --dag-group 8 --tier balanced \
  --tile-aware-grouping 1 --triangle-tile-grouping 1 \
  --dump-format ply --write-dag 1 --write-json 1
python tools/mmgeo/recompute_ply_normals.py <out>/selected.ply <out>/selected_fair.ply
python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate source=<source_fair.ply> \
  --candidate baseline=<baseline_fair.ply> \
  --candidate triangle=<out>/selected_fair.ply \
  --output <out>/multiview_hardware.json
```

## Receipts

| Artifact | SHA-256 |
| --- | --- |
| Armchair graph JSON | `0A2CA78518A91076A45C5E613A792FB7C8B98C6084D5B99A19344600C330D63C` |
| Armchair MMB | `92B043FB8C9C4441EDE4D5E2EDF1D78AC0AF6A89DA66833D684440EE4BD4C441` |
| Armchair selected fair PLY | `FA59D8D9D504A4F485270728585DACC88779E4A5708CDE5A68DBA34D6C8CD6C8` |
| Armchair hardware receipt | `C29F4D7A72CD1A17C187CA1C6E015BCB866935CD9066A95424E32BAF2E9AD266` |
| Bronze graph JSON | `71CB255DC0008C1224145B5702967A2667FB922EE21783DEF0D0688E9FA19BA1` |
| Bronze MMB | `501BBFDFA91A70E2906578E2C089554A20A39BBEF64A7A833BF5BEC08B5B0EBD` |
| Bronze selected fair PLY | `351C796050C3F956AF0383D423945C6C27E1E4A03FB8ADFCDF8A3B78B927EBC6` |
| Bronze hardware receipt | `E2E900D798401A800AEF0659C289E28FD5E9542F9F39CE33DBA835440B213041` |

The experiment is an offscreen desktop draw-pass measurement, not complete
frame time, phone performance, power, or held-out asset evidence. The geometry
and hardware receipts retain source and script hashes and the exact adapter.

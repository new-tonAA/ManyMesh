# Boundary-pressure grouping screen (2026-12-04)

## Decision

Close `--boundary-pressure-grouping` as a quality--cost candidate. The policy
did create different selected geometry on both assets. It was effectively
neutral on armchair and faster on bronze, but the bronze speedup came with a
measurable image-quality regression. No asset passed the complete gate.

This is a development hardware negative result, not a SIGGRAPH method. The
research switch remains off by default for auditability; no `.mmb` format,
renderer API, or production default changed.

## Mechanism

During adjacent group growth, each candidate is scored by the number of
canonical source vertices it shares with the current members (unlocking those
vertices from an inter-group lock), then by the number of candidate vertices
that remain shared with nodes outside the trial group (boundary pressure),
then by projected tile delta, distance, and node id. The policy uses no tuned
scalar and leaves simplifier quality, topology, boundary, attribute, and crack
checks unchanged. Unlike the earlier quality-cost grouping policy, its primary
signal is vertex-lock pressure rather than shared-edge release per tile.

The option is only enabled with:

```text
mmgeo ... --boundary-pressure-grouping 1
```

## Frozen protocol

Both runs used the same checked-in Poly Haven geometry, DAG mode, `levels=10`,
`ratio=0.55`, `target-ratio-cut=0.55`, `cluster-verts=128`,
`cluster-tris=128`, `dag-group=8`, `tier=balanced`, and the same canonical
three-view grouping setup. The baseline is the existing ManyMesh selector at
the same selected face count. Hardware scoring used Intel Iris Xe/D3D12,
driver `31.0.101.4502`, 256x256 grayscale 4x MSAA, three fixed eyes, and
three batches of 16 timestamped frames. Source geometry was the reference.

| Asset | Arm | Faces / draws | Mean PSNR | Mean SSIM | Mean LDR-FLIP | Mean silhouette XOR | GPU p50 (ms) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| chinese_armchair | baseline | 1,337 / 33 | 33.274823 | 0.991166 | 0.0122433 | 0.00255839 | 0.131094 |
| chinese_armchair | pressure | 1,337 / 33 | 33.274823 | 0.991166 | 0.0122433 | 0.00255839 | 0.131198 |
| bronze_ray_statue | baseline | 922 / 6 | 38.554348 | 0.997018 | 0.00317012 | 0.000401815 | 0.109531 |
| bronze_ray_statue | pressure | 922 / 9 | 37.856396 | 0.996382 | 0.00438779 | 0.000411987 | 0.106719 |

Armchair's image metrics are identical after normal recomputation. Across two
paired captures its GPU p50 was **0.08--0.48% slower**. Bronze was only
**2.57--3.23% faster** across the two captures, below the 5% cost threshold.
This timing variation does not establish a stable cost win. In both captures bronze loses
**0.697952 dB** PSNR, **0.000637 SSIM**, and gains **0.001218 LDR-FLIP**. The
predeclared gate requires no image regression and at least 5% lower GPU p50;
the result is therefore **0/2 complete gates**. The bronze draw count also
increases from 6 to 9, so this is not a draw-count win.

## Reproduction

```sh
cmake --build /root/ManyMesh-build --target mmgeo test_manymesh --parallel 2
mmgeo <asset>/geometry.obj --out <out> --mode dag --levels 10 \
  --ratio 0.55 --target-ratio-cut 0.55 --cluster-verts 128 \
  --cluster-tris 128 --dag-group 8 --tier balanced \
  --boundary-pressure-grouping 1 --dump-format ply --write-dag 1 --write-json 1
python tools/mmgeo/recompute_ply_normals.py <out>/selected.ply <out>/selected_fair.ply
python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate source=<source_fair.ply> \
  --candidate baseline=<baseline_fair.ply> \
  --candidate pressure=<out>/selected_fair.ply \
  --output <out>/multiview_hardware.json
```

## Receipts and limits

| Artifact | SHA-256 |
| --- | --- |
| Armchair graph JSON | `3AB132619475FE71E0EE2B674E36717E9EB29AE74506B4D6D1E38188353C1946` |
| Armchair MMB | `767801853D251AD93E8ACE024A24BBD51276B8AFD0685E0FF16F82359BBCBAB6` |
| Armchair selected fair PLY | `4409B150E70148A43DD5E14D00B6A8A0790192EA2A6F95E428536F62F193B760` |
| Armchair hardware receipt | `7976B0EA83A8B486E7F9EDEFCBB426B8CC5487B3AEEE9F387551CF3E1ECEB62A` |
| Bronze graph JSON | `D7C04A7D1F587434887BF43D4D930CFDAC7CA1873C74FB0B7A0366E91A1F329D` |
| Bronze MMB | `728078740D1A08E1C96DAB43682F6BBAA1A177E46FD2AF7321B8A1E8DA95F4D8` |
| Bronze selected fair PLY | `B53AB04F672C4AFC2AC0D63DDE40306459B13B43CE58644B323C1EE309680C7E` |
| Bronze hardware receipt | `C381C2D3F121007A36BC85199E2C35E52F01A1FBFE7B344133F6AC3534D426AB` |
| Armchair repeat-2 hardware receipt | `B2FE724E7E504A22687273A5C200AACBC0456B8F2D7C628CB61F4662F01D75AA` |
| Bronze repeat-2 hardware receipt | `1A31D2C9B81620FE00F4CA03A0FC27FF39DD97EDD10170AEA54260E1790047C2` |

The armchair source, bronze source, baseline meshes, and all script/source
hashes are embedded in the two JSON receipts. This is still an offscreen
desktop draw-pass measurement, not complete-frame timing, phone performance,
power, or held-out asset evidence. The result does not justify a public format
or renderer integration.

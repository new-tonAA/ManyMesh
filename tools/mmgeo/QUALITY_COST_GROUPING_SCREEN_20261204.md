# Quality-cost grouping screen (2026-12-04)

## Decision

Close the `--quality-cost-grouping` hypothesis. It grows an adjacent DAG
group by maximizing the exact ratio

```text
new shared canonical edges / (new projected tiles + 1)
```

at each step. The numerator is a quality-unlocking proxy: shared edges become
interior to the parent and can be simplified. The denominator is the existing
multi-view tile-footprint proxy. Ratio comparison is integer-only and has no
tuned scalar weight. The option is research-only and does not change the
default builder, `.mmb` format, or renderer API.

The policy did not produce a quality-preserving cost win on either frozen
development asset:

| Asset / arm | Faces | Mean PSNR (dB) | Mean SSIM | Mean LDR-FLIP | Silhouette XOR | GPU p50 (ms) | Result |
|---|---:|---:|---:|---:|---:|---:|---|
| Armchair meshoptimizer control | 1,337 | 39.1457 | 0.996912 | 0.0078751 | 0.0005391 | 0.126094 | control |
| Armchair quality-cost grouping | 1,337 | 33.2748 | 0.991166 | 0.0122433 | 0.0025584 | 0.130078 | **fails** |
| Bronze ray meshoptimizer control | 922 | 45.8849 | 0.999258 | 0.0015852 | 0.0001424 | 0.109661 | control |
| Bronze ray quality-cost grouping | 922 | 38.3685 | 0.997074 | 0.0030457 | 0.0004222 | 0.112344 | **fails** |

Against meshoptimizer, the armchair candidate is **−5.8709 dB** and **+3.16%**
GPU p50; bronze ray is **−7.5164 dB** and **+2.45%** GPU p50. Bronze also
loses 0.1858 dB and is 2.23% slower than the existing ManyMesh cut. The
armchair output is byte-identical to the earlier tile-aware grouping output,
so the new numerator did not change that hierarchy's selected geometry.

The quality floor requires no lower PSNR or SSIM, no higher LDR-FLIP or
silhouette XOR, and at least 5% lower GPU-pass p50 than meshoptimizer. The
screen passes **0/2** full gates. This is a construction failure, not evidence
that the metric is useful on a phone.

## Frozen protocol

- Assets: PolyHaven `chinese_armchair` and `bronze_ray_statue`, the same
  development assets and source meshes used by the preceding tile-aware screen.
- Builder: 128/128 clusters, `dag-group=8`, 10 requested levels, ratio 0.55,
  balanced quality gate, target cut 0.55, fixed tile size 16.
- Views: the existing three deterministic grouping views and the existing
  three-view hardware scorer, 256x256, 4x MSAA, 16 frames x 3 batches.
- Hardware: Intel Iris Xe Graphics, D3D12, driver `31.0.101.4502`.
- Control: same-face normal-parity meshoptimizer cut; the existing ManyMesh
  cut is included as a diagnostic, not as the primary gate.

Reproduction:

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /bin/bash -lc `
  '/root/ManyMesh-build/tools/mmgeo/mmgeo <asset>/geometry.obj `
  --out /mnt/e/ManyMesh/out/<asset>-quality-cost-grouping-20261204 `
  --mode dag --levels 10 --ratio 0.55 --target-ratio-cut 0.55 `
  --cluster-verts 128 --cluster-tris 128 --dag-group 8 --tier balanced `
  --quality-cost-grouping 1 --dump-format ply --write-dag 1 --write-json 1'

python tools/mmgeo/recompute_ply_normals.py \
  out/<asset>-quality-cost-grouping-20261204/selected.ply \
  out/<asset>-quality-cost-grouping-20261204/selected_fair.ply

python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --candidate source=<source_fair.ply> \
  --candidate meshoptimizer=<meshopt_fair.ply> \
  --candidate quality_cost=out/<asset>-quality-cost-grouping-20261204/selected_fair.ply \
  --output out/<asset>-quality-cost-grouping-20261204/multiview_hardware.json \
  --frames 16 --batches 3
```

## Implementation and receipts

The research switch remains available only to make the negative result
reproducible; it is off by default and is not a production recommendation.

| Artifact | SHA-256 |
|---|---|
| `libs/manymesh/include/manymesh/LodGraph.h` | `1FBE7CE0013A08667D98BDAC9B4C72F4F591EAD2D465D81ED125181DAA8FBF39` |
| `libs/manymesh/src/LodGraph.cpp` | `3E23BB1424939993DF43AB87DE28517E06EC6BAD8F0E7D1739EF19B5B012562E` |
| `tools/mmgeo/src/main.cpp` | `E117098B823BC178DDEAD6C6E4E220FE0FC81A3FB0B3D3A78F6F8F6059540DE6` |
| armchair DAG JSON | `3AB132619475FE71E0EE2B674E36717E9EB29AE74506B4D6D1E38188353C1946` |
| armchair normalized selected PLY | `4409B150E70148A43DD5E14D00B6A8A0790192EA2A6F95E428536F62F193B760` |
| armchair hardware receipt | `056F88662CF248BAA3F3A9A5B5477448B957B9B27F930B82AA125A665E89B5EE` |
| bronze DAG JSON | `F13302134C38134FAA53F7743A301AA7B5DAD27CD846FE534FE8F59FF0B14274` |
| bronze normalized selected PLY | `C85007F861E5B147D41A64C7AF94948F67FEFAEDF3DCDFF3D328363B78BEB787` |
| bronze hardware receipt | `A65619D0AA428E03BDCD5E06733C68AE1CBB0F0A309DDC499C2244BEFE372569` |

The WSL build of `mmgeo` and `test_manymesh` succeeded. The native suite ran
98 tests: 97 passed and one optional HTTP Range test was skipped because its
URL was not configured. This desktop receipt is not mobile evidence.

## Disposition

Do not tune the ratio, tile size, or shared-edge definition on these assets.
The next permitted method experiment must alter parent geometry or cluster
construction in a way that can be scored with frozen worst-view image receipts
and complete GPU cost. If that experiment also fails, the defensible output is
the benchmark/negative-result study rather than a SIGGRAPH method claim.

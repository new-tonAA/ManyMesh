# Geometry codec rate–distortion recheck (2026-12-05)

This is a reproducibility recheck of the eight-model Thingi10K validation
screen in [the 2026-11-22 report](GEOMETRY_CODEC_RATE_DISTORTION_20261122.md).
The original receipt referenced a codec helper whose source hash is not the
helper currently available in this checkout, so this run is recorded as a new
receipt rather than silently replacing the historical result.

## Frozen comparison

- Eight hash-pinned validation meshes from
  `out/thingi10k-metadata/meshes/download_manifest.json`.
- Full source geometry and a 70% meshoptimizer simplification.
- Draco 1.5.7 Edgebreaker and meshoptimizer 0.18.1, at 8/11/14/20 position
  bits, with the same eight orthographic views, 192×192 raster, four samples
  per pixel, PSNR/SSIM/LDR-FLIP, topology checks, and 11 warm decodes.
- WSL2 Ubuntu `ManyMesh-Ubuntu-D`, Python 3.12.3, NumPy 2.3.4, Node.js
  22.16.0. This remains a CPU geometry-payload measurement, not a phone or
  complete-frame GPU result.

## Rechecked aggregate

The current helper reproduces the historical quality and byte trend. Medians
are over the feasible assets at each precision; infeasible topology rows stay
in the raw receipt but are not quality claims.

| Geometry / bits | Feasible assets | Median bytes Draco / meshopt | Draco / meshopt bytes | Median decode ms Draco / meshopt | Median LDR-FLIP Draco / meshopt |
|---|---:|---:|---:|---:|---:|
| Full / 14 | 4/8 | 8,444 / 14,277 | 0.683× | 0.382 / 0.267 | 0.000553 / 0.000553 |
| Full / 20 | 8/8 | 13,262 / 19,692 | 0.696× | 0.438 / 0.371 | 0.0000148 / 0.0000148 |
| 70% cut / 14 | 6/8 | 6,354 / 10,351 | 0.675× | 0.294 / 0.215 | 0.001573 / 0.001572 |
| 70% cut / 20 | 7/8 | 9,803 / 14,296 | 0.705× | 0.314 / 0.242 | 0.001454 / 0.001454 |

At 20 bits, Draco therefore saves about 30% bytes on both full and simplified
geometry, while its median decode is about 18–29% slower in this recheck. This
is a codec baseline and does not establish a ManyMesh method or a mobile
performance claim. It also excludes normals, UVs, materials, GPU upload, and
transport framing.

## Reproduction and hashes

```sh
cd /root/ManyMesh
PATH="$PWD/out/stream-rate-distortion-preflight-20261127/84736/bin:$PATH" \
  /root/ManyMesh-build/pytorch3d-cpu-venv/bin/python \
  tools/mmtrain/bench_geometry_codecs.py \
  --manifest out/thingi10k-metadata/meshes/download_manifest.json \
  --out out/geometry-codecs/recheck-20261205.json
```

| Artifact | SHA-256 |
|---|---|
| Recheck receipt | `426B9E40791727024724EBB9363B269C57BB1EAC2CFAA78A251ABA7BD5F5646A` |
| Current codec helper | `1C87D596D190F85E5EA35342B1C30D652C32FF01BC0E2FE1C2EB2E190EEF9E0D` |
| Benchmark script | `3D3D985ABC3FC5B73B9C7DB045B556B28A93D8F5398FB8B0784CD84810233872` |

The historical 2026-11-22 receipt remains immutable; this recheck does not
claim bit-for-bit reproduction of its missing helper source.

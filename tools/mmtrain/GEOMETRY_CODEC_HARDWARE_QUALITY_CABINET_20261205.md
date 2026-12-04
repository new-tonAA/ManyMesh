# Decoded Draco hardware quality screen (2026-12-05)

This is a diagnostic quality check for the geometry-only codec baseline. It
does not claim a new ManyMesh method. A 20-bit Draco payload was decoded from
the saved Chinese-cabinet cut, normals were recomputed only so the existing
Iris Xe harness could render it, and the result was compared with the original
source and an exact-face meshoptimizer cut.

## Frozen comparison

- Asset: `chinese_cabinet` development asset; source is the imported
  15,668-face mesh. The selected cut has 7,834 faces and 4,472 input vertices.
- Candidates: decoded Draco 20-bit geometry (7,834 faces, 4,474 decoded
  vertices) and an exact 7,834-face meshoptimizer cut.
- Hardware: Intel Iris Xe integrated GPU, D3D12 driver `31.0.101.4502`.
- Raster: 256x256, four samples per pixel, three fixed eyes, 16 frames and
  three timing batches. The first candidate (`source`) is the reference.
- Metrics: p50/p95 GPU pass time, PSNR, SSIM, LDR-FLIP, and silhouette XOR.
  CPU codec decode is reported separately and is not inside the GPU timestamp.

## Result

| Candidate | Faces | p50 GPU ms | Mean PSNR dB | Worst PSNR dB | Mean SSIM | Mean LDR-FLIP | Mean silhouette XOR |
|---|---:|---:|---:|---:|---:|---:|---:|
| Source reference | 15,668 | 0.19242 | inf | inf | 1.000000 | 0.000000 | 0.000000 |
| Draco 20-bit, decoded + recomputed normals | 7,834 | 0.13539 | 27.2205 | 27.0227 | 0.936347 | 0.051278 | 0.00013733 |
| Meshoptimizer, exact face count | 7,834 | 0.16505 | 48.4063 | 47.2725 | 0.995762 | 0.001036 | 0.00000509 |

The decoded Draco pass is 29.6% faster than the source GPU pass, but it is
21.19 dB below the same-face meshoptimizer control and has 0.05024 higher
mean LDR-FLIP. Meshoptimizer is 14.2% faster than the source while retaining
the much stronger image metrics. Thus this screen does not show a
quality-preserving performance win; the dominant problem remains the selected
geometry cut, not a missing codec bit setting. The Draco CPU decode median was
0.8396 ms and is excluded from the GPU figures, so no complete-frame or phone
claim follows.

This is also not an attribute-complete production payload. The decoded PLY has
no source normals, UVs, material IDs, or submesh IDs; recomputed normals are a
rendering diagnostic. The separate [attribute-byte floor](GEOMETRY_CODEC_ATTRIBUTE_FLOOR_20261205.md)
shows why geometry-only byte totals cannot be presented as final asset bytes.

## Reproduction

Run in `ManyMesh-Ubuntu-D` using the pinned codec bridge:

```sh
cd /root/ManyMesh
PATH="$PWD/out/stream-rate-distortion-preflight-20261127/84736/bin:$PATH" \
  /root/ManyMesh-build/pytorch3d-cpu-venv/bin/python \
  tools/mmtrain/export_geometry_codec_ply.py \
  --input out/chinese-cabinet-frontier-20261212/selected_complete.ply \
  --codec draco --bits 20 \
  --output out/chinese-cabinet-frontier-20261212/selected_draco20_geometry.ply

/root/ManyMesh-build/pytorch3d-cpu-venv/bin/python \
  tools/mmgeo/recompute_ply_normals.py \
  out/chinese-cabinet-frontier-20261212/selected_draco20_geometry.ply \
  out/chinese-cabinet-frontier-20261212/selected_draco20_geometry_normals.ply
```

The hardware harness was then run on Windows against the already-produced
PLY files:

```powershell
python tools/mmgeo/bench_multiview_quality_floor_gpu.py `
  --asset chinese_cabinet --device "Iris(R) Xe" --backend D3D12 `
  --candidate source=out/chinese-cabinet-frontier-20261212/source_imported.ply `
  --candidate draco20=out/chinese-cabinet-frontier-20261212/selected_draco20_geometry_normals.ply `
  --candidate meshoptimizer=out/chinese-cabinet-frontier-20261212/meshopt_exact_7834.ply `
  --output out/chinese-cabinet-frontier-20261212/codec_gpu_quality.json `
  --size 256 --frames 16 --batches 3
```

| Artifact | SHA-256 |
|---|---|
| Export script | `6BF08D310868CD12C6F5820A768084C4EE2A1DF98CE90F92904DF4D58D2C8C3F` |
| Decoded geometry PLY | `A19083F157FE38B5115643EAF6214F1617E2D364E2F924566A09E626807EE0E6` |
| Decoded geometry receipt | `4A0D80747B3BF90965F33C01CAE08B3A6BD64EB30AE91FDBA4E3419ECE4380D9` |
| Recomputed-normal PLY | `4E006755A9D361859D245A6E35C8C74A1F0634B73DAD0FFD425AD94480239348` |
| GPU quality receipt | `FE1E71045C4F0373C50FF32BB61197E2C054DE6554FE224C65AA580B8F9FB11A` |

The receipt is a desktop calibration on one development asset. It is not
held-out evidence, a power measurement, a mobile result, or a SIGGRAPH gate
pass. The active ManyMesh direction therefore remains the single
quality-constrained cost-aware cut; codec-only geometry numbers stay a
baseline.

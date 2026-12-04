# Quality-first simplification candidate screen — 2026-12-05

## Decision

**Closed (0/2 complete gates).** Ranking acceptable simplification candidates
by measured geometric error before triangle count is a useful diagnostic, but it
does not recover the quality lost by the current clustered hierarchy. It is not
enabled by default and is not a SIGGRAPH or mobile result.

## Frozen question and protocol

The current simplifier can produce up to three legal candidates for one unit:
attribute-aware QEM, corner/ seam simplification, and meshoptimizer QEM. The
production tie-break prefers fewer triangles within the existing five-percent
triangle slack, then attribute error. The research arm (`--quality-first 1`)
keeps the same gates and budget, but within that slack prefers the candidate
with the lower measured maximum geometric error (`LodLevel::worldError`) before
the existing attribute and triangle tie-breaks. No topology, boundary, locked
vertex, or quality threshold was relaxed.

- Assets: hash-pinned PolyHaven `chinese_armchair` and `bronze_ray_statue`.
- Cut targets: 1,337 and 922 faces respectively; the selected cuts hit those
  counts exactly.
- DAG settings: 128 vertices / 128 triangles per cluster, `dag-group=8`, ten
  levels, ratio 0.55 (armchair) or 0.50 (bronze), balanced tier, split charts.
- Reference and controls: original imported source first, same-face
  meshoptimizer cut, current default ManyMesh cut, and `--quality-first 1`.
- Views and raster: the three fixed eyes in
  `bench_multiview_quality_floor_gpu.py`, 256×256, 4× MSAA, three batches of
  16 frames on Intel Iris Xe / D3D12 (driver `31.0.101.4502`).
- Gate: no worse mean or worst-view PSNR, SSIM, LDR-FLIP, or silhouette XOR
  than meshoptimizer, and at least 5% lower p50 GPU time.

## Results

### Chinese armchair

| arm | faces | mean PSNR (dB) | mean SSIM | mean LDR-FLIP | mean silhouette XOR | p50 GPU (ms) |
|---|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,337 | 39.1457 | 0.996912 | 0.0078751 | 0.0005391 | 0.12503 |
| default ManyMesh | 1,337 | 33.2748 | 0.991166 | 0.0122433 | 0.0025584 | 0.13068 |
| quality-first | 1,337 | 33.3977 | 0.991165 | 0.0128523 | 0.0027415 | 0.12901 |

Quality-first gains only **+0.1229 dB** over the default cut, while SSIM,
LDR-FLIP, and silhouette XOR worsen. It remains **5.7480 dB** below the
matched meshoptimizer control and is **3.19% slower**.

### Bronze ray statue

| arm | faces | mean PSNR (dB) | mean SSIM | mean LDR-FLIP | mean silhouette XOR | p50 GPU (ms) |
|---|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 922 | 45.8849 | 0.999258 | 0.0015852 | 0.0001424 | 0.11047 |
| default ManyMesh | 922 | 38.5077 | 0.996865 | 0.0031267 | 0.0003866 | 0.10836 |
| quality-first | 922 | 39.2239 | 0.996948 | 0.0030717 | 0.0003408 | 0.10987 |

Quality-first gains **+0.7162 dB** over the default cut and improves the three
non-PSNR metrics, but still trails meshoptimizer by **6.6610 dB** and does not
reach the five-percent cost gate. The result is therefore asset-sensitive,
not a transferable quality floor.

## Reproduction

The source and candidate builds use the current `mmgeo` binary. Add
`--quality-first 1` to the ordinary DAG command; omit it for the control. Then
normalize all three PLYs with `recompute_ply_normals.py` and run
`bench_multiview_quality_floor_gpu.py` with the source first. The raw local
receipts are under `out/armchair-quality-first-20261205/` and
`out/bronze-qfirst-20261205/` (ignored build artifacts).

The implementation adds only a research-only `SimplifyOptions::qualityFirst`
tie-break; the public `.mmb` format and renderer API are unchanged.

## Decision and next gate

Close this candidate. A local ranking change cannot overcome the clustered
boundary/placement deficit; the next algorithm must change the hierarchy
representation or construction objective, not add another candidate weight.
The two assets are development evidence only, and no phone, complete-frame,
or SIGGRAPH claim follows.

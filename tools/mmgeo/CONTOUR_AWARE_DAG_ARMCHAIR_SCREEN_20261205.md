# Contour-aware legal-cut screen: Chinese armchair — 2026-12-05

## Decision question

Can a contour-weighted, exact-budget selector recover the quality lost by the
current fixed-DAG cut without adding triangles or runtime geometry? The probe
keeps the saved 150-node DAG and all legal boundaries fixed. It assigns each
node a deterministic multi-view proxy from projected area, accumulated error,
and grazing-normal fraction, then solves an exact triangle-budget dynamic
program. This is a hypothesis test, not a novelty claim.

The closest earlier control is the repository's 64-view contour-priority QEM
screen, whose fixed `lambda=1` queue multiplier failed its FLIP gate across 18
development assets and is closed. This probe is different in mechanism—it
selects a legal existing DAG cut rather than changing a QEM collapse queue—but
that distinction does not establish novelty.

## Frozen protocol

- Asset: PolyHaven `chinese_armchair`, source OBJ SHA-256
  `31ed6ab5cfe394f7607e8a19abc37764514c1a3abfbbd2ac54b080d64d26cd23`.
- DAG: saved default 128/128, `dag-group=8`, graph SHA-256
  `0a2ca78518a91076a45c5e613a792fb7c8b98c6084d5b99a19344600c330d63c`.
- Budget: exactly 1,337 faces for both the contour-aware cut and the
  meshoptimizer control.
- Views: the three fixed armchair eyes at 256×256, 45° field of view. The
  selector uses a single frozen contour multiplier of 4.0; no value was
  chosen from the hardware result.
- Hardware: Intel Iris Xe, D3D12, driver `31.0.101.4502`; 4× MSAA, three
  batches of 16 timestamped GPU samples, repeated in two correctly labeled
  runs.
- Gate: against meshoptimizer, no worse mean or worst-view PSNR, SSIM,
  LDR-FLIP, or silhouette XOR, and at least 5% lower GPU-pass p50.

## Hardware result

| Arm | Faces | Mean PSNR | Worst PSNR | Mean SSIM | Mean LDR-FLIP | Mean silhouette XOR | GPU p50 (ms, run 1 / run 2) |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,337 | **39.1457** | **38.5951** | **0.996912** | 0.0078751 | **0.0005391** | **0.126797 / 0.125312** |
| contour-aware DP | 1,337 | 38.4901 | 37.2832 | 0.996576 | **0.0043452** | 0.0009308 | 0.133516 / 0.133932 |

Contour-aware minus meshoptimizer is −0.6556 dB mean PSNR, −0.001312 dB
worst-view PSNR, −0.0003357 mean SSIM, −0.0035299 mean LDR-FLIP, **+0.0003916
silhouette XOR**, and **+5.30% / +6.88% GPU p50** in the two runs. The
candidate therefore fails the all-metric quality floor and the cost floor.
Relative to the saved ManyMesh
cut, it gains about +5.22 dB mean PSNR and lowers mean FLIP by about 0.00790,
but that is a diagnostic improvement over a weak internal cut, not a win over
the strongest baseline.

## Decision and limits

Close this fixed grazing-normal contour-DP configuration under the declared
gate. The FLIP improvement is a useful signal that contour allocation can
repair part of the current DAG deficit, but it is not a Pareto improvement:
PSNR and silhouette quality remain behind meshoptimizer and the measured
offscreen GPU pass is slower. Do not tune the multiplier on this same receipt
or promote the result to a SIGGRAPH method.

The proxy loss is not an additive image metric and ignores occlusion and
cross-node interactions. The hardware harness measures a PLY raster pass, not
DAG traversal, streaming, complete frame time, power, or a phone. The result is
one development asset and the calibration views are not held-out confirmation.

## Receipts and reproduction

| Artifact | SHA-256 |
|---|---|
| Selector `probe_contour_aware_cut.py` | `f309f080934f6ba3ad805a4c36783377aec82775f8962b2525baa2440efd646d` |
| Contour-aware normalized PLY | `2891839b83687da6a917f3f70af2e27169b675f8e15464c3d53b2103ea6e3b3d` |
| Geometry JSON receipt | `8093e57a8478c529b4bff4ceab6f6be71db26b5f18b9de97c7fe85c7cad5d2fc` |
| Hardware JSON receipt (run 2) | `ef30f32e0ca00c91cf5cd2ee304cece087abad7af2680f4261a598b89a1c2e88` |

```powershell
python tools/mmgeo/probe_contour_aware_cut.py `
  --graph out/selector-chinese-armchair-20261205/lod_graph.json `
  --mmb out/selector-chinese-armchair-20261205/lod_graph.mmb `
  --source-ply out/selector-chinese-armchair-20261205/source_imported.ply `
  --target-faces 1337 --contour-weight 4 `
  --out out/contour-aware-armchair-20261205-v2
python tools/mmgeo/recompute_ply_normals.py `
  out/contour-aware-armchair-20261205-v2/selected.ply `
  out/contour-aware-armchair-20261205-v2/selected_fair.ply
python tools/mmgeo/bench_multiview_quality_floor_gpu.py `
  --asset chinese_armchair_contour_aware `
  --candidate source=out/contour-aware-armchair-20261205-v2/source_fair.ply `
  --candidate meshoptimizer=out/contour-aware-armchair-20261205-v2/meshopt_fair.ply `
  --candidate contour_aware=out/contour-aware-armchair-20261205-v2/selected_fair.ply `
  --eye 1.3 0.55 2.8 --eye -1.3 0.55 2.8 --eye 0.0 1.4 2.8 `
  --output out/contour-aware-armchair-20261205-v2/multiview_hardware.json
```

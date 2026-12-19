# 84736 matched 24-view orbit quality screen (2026-12-19)

## Decision

On this reused development asset, the current 1,024-face ManyMesh cut retained
its PSNR, LDR-FLIP, and silhouette advantage over the exact-face meshoptimizer
control across a fixed 24-view orbit. SSIM was effectively tied. ManyMesh was
about 0.74% slower in this narrow offscreen GPU pass. This is a useful
single-asset direction-sensitivity result; it is not independent asset
generalization, a complete-frame performance win, or evidence of a novel
algorithm. Do not advance a method gate from this screen alone.

## Frozen comparison

- Asset: Thingi10K 84736, reused development asset, original source mesh at
  10,580 faces. The source PLY, ManyMesh PLY, and meshoptimizer PLY are
  identified by hashes below.
- Geometry: current `mmgeo` chain output and meshoptimizer output, both exactly
  1,024 faces. The source mesh, rather than a DAG cut, is the image reference.
- Views: 24 fixed camera directions formed from 8 azimuths at 45-degree
  intervals and 3 elevations (-25, 0, and +35 degrees), at radius 2.8. These
  directions were set before this capture. The earlier three-view capture is
  not included in these averages.
- Renderer: repository WGPU offscreen path, Intel Iris Xe / D3D12, 512x512,
  4x MSAA, same flat-face-normal policy, view, color transform, and full source
  reference for both candidates.
- Metrics: PSNR and SSIM from captured sRGB grayscale; official LDR-FLIP at
  67 pixels per degree; silhouette XOR from the binary coverage masks. The
  aggregate weights each of the 24 directions equally.
- Timing: two order-reversed 32-frame GPU timestamp sweeps per view. This is
  the geometry draw pass only; it excludes CPU preparation, app/frame costs,
  and any mobile GPU behavior.

## Results

| Metric | ManyMesh | meshoptimizer | ManyMesh delta |
|---|---:|---:|---:|
| PSNR, mean dB (higher better) | 43.7962 | 40.9211 | +2.8750 dB |
| SSIM, mean (higher better) | 0.994618 | 0.994528 | +0.000090 |
| LDR-FLIP, mean (lower better) | 0.002538 | 0.003193 | -0.000655 (-20.5%) |
| Silhouette XOR fraction, mean (lower better) | 0.0002144 | 0.0004366 | -0.0002222 (-50.9%) |
| GPU timestamp p50, mean across views and sweeps | 0.28755 ms | 0.28543 ms | +0.74% slower |

ManyMesh won PSNR, LDR-FLIP, and silhouette XOR on all 24 directions, and SSIM
on 14/24. It was slower on 22/24 directions. A paired bootstrap that resamples
the 24 directions gives descriptive 95% intervals of [+2.26, +3.65] dB for
PSNR, [0.000541, 0.000767] lower LDR-FLIP, [0.000177, 0.000264] lower
silhouette XOR, and [-0.000405, +0.000557] for SSIM. These intervals describe
view variation on one asset; they are not asset-level confidence intervals.

## Interpretation and limits

The favorable PSNR/FLIP/coverage signal is not limited to the original three
fixed directions on 84736. However, all 24 views share one mesh and are
correlated. The screen was selected after earlier development measurements on
this same asset, so it is not a held-out confirmation. Its quality advantage
also does not imply a speed advantage: the measured pass was slightly slower,
and the timing scope is too narrow to claim an application-level reduction.
SSIM does not show a reliable difference. The result does not establish user
preference, phone performance, or SIGGRAPH novelty.

The ManyMesh candidate passes the recorded exact-face and topology/boundary
checks in
[`CWF_STRONG_BASELINE_PREFLIGHT_20261219.md`](../../docs/manymesh/CWF_STRONG_BASELINE_PREFLIGHT_20261219.md).
This screen does not perform new topology or surface-distance checks.

## Reproduction

From the repository root, with the existing `out/msaa-quality-venv` and
`out/image-quality-deps` environments available:

```powershell
out/msaa-quality-venv/Scripts/python.exe tools/mmtrain/bench_mmgeo_orbit_quality.py `
  --source out/cwf-runs/84736-current-obj-20261219/lod0.ply `
  --manymesh out/cwf-runs/84736-current-obj-20261219/lod1.ply `
  --meshopt out/cwf-runs/84736-512-poisson/meshopt-1024.ply `
  --out out/cwf-runs/84736-current-obj-20261219/orbit24-repro `
  --size 512 --frames 32 --orbit-views
```

The committed runner reproduced all 24 captured images and all quality metrics
exactly on a second run. GPU timings vary between runs.

| Input | SHA-256 |
|---|---|
| `lod0.ply` source | `e99969d726d7aa8a3eee22fcd53b49c5c199c64ab03a249f37aac57ab5efb22f` |
| `lod1.ply` ManyMesh | `f9a5d2cb8cc9c92eb7d5ec1b8eda9520a68f7dd994144963d65b2b58812acb5b` |
| `meshopt-1024.ply` | `4b50430087268810031377805e0ad1455017dbef3905d592a67ccac158c88e4d` |
| Runner | `b3f8b64bbdafcb1a21c452839b7de515e69033651a7eb6f7a489832abc3bc627` |

Raw capture JSON, PNGs, and the exact generated PLYs are under ignored `out/`
and are not part of the repository commit. The summary above is the retained
receipt; copy the raw capture into a reviewable artifact store before using it
as a paper result.

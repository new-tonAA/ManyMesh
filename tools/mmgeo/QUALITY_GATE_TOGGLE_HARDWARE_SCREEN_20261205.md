# Quality-gate toggle hardware screen — Chinese armchair — 2026-12-05

## Decision

**Closed as a negative control.** Disabling the existing simplification quality
gate does not expose a faster, higher-quality ManyMesh cut. It produces a legal
topology at this one cut, but image quality collapses relative to the matched
meshoptimizer control. The quality-gate-on result is also far below the same
control, so the remaining deficit is hierarchy construction, not an omitted
boolean option. This is a local diagnostic, not a SIGGRAPH or mobile result.

## Frozen comparison

- Source: PolyHaven `chinese_armchair/geometry.obj`, 2,675 source triangles.
- DAG settings: 128 cluster vertices / 128 cluster triangles, `dag-group=8`,
  ten requested levels, ratio 0.55, balanced tier, chart splitting, attribute
  QEM and corner/seam simplification enabled.
- Arms: the current DAG with `--quality-gate 1`, the same command with
  `--quality-gate 0`, and an exact-face meshoptimizer cut from the same source.
- Raster: three fixed camera eyes, 256x256, the local Iris Xe/D3D12
  `bench_multiview_quality_floor_gpu.py` harness. The source is the reference;
  quality is mean over the three views. This harness is an offscreen draw
  calibration, not complete-frame timing.
- Build: WSL `mmgeo` from commit `47b3af4ef`; Windows adapter driver
  `31.0.101.4502`.

## Result

| Arm | Faces | Mean PSNR (dB) | Worst PSNR (dB) | Mean SSIM | Mean LDR-FLIP | Mean silhouette XOR | GPU p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| meshoptimizer | 1,337 | **38.4408** | **37.6918** | **0.996235** | **0.0068987** | **0.0010173** | **0.12740** |
| quality gate on | 1,337 | 30.4922 | 30.1426 | 0.979945 | 0.0254205 | 0.0028534 | 0.13096 |
| quality gate off | 1,335 | 25.1326 | 22.8058 | 0.956023 | 0.0361117 | 0.0084737 | 0.13083 |

At essentially the same face count, the quality-gate-on cut is **7.9486 dB**
below meshoptimizer and 3.51% slower. Turning the gate off loses another
**5.3596 dB** and raises mean FLIP by 0.01069; its 0.10% lower face count does
not explain that change. The off arm passed the built-in topology counters, so
this is evidence that topology cleanliness alone is insufficient for image
quality.

## Reproduction

Generate both cuts in WSL with the same command, changing only the final gate:

```sh
mmgeo geometry.obj --mode dag --levels 10 --ratio 0.55 \
  --target-ratio-cut 0.55 --cluster-verts 128 --cluster-tris 128 \
  --dag-group 8 --tier balanced --split-charts 1 \
  --attribute-qem 1 --corner-seam 1 --quality-gate 1-or-0 \
  --dump-format ply --write-dag 1 --write-json 1
```

Normalize the selected PLYs with `recompute_ply_normals.py`, make the exact
face meshoptimizer control with `export_meshopt_ply_from_ply.py`, and run:

```sh
python tools/mmgeo/bench_multiview_quality_floor_gpu.py \
  --asset qgate-toggle-armchair \
  --candidate source=source.ply \
  --candidate meshoptimizer1337=meshopt_1337.ply \
  --candidate quality_gate_on=quality_gate_on_fair.ply \
  --candidate quality_gate_off=quality_gate_off_fair.ply \
  --output multiview.json --size 256 --frames 16 --batches 3
```

Raw ignored outputs are under `out/qgate-on-armchair-20261205/` and
`out/qgate-off-armchair-20261205/`. No production format or renderer API was
changed.

## Next implication

Do not spend another experiment on toggling the existing gate or relaxing its
individual rejection masks. A surviving SIGGRAPH candidate must change the
hierarchy representation or the construction objective and beat this matched
meshoptimizer control on held-out assets before mobile adaptation is justified.

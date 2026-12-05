# Scene-level asset marginal cost screen (2026-12-05)

## Decision

The scene-level marginal experiment measures one asset at a time: instances of
one asset at authored scale `<= 0.48` use cluster2, while every other asset
stays source. This exposes the extra draw and batching cost that isolated asset
timings miss.

On layered-aisles, six of seven single-asset candidates were slower than the
all-source scene. Only ToyCar was approximately neutral (`-0.0704%`) and its
quality change was negligible. CesiumMilkTruck was the worst quality/cost
candidate (`+6.85%` GPU p50, `+0.00010474` FLIP). A predeclared control that
kept Cesium at source while coarse-rendering the other assets preserved the
image floor, but its two long repeats were only `-3.2176%` and `-4.5246%`.

This closes single-asset marginal ranking as a performance method. The
marginals are not additive: the combined policy can amortize triangle work or
create additional split draws, so a surviving controller must score combined
scene cuts with a measured scene-level cost model.

## Protocol

The screen uses 200 deterministic layered-aisles instances, 1280x720, 4x MSAA,
three fixed eyes, 16 frames and two batches for the marginal pre-screen. The
source reference is the 2x supersampled full source with a linear-light 2x box.
The Cesium exclusion control uses the same scene with 48 frames and five timing
batches per long repeat. Hardware is Intel Iris Xe / D3D12 driver
`31.0.101.4502`.

## Single-asset marginals

| Asset | GPU delta | PSNR delta | FLIP delta | Silhouette delta |
|---|---:|---:|---:|---:|
| BarramundiFish | +1.2636% | -0.002136 dB | +0.00001710 | +0.00000181 |
| CesiumMilkTruck | +6.8507% | -0.020399 dB | +0.00010474 | +0.00001989 |
| FlightHelmet | +2.4232% | +0.000860 dB | +0.00000347 | +0.00000326 |
| IridescenceLamp | +4.4288% | -0.003079 dB | +0.00003461 | +0.00000579 |
| Lantern | +1.5206% | -0.000262 dB | +0.00000209 | -0.00000145 |
| SheenChair | +5.1524% | -0.000414 dB | +0.00000116 | +0.00000362 |
| ToyCar | -0.0704% | -0.000707 dB | +0.00000468 | -0.00000036 |

## Combined Cesium exclusion control

| Repeat | GPU p50 delta | PSNR delta | SSIM delta | FLIP delta | Silhouette delta |
|---|---:|---:|---:|---:|---:|
| Short | +1.0843% | -0.005733 dB | -0.00002825 | +0.00006312 | +0.00001266 |
| Long A | -3.2231% | -0.005733 dB | -0.00002815 | +0.00006312 | +0.00001266 |
| Long B | -4.5235% | -0.005733 dB | -0.00002815 | +0.00006312 | +0.00001266 |

The quality values are within the development image margins, but neither long
repeat reaches the 5% cost gate. CPU selection, upload, presentation, power,
and mobile timing remain unmeasured.

## Reproduction

```powershell
python tools/mmtrain/bench_scene_asset_marginals.py `
  --scene layered-aisles `
  --manifest out/geometry-refinement-pilot/motion-96.json `
  --meshes out/geometry-refinement-pilot/motion-meshes `
  --stock out/mixed-scene/stock --shader-root out/deps/bevy-smaa `
  --out out/scene-asset-marginals-layered-aisles-short-20261205.json `
  --dense-count 200 --threshold 0.48 --frames 16 --batches 2
```

The Cesium control uses `bench_scale_quality_floor_mix.py` with
`--exclude-coarse-assets CesiumMilkTruck`, 48 frames, five batches, and the
three output suffixes recorded below.

| Artifact | SHA-256 |
|---|---|
| Scene marginal receipt | `88ebc7b7f00133e507b507d261459b239a77da2074aa72e1b05bd36256378681` |
| Cesium control short | `f5a216f05cf0c432a91618c069488b85ee503b31291589d6a402f5dbdff9c91b` |
| Cesium control long A | `171f858aea49414934f9dff7b112872115077e051f5200fa66e922dba3f6d768` |
| Cesium control long B | `414d8db5118155e655773c85e830be44492f8f2a29407c3069caa5afb848f161` |

Raw receipts remain under ignored `out/` paths. The source marginal harness and
this decision record are the reviewed artifacts.
